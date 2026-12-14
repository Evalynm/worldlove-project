import json
import logging
from decimal import Decimal, InvalidOperation

from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from core.request_data import InvalidPayload, request_data

from .application_forms import DonorApplicationForm
from .forms import DonationForm
from .models import Donation, DonorApplication, MpesaCallbackEvent
from .mpesa import DarajaError, is_configured, query_stk_status, start_stk_push

logger = logging.getLogger(__name__)


@require_POST
def submit_donor_application(request):
    try:
        payload = request_data(request)
    except InvalidPayload as exc:
        return JsonResponse({"ok": False, "message": str(exc)}, status=400)

    form = DonorApplicationForm(payload)
    if not form.is_valid():
        return JsonResponse({"ok": False, "errors": form.errors.get_json_data()}, status=400)

    form.save()
    return JsonResponse(
        {"ok": True, "message": "Your donor application has been sent for review. We will contact you after the team reviews it."},
        status=201,
    )


@require_POST
def create_donation(request):
    try:
        payload = request_data(request)
    except InvalidPayload as exc:
        return JsonResponse({"ok": False, "message": str(exc)}, status=400)

    if not payload.get("payment_method"):
        payload = payload.copy()
        payload["payment_method"] = Donation.PaymentMethod.STK_PUSH
    form = DonationForm(payload)
    if not form.is_valid():
        return JsonResponse({"ok": False, "errors": form.errors.get_json_data()}, status=400)
    email = form.cleaned_data["donor_email"].strip()
    phone = form.cleaned_data["phone_number"]
    approved = DonorApplication.objects.filter(
        email__iexact=email,
        phone_number=phone,
        status=DonorApplication.Status.APPROVED,
    ).exists()
    if not approved:
        return JsonResponse(
            {
                "ok": False,
                "message": "A donor application must be approved before donating. Apply with this email address and phone number, then try again after approval.",
            },
            status=403,
        )
    method = form.cleaned_data["payment_method"]
    if method == Donation.PaymentMethod.STK_PUSH and not is_configured():
        return JsonResponse(
            {"ok": False, "message": "M-Pesa checkout is not configured yet. No payment has been requested."},
            status=503,
        )

    donation = form.save(commit=False)
    if request.user.is_authenticated:
        donation.donor = request.user
    if method == Donation.PaymentMethod.STK_PUSH:
        donation.transaction_reference = None
    try:
        donation.save()
    except IntegrityError:
        return JsonResponse(
            {"ok": False, "message": "That M-Pesa transaction code has already been submitted."}, status=409
        )

    status_url = reverse("donation_receipt", args=(donation.public_id,))
    if method != Donation.PaymentMethod.STK_PUSH:
        return JsonResponse(
            {
                "ok": True,
                "message": "Your payment reference was submitted for verification. It will be counted after staff confirm it.",
                "status_url": status_url,
            },
            status=202,
        )

    try:
        response = start_stk_push(donation)
    except DarajaError as exc:
        donation.status = Donation.Status.FAILED
        donation.save(update_fields=("status", "updated_at"))
        return JsonResponse({"ok": False, "message": str(exc)}, status=502)

    donation.checkout_request_id = response["CheckoutRequestID"]
    donation.merchant_request_id = response.get("MerchantRequestID", "")
    donation.save(update_fields=("checkout_request_id", "merchant_request_id", "updated_at"))
    return JsonResponse(
        {
            "ok": True,
            "message": "Your M-Pesa payment request has been sent. Please check your phone and enter your M-Pesa PIN.",
            "status_url": status_url,
        },
        status=202,
    )


@csrf_exempt
@require_POST
def mpesa_callback(request):
    checkout_id = ""
    merchant_id = ""
    callback_code = ""
    try:
        payload = json.loads(request.body or b"{}")
        callback = payload["Body"]["stkCallback"]
        checkout_id = callback["CheckoutRequestID"]
        merchant_id = callback.get("MerchantRequestID", "")
        callback_code = str(callback.get("ResultCode", ""))
    except (json.JSONDecodeError, UnicodeDecodeError, KeyError, TypeError):
        MpesaCallbackEvent.objects.create(
            checkout_request_id=str(checkout_id)[:80],
            merchant_request_id=str(merchant_id)[:80],
            callback_result_code=callback_code[:12],
            outcome=MpesaCallbackEvent.Outcome.REJECTED,
            detail="Invalid callback payload.",
        )
        return JsonResponse({"ResultCode": 1, "ResultDesc": "Invalid callback payload."}, status=400)

    checkout_id = str(checkout_id)[:80]
    merchant_id = str(merchant_id)[:80]
    callback_code = callback_code[:12]

    try:
        donation = Donation.objects.get(checkout_request_id=checkout_id)
    except Donation.DoesNotExist:
        MpesaCallbackEvent.objects.create(
            checkout_request_id=checkout_id,
            merchant_request_id=merchant_id,
            callback_result_code=callback_code,
            outcome=MpesaCallbackEvent.Outcome.REJECTED,
            detail="Unknown payment request.",
        )
        return JsonResponse({"ResultCode": 1, "ResultDesc": "Unknown payment request."}, status=404)

    if donation.merchant_request_id and merchant_id != donation.merchant_request_id:
        MpesaCallbackEvent.objects.create(
            donation=donation,
            checkout_request_id=checkout_id,
            merchant_request_id=merchant_id,
            callback_result_code=callback_code,
            outcome=MpesaCallbackEvent.Outcome.REJECTED,
            detail="Payment request mismatch.",
        )
        return JsonResponse({"ResultCode": 1, "ResultDesc": "Payment request mismatch."}, status=400)
    if donation.status in (Donation.Status.SUCCEEDED, Donation.Status.FAILED, Donation.Status.CANCELLED):
        MpesaCallbackEvent.objects.create(
            donation=donation,
            checkout_request_id=checkout_id,
            merchant_request_id=merchant_id,
            callback_result_code=callback_code,
            outcome=MpesaCallbackEvent.Outcome.ACCEPTED,
            detail="Already processed.",
        )
        return JsonResponse({"ResultCode": 0, "ResultDesc": "Already processed."})

    try:
        verification = query_stk_status(checkout_id)
        if verification.get("CheckoutRequestID") != checkout_id:
            raise DarajaError("Safaricom verification did not match the payment request.")
        verified_code = str(verification.get("ResultCode", ""))
        callback_code = str(callback.get("ResultCode", ""))
        if not verified_code or verified_code != callback_code:
            raise DarajaError("Safaricom payment status is not yet confirmed.")

        outcome_detail = "Safaricom confirmed an unsuccessful payment."
        with transaction.atomic():
            donation = Donation.objects.select_for_update().get(pk=donation.pk)
            if donation.status in (Donation.Status.SUCCEEDED, Donation.Status.FAILED, Donation.Status.CANCELLED):
                outcome_detail = "Already processed."
            elif verified_code != "0":
                donation.status = (
                    Donation.Status.CANCELLED if verified_code == "1032" else Donation.Status.FAILED
                )
                donation.save(update_fields=("status", "updated_at"))
            else:
                callback_metadata = callback.get("CallbackMetadata") or {}
                if not isinstance(callback_metadata, dict):
                    raise DarajaError("Safaricom's successful payment callback was incomplete.")
                metadata = callback_metadata.get("Item", [])
                if not isinstance(metadata, list):
                    raise DarajaError("Safaricom's successful payment callback was incomplete.")
                values = {item.get("Name"): item.get("Value") for item in metadata if isinstance(item, dict)}
                try:
                    paid_amount = Decimal(str(values["Amount"]))
                    receipt_value = values["MpesaReceiptNumber"]
                    if not isinstance(receipt_value, str):
                        raise TypeError
                    receipt = receipt_value.strip().upper()
                    paid_phone = str(values["PhoneNumber"])
                except (KeyError, InvalidOperation, TypeError):
                    raise DarajaError("Safaricom's successful payment callback was incomplete.")

                if paid_amount != donation.amount or paid_phone != donation.phone_number or not receipt:
                    raise DarajaError("The payment details did not match the donation request.")
                donation.status = Donation.Status.SUCCEEDED
                donation.mpesa_receipt = receipt
                donation.transaction_reference = receipt
                donation.verified_at = timezone.now()
                donation.save(
                    update_fields=("status", "mpesa_receipt", "transaction_reference", "verified_at", "updated_at")
                )
                outcome_detail = "Safaricom payment confirmed and matched to this donation."
    except IntegrityError:
        logger.warning("Duplicate M-Pesa receipt rejected for checkout %s", checkout_id)
        MpesaCallbackEvent.objects.create(
            donation=donation,
            checkout_request_id=checkout_id,
            merchant_request_id=merchant_id,
            callback_result_code=callback_code,
            outcome=MpesaCallbackEvent.Outcome.REJECTED,
            detail="Receipt has already been recorded.",
        )
        return JsonResponse({"ResultCode": 1, "ResultDesc": "Receipt has already been recorded."}, status=409)
    except DarajaError as exc:
        logger.warning("M-Pesa callback verification deferred for checkout %s: %s", checkout_id, exc)
        MpesaCallbackEvent.objects.create(
            donation=donation,
            checkout_request_id=checkout_id,
            merchant_request_id=merchant_id,
            callback_result_code=callback_code,
            outcome=MpesaCallbackEvent.Outcome.DEFERRED,
            detail=str(exc)[:255],
        )
        return JsonResponse({"ResultCode": 1, "ResultDesc": "Payment verification is pending."}, status=503)

    MpesaCallbackEvent.objects.create(
        donation=donation,
        checkout_request_id=checkout_id,
        merchant_request_id=merchant_id,
        callback_result_code=callback_code,
        outcome=MpesaCallbackEvent.Outcome.ACCEPTED,
        detail=outcome_detail,
    )
    return JsonResponse({"ResultCode": 0, "ResultDesc": "Accepted."})


def donation_receipt(request, public_id):
    donation = get_object_or_404(Donation, public_id=public_id)
    response = render(request, "donations/receipt.html", {"donation": donation})
    response["Cache-Control"] = "no-store"
    return response


def donation_status(request, public_id):
    donation = get_object_or_404(Donation, public_id=public_id)
    if donation.status == Donation.Status.SUCCEEDED:
        message = "Thank you for supporting WORLD LOVE! Your donation has been received successfully."
    elif donation.status == Donation.Status.PENDING and donation.payment_method == Donation.PaymentMethod.STK_PUSH:
        message = "Your M-Pesa payment request has been sent. Please check your phone and enter your M-Pesa PIN."
    elif donation.status == Donation.Status.PENDING:
        message = "Your payment reference is awaiting staff verification. It will be counted after confirmation."
    else:
        message = "Your payment could not be completed. Please try again."
    response = JsonResponse({"status": donation.status, "message": message})
    response["Cache-Control"] = "no-store"
    return response
