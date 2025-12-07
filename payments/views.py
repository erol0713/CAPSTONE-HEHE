from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from .forms import PaymentForm
from .models import Payment, Penalty
from .paymongo import PaymongoError, verify_webhook
from .providers import mark_penalties_paid
from staff.decorators import staff_required


@login_required
def checkout(request):
    form = PaymentForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        payment = form.save(commit=False)
        payment.user = request.user
        payment.save()
        return redirect('payment_success')
    return render(request, 'payments/checkout.html', {'form': form})


@login_required
def payment_success(request):
    reference = request.GET.get("ref")
    payment_obj = None
    if reference:
        payment_obj = (
            Payment.objects.select_related("dog")
            .filter(user=request.user, reference=reference)
            .order_by("-created_at")
            .first()
        )
    if not payment_obj:
        payment_obj = (
            Payment.objects.select_related("dog")
            .filter(user=request.user)
            .order_by("-created_at")
            .first()
        )
    if payment_obj and payment_obj.gateway == "mock" and payment_obj.status != "paid":
        return redirect("mock_checkout", payment_id=payment_obj.id)
    return render(
        request,
        'payments/payment_success.html',
        {"payment": payment_obj},
    )


@login_required
def payment_history(request):
    """
    Users should only see their receipt; staff can view the full history on the staff screen.
    """
    profile = getattr(request.user, "userprofile", None)
    is_staff_member = request.user.is_staff or getattr(profile, "role", None) == "staff"
    if not is_staff_member:
        return redirect("payment_success")
    return redirect("payments_admin")


@login_required
def mock_checkout(request, payment_id: int):
    """
    Lightweight mock checkout screen to simulate a GCash payment before marking paid.
    """
    payment = get_object_or_404(Payment, pk=payment_id, user=request.user)
    success_url = reverse("payment_success") + f"?ref={payment.reference}"
    cancel_url = reverse("adoption_apply")
    if payment.dog_id:
        try:
            cancel_url = reverse("adoption_detail", args=[payment.dog_id])
        except Exception:
            pass

    if payment.status == "paid":
        return redirect(success_url)

    if request.method == "POST":
        payment.status = "paid"
        payment.save(update_fields=["status"])
        mark_penalties_paid(payment)
        return redirect(success_url)

    return render(
        request,
        "payments/mock_checkout.html",
        {
            "payment": payment,
            "success_url": success_url,
            "cancel_url": cancel_url,
        },
    )


@login_required
def penalties(request):
    penalties_qs = Penalty.objects.select_related("violation_type").filter(
        user=request.user
    )
    return render(request, 'payments/penalties.html', {'penalties': penalties_qs})


@csrf_exempt
def paymongo_webhook(request):
    try:
        payload = verify_webhook(request)
    except PaymongoError as exc:
        return HttpResponseBadRequest(str(exc))

    data = payload.get("data", {})
    attrs = data.get("attributes", {})
    session_data = attrs.get("data", {})
    session_id = session_data.get("id") or attrs.get("id")
    reference_number = session_data.get("attributes", {}).get("reference_number")
    payments = session_data.get("attributes", {}).get("payments") or []
    txn_id = payments[0].get("id") if payments else ""

    payment_obj = None
    if session_id:
        payment_obj = Payment.objects.filter(gateway_session_id=session_id).first()
    if not payment_obj and reference_number:
        payment_obj = Payment.objects.filter(reference=reference_number).first()

    if not payment_obj:
        return HttpResponse(status=200)

    payment_obj.status = "paid"
    payment_obj.gateway_txn_id = txn_id or payment_obj.gateway_txn_id
    payment_obj.save(update_fields=["status", "gateway_txn_id"])

    # Mark related penalties as paid (prefer dog link, else user).
    mark_penalties_paid(payment_obj)

    return HttpResponse(status=200)
