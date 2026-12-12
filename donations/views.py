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

from .forms import DonationForm
from .models import Donation
from .mpesa import DarajaError, is_configured, query_stk_status, start_stk_push

logger = logging.getLogger(__name__)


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
    try:
        payload = json.loads(request.body or b"{}")
        callback = payload["Body"]["stkCallback"]
        checkout_id = callback["CheckoutRequestID"]
        merchant_id = callback.get("MerchantRequestID", "")
    except (json.JSONDecodeError, UnicodeDecodeError, KeyError, TypeError):
        return JsonResponse({"ResultCode": 1, "ResultDesc": "Invalid callback payload."}, status=400)

    try:
        donation = Donation.objects.get(checkout_request_id=checkout_id)
    except Donation.DoesNotExist:
        return JsonResponse({"ResultCode": 1, "ResultDesc": "Unknown payment request."}, status=404)

    if donation.merchant_request_id and merchant_id != donation.merchant_request_id:
        return JsonResponse({"ResultCode": 1, "ResultDesc": "Payment request mismatch."}, status=400)
    if donation.status in (Donation.Status.SUCCEEDED, Donation.Status.FAILED, Donation.Status.CANCELLED):
        return JsonResponse({"ResultCode": 0, "ResultDesc": "Already processed."})

    try:
        verification = query_stk_status(checkout_id)
        if verification.get("CheckoutRequestID") != checkout_id:
            raise DarajaError("Safaricom verification did not match the payment request.")
        verified_code = str(verification.get("ResultCode", ""))
        callback_code = str(callback.get("ResultCode", ""))
        if not verified_code or verified_code != callback_code:
            raise DarajaError("Safaricom payment status is not yet confirmed.")

        with transaction.atomic():
            donation = Donation.objects.select_for_update().get(pk=donation.pk)
            if donation.status == Donation.Status.SUCCEEDED:
                return JsonResponse({"ResultCode": 0, "ResultDesc": "Already processed."})
            if verified_code != "0":
                donation.status = (
                    Donation.Status.CANCELLED if verified_code == "1032" else Donation.Status.FAILED
                )
                donation.save(update_fields=("status", "updated_at"))
            else:
                metadata = callback.get("CallbackMetadata", {}).get("Item", [])
                values = {item.get("Name"): item.get("Value") for item in metadata if isinstance(item, dict)}
                try:
                    paid_amount = Decimal(str(values["Amount"]))
                    receipt = str(values["MpesaReceiptNumber"]).strip().upper()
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
    except IntegrityError:
        logger.warning("Duplicate M-Pesa receipt rejected for checkout %s", checkout_id)
        return JsonResponse({"ResultCode": 1, "ResultDesc": "Receipt has already been recorded."}, status=409)
    except DarajaError as exc:
        logger.warning("M-Pesa callback verification deferred for checkout %s: %s", checkout_id, exc)
        return JsonResponse({"ResultCode": 1, "ResultDesc": "Payment verification is pending."}, status=503)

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
