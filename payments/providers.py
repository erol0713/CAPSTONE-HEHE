import uuid
from dataclasses import dataclass
from typing import Optional

from django.conf import settings
from django.urls import reverse

from .models import Payment, Penalty
from .paymongo import PaymongoError, create_checkout_session


@dataclass
class CheckoutSession:
    id: str
    checkout_url: str
    provider: str


def mark_penalties_paid(payment: Payment) -> None:
    qs = Penalty.objects.filter(paid=False)
    if payment.dog_id:
        qs = qs.filter(dog=payment.dog)
    else:
        qs = qs.filter(user=payment.user)
    qs.update(paid=True)
    _finalize_dog_status(payment)


def _finalize_dog_status(payment: Payment) -> None:
    if not payment.dog_id:
        return
    dog = payment.dog
    if not dog:
        return
    from user.models import AdoptionRequest, ReclaimRequest

    adoption_req = (
        AdoptionRequest.objects.filter(dog=dog, status="approved")
        .order_by("-created_at")
        .first()
    )
    reclaim_req = (
        ReclaimRequest.objects.filter(dog=dog, status="approved")
        .order_by("-created_at")
        .first()
    )
    target_status = None
    if adoption_req:
        target_status = "adopted"
    elif reclaim_req:
        target_status = "reclaimed"
    if target_status and dog.status != target_status:
        dog.status = target_status
        dog.save(update_fields=["status"])


def start_payment(
    payment: Payment,
    description: str,
    success_url: str,
    cancel_url: str,
    email: Optional[str],
) -> CheckoutSession:
    """
    Start a payment. If PAYMENT_PROVIDER=mock, mark it paid immediately and
    send the user to the success URL. Otherwise, use PayMongo checkout.
    """
    provider = getattr(settings, "PAYMENT_PROVIDER", "paymongo")
    # If PayMongo is selected but no secret key is configured, fall back to mock
    # so payments still succeed in dev/demo environments.
    if provider == "paymongo" and not getattr(settings, "PAYMONGO_SECRET_KEY", ""):
        provider = "mock"

    if provider == "mock":
        payment.gateway = "mock"
        payment.gateway_session_id = f"mock-{uuid.uuid4()}"
        payment.status = "pending"
        payment.save(update_fields=["gateway", "gateway_session_id", "status"])
        return CheckoutSession(
            id=payment.gateway_session_id,
            checkout_url=reverse("mock_checkout", args=[payment.id]),
            provider="mock",
        )

    # Default to PayMongo
    session = create_checkout_session(
        amount=float(payment.amount),
        description=description,
        reference=payment.reference,
        email=email,
        success_url=success_url,
        cancel_url=cancel_url,
    )
    payment.gateway = "paymongo"
    payment.gateway_session_id = session.id
    payment.status = "pending"
    payment.save(update_fields=["gateway", "gateway_session_id", "status"])
    return CheckoutSession(id=session.id, checkout_url=session.checkout_url, provider="paymongo")
