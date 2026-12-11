import json
from decimal import Decimal, InvalidOperation

from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from core.request_data import InvalidPayload, request_data

from .forms import DonationForm
from .models import Donation
from .mpesa import DarajaError, is_configured, query_stk_status, start_stk_push


@require_POST
def create_donation(request):
    try:
        payload = request_data(request)
    except InvalidPayload as exc:
        return JsonResponse({"ok": False, "message": str(exc)}, status=400)

    form = DonationForm(payload)
    if not form.is_valid():
        return JsonResponse({"ok": False, "errors": form.errors.get_json_data()}, status=400)
    if not is_configured():
        return JsonResponse(
            {"ok": False, "message": "M-Pesa checkout is not configured yet. No payment has been requested."},
            status=503,
        )

    donation = form.save(commit=False)
    if request.user.is_authenticated:
        donation.donor = request.user
    donation.save()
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
        {"ok": True, "message": "Check your phone and approve the M-Pesa prompt to complete your donation."},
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
        with transaction.atomic():
            donation = Donation.objects.select_for_update().get(checkout_request_id=checkout_id)
            if donation.merchant_request_id and merchant_id != donation.merchant_request_id:
                return JsonResponse({"ResultCode": 1, "ResultDesc": "Payment request mismatch."}, status=400)
            if donation.status == Donation.Status.SUCCEEDED:
                return JsonResponse({"ResultCode": 0, "ResultDesc": "Already processed."})

            verification = query_stk_status(checkout_id)
            if verification.get("CheckoutRequestID") != checkout_id:
                raise DarajaError("Safaricom verification did not match the payment request.")
            verified_code = str(verification.get("ResultCode", ""))

            if verified_code and verified_code != "0":
                donation.status = Donation.Status.FAILED
                donation.save(update_fields=("status", "updated_at"))
            elif verified_code == "0" and str(callback.get("ResultCode")) == "0":
                metadata = callback.get("CallbackMetadata", {}).get("Item", [])
                values = {item.get("Name"): item.get("Value") for item in metadata if isinstance(item, dict)}
                try:
                    paid_amount = Decimal(str(values["Amount"]))
                    receipt = str(values["MpesaReceiptNumber"]).strip()
                    paid_phone = str(values["PhoneNumber"])
                except (KeyError, InvalidOperation, TypeError):
                    raise DarajaError("Safaricom's successful payment callback was incomplete.")

                if paid_amount != donation.amount or paid_phone != donation.phone_number or not receipt:
                    raise DarajaError("The payment details did not match the donation request.")
                donation.status = Donation.Status.SUCCEEDED
                donation.mpesa_receipt = receipt
                donation.verified_at = timezone.now()
                donation.save(update_fields=("status", "mpesa_receipt", "verified_at", "updated_at"))
    except Donation.DoesNotExist:
        return JsonResponse({"ResultCode": 1, "ResultDesc": "Unknown payment request."}, status=404)
    except IntegrityError:
        return JsonResponse({"ResultCode": 1, "ResultDesc": "Receipt has already been recorded."}, status=409)
    except DarajaError:
        return JsonResponse({"ResultCode": 1, "ResultDesc": "Payment verification is pending."}, status=503)

    return JsonResponse({"ResultCode": 0, "ResultDesc": "Accepted."})
