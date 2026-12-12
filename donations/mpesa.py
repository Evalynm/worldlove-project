"""Server-side Daraja STK Push helpers. Secrets are read only from environment."""

import base64
import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from urllib.parse import urlsplit

from django.core.cache import cache
from django.utils import timezone


class DarajaError(Exception):
    pass


def is_configured():
    required = (
        "DARAJA_CONSUMER_KEY",
        "DARAJA_CONSUMER_SECRET",
        "DARAJA_SHORTCODE",
        "DARAJA_PASSKEY",
        "DARAJA_CALLBACK_URL",
    )
    callback = urlsplit(os.getenv("DARAJA_CALLBACK_URL", ""))
    environment = os.getenv("DARAJA_ENV", "sandbox").lower()
    return (
        all(os.getenv(name) for name in required)
        and environment in {"sandbox", "production"}
        and callback.scheme == "https"
        and bool(callback.netloc)
        and not callback.username
        and not callback.password
    )


def _base_url():
    if os.getenv("DARAJA_ENV", "sandbox").lower() == "production":
        return "https://api.safaricom.co.ke"
    return "https://sandbox.safaricom.co.ke"


def _json_request(url, method="GET", headers=None, payload=None):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = Request(url, data=data, headers=headers or {}, method=method)
    try:
        with urlopen(request, timeout=20) as response:
            result = json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        raise DarajaError("Safaricom could not be reached. Please try again later.") from exc
    if not isinstance(result, dict):
        raise DarajaError("Safaricom returned an invalid response.")
    return result


def _access_token():
    token = cache.get("daraja_access_token")
    if token:
        return token
    credentials = f"{os.environ['DARAJA_CONSUMER_KEY']}:{os.environ['DARAJA_CONSUMER_SECRET']}".encode()
    authorization = base64.b64encode(credentials).decode("ascii")
    response = _json_request(
        f"{_base_url()}/oauth/v1/generate?grant_type=client_credentials",
        headers={"Authorization": f"Basic {authorization}"},
    )
    token = response.get("access_token")
    if not token:
        raise DarajaError("Safaricom did not provide a payment access token.")
    cache.set("daraja_access_token", token, 50 * 60)
    return token


def _timestamp():
    return timezone.localtime().strftime("%Y%m%d%H%M%S")


def _password(timestamp):
    value = f"{os.environ['DARAJA_SHORTCODE']}{os.environ['DARAJA_PASSKEY']}{timestamp}".encode()
    return base64.b64encode(value).decode("ascii")


def start_stk_push(donation):
    if not is_configured():
        raise DarajaError("M-Pesa checkout is not configured yet. No payment has been requested.")
    timestamp = _timestamp()
    shortcode = os.environ["DARAJA_SHORTCODE"]
    transaction_type = os.getenv("DARAJA_TRANSACTION_TYPE", "CustomerPayBillOnline")
    if transaction_type not in {"CustomerPayBillOnline", "CustomerBuyGoodsOnline"}:
        raise DarajaError("Set DARAJA_TRANSACTION_TYPE to a supported PayBill or Till transaction type.")
    payload = {
        "BusinessShortCode": shortcode,
        "Password": _password(timestamp),
        "Timestamp": timestamp,
        "TransactionType": transaction_type,
        "Amount": int(donation.amount),
        "PartyA": donation.phone_number,
        "PartyB": shortcode,
        "PhoneNumber": donation.phone_number,
        "CallBackURL": os.environ["DARAJA_CALLBACK_URL"],
        "AccountReference": f"WLOVE{donation.pk}",
        "TransactionDesc": "WORLD LOVE donation",
    }
    response = _json_request(
        f"{_base_url()}/mpesa/stkpush/v1/processrequest",
        method="POST",
        headers={"Authorization": f"Bearer {_access_token()}", "Content-Type": "application/json"},
        payload=payload,
    )
    checkout_id = response.get("CheckoutRequestID")
    if str(response.get("ResponseCode")) != "0" or not checkout_id:
        raise DarajaError(response.get("CustomerMessage") or "Safaricom could not start the M-Pesa request.")
    return response


def query_stk_status(checkout_request_id):
    if not is_configured():
        raise DarajaError("M-Pesa verification is not configured.")
    timestamp = _timestamp()
    shortcode = os.environ["DARAJA_SHORTCODE"]
    payload = {
        "BusinessShortCode": shortcode,
        "Password": _password(timestamp),
        "Timestamp": timestamp,
        "CheckoutRequestID": checkout_request_id,
    }
    return _json_request(
        f"{_base_url()}/mpesa/stkpushquery/v1/query",
        method="POST",
        headers={"Authorization": f"Bearer {_access_token()}", "Content-Type": "application/json"},
        payload=payload,
    )
