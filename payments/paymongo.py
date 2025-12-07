import base64
import hashlib
import hmac
import json
from dataclasses import dataclass
from typing import Any, Dict, Optional

import requests
from django.conf import settings


class PaymongoError(Exception):
    pass


@dataclass
class CheckoutSession:
    id: str
    checkout_url: str


def _auth_header() -> str:
    secret = settings.PAYMONGO_SECRET_KEY
    if not secret:
        raise PaymongoError("PAYMONGO_SECRET_KEY is not configured.")
    token = base64.b64encode(f"{secret}:".encode("utf-8")).decode("utf-8")
    return f"Basic {token}"


def create_checkout_session(
    *,
    amount: float,
    description: str,
    reference: str,
    email: Optional[str],
    success_url: str,
    cancel_url: str,
) -> CheckoutSession:
    """
    Create a PayMongo checkout session that supports GCash (and card if enabled).
    Amount is in PHP; PayMongo expects amount in centavos (int).
    """
    payload = {
        "data": {
            "attributes": {
                "send_email_receipt": True,
                "show_line_items": True,
                "show_description": True,
                "description": description,
                "line_items": [
                    {
                        "name": description,
                        "amount": int(round(amount * 100)),  # centavos
                        "currency": "PHP",
                        "quantity": 1,
                    }
                ],
                "reference_number": reference,
                "payment_method_types": ["gcash", "card"],
                "success_url": success_url,
                "cancel_url": cancel_url,
            }
        }
    }
    if email:
        payload["data"]["attributes"]["email"] = email

    headers = {
        "Authorization": _auth_header(),
        "Content-Type": "application/json",
    }
    resp = requests.post(
        "https://api.paymongo.com/v1/checkout_sessions",
        json=payload,
        headers=headers,
        timeout=15,
    )
    if resp.status_code >= 400:
        raise PaymongoError(f"PayMongo error {resp.status_code}: {resp.text}")

    data = resp.json().get("data", {})
    attrs = data.get("attributes", {})
    return CheckoutSession(id=data.get("id", ""), checkout_url=attrs.get("checkout_url", ""))


def verify_webhook(request) -> Dict[str, Any]:
    """
    Verify PayMongo webhook signature and return the parsed payload.
    """
    webhook_secret = settings.PAYMONGO_WEBHOOK_SECRET
    if not webhook_secret:
        raise PaymongoError("PAYMONGO_WEBHOOK_SECRET is not configured.")

    signature_header = request.headers.get("Paymongo-Signature", "")
    pieces = dict(
        part.split("=", 1) for part in signature_header.split(",") if "=" in part
    )
    timestamp = pieces.get("t")
    signature = pieces.get("v1")
    if not (timestamp and signature):
        raise PaymongoError("Invalid PayMongo signature header.")

    payload = request.body.decode("utf-8")
    signed_payload = f"{timestamp}.{payload}".encode("utf-8")
    expected = hmac.new(
        webhook_secret.encode("utf-8"), signed_payload, hashlib.sha256
    ).hexdigest()
    if not hmac.compare_digest(expected, signature):
        raise PaymongoError("Invalid PayMongo signature.")

    return json.loads(payload or "{}")
