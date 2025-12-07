from decimal import Decimal
import time

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from payments.models import Payment
from payments.providers import PaymongoError, start_payment
from staff.decorators import staff_required
from staff.models import DogRecord
from .forms import AdoptionRequestForm, ReclaimRequestForm
from .models import AdoptionRequest, ReclaimRequest


@login_required
def dashboard(request):
    return render(request, 'user/dashboard.html')


@login_required
def notifications(request):
    return render(request, 'user/notifications.html')


@login_required
def settings_view(request):
    return render(request, 'user/settings.html')


@staff_required
def staff_shortcuts(request):
    """Quick links for staff to jump into dog management and adoption requests."""
    return render(request, 'user/staff_shortcuts.html')


def _submit_adoption_request(user, dog, message=""):
    request_obj, _ = AdoptionRequest.objects.update_or_create(
        user=user,
        dog=dog,
        defaults={
            "message": message or "",
            "status": "pending",
        },
    )
    return request_obj


def adopt_dog(request):
    listed_dogs = (
        DogRecord.objects.filter(
            status__in=["available", "reclaim"],
        )
        .annotate(
            unpaid_total=Sum(
                "penalties__amount",
                filter=Q(penalties__paid=False),
            )
        )
        .order_by("status", "name")
    )
    dog_cards = []
    if request.user.is_authenticated:
        adoption_map = {
            req.dog_id: req
            for req in AdoptionRequest.objects.filter(user=request.user, dog__in=listed_dogs)
        }
        reclaim_map = {
            req.dog_id: req
            for req in ReclaimRequest.objects.filter(user=request.user, dog__in=listed_dogs)
        }
    else:
        adoption_map = {}
        reclaim_map = {}
    for dog in listed_dogs:
        dog_cards.append(
            {
                "dog": dog,
                "adoption_request": adoption_map.get(dog.id),
                "reclaim_request": reclaim_map.get(dog.id),
            }
        )
    # Guests can browse; if they try to post, send them to login first.
    if request.method == "POST":
        return redirect("login")

    return render(
        request,
        "user/adopt_dog.html",
        {
            "dog_cards": dog_cards,
        },
    )


@login_required
def adopt_dog_detail(request, dog_id):
    dog = get_object_or_404(
        DogRecord.objects.prefetch_related("penalties__violation_type"),
        pk=dog_id,
        status__in=["available", "reclaim", "adopted", "reclaimed"],
    )
    unpaid_penalties = dog.penalties.filter(paid=False)
    outstanding_total = unpaid_penalties.aggregate(total=Sum("amount"))["total"] or Decimal("0")
    can_adopt = dog.status == "available"
    is_reclaim = dog.status == "reclaim"
    adoption_request = None
    if request.user.is_authenticated:
        adoption_request = (
            AdoptionRequest.objects.filter(user=request.user, dog=dog)
            .order_by("-created_at")
            .first()
        )
    adoption_form = None
    if can_adopt and (not adoption_request or adoption_request.status == "declined"):
        adoption_form = AdoptionRequestForm(request.POST or None, user=request.user, initial={"dog": dog})
    reclaim_request = None
    reclaim_form = None
    if is_reclaim and request.user.is_authenticated:
        reclaim_request = (
            ReclaimRequest.objects.filter(user=request.user, dog=dog)
            .order_by("-created_at")
            .first()
        )
        if not reclaim_request or reclaim_request.status == "declined":
            reclaim_form = ReclaimRequestForm(request.POST or None, user=request.user, dog=dog)

    action = request.POST.get("action") if request.method == "POST" else None
    if request.method == "POST":
        if action == "reclaim_request" and is_reclaim:
            if reclaim_form and reclaim_form.is_valid():
                reclaim_form.save()
                messages.success(request, "Reclaim request submitted. Wait for staff approval before paying fees.")
                return redirect("adoption_detail", dog_id=dog.id)
        elif action == "adopt_request" and can_adopt:
            if adoption_form and adoption_form.is_valid():
                _submit_adoption_request(
                    request.user,
                    dog,
                    adoption_form.cleaned_data.get("message", ""),
                )
                messages.success(request, "Adoption request submitted. Wait for admin approval before paying fees.")
                return redirect("adoption_detail", dog_id=dog.id)
        elif action == "pay_penalties" and outstanding_total > 0:
            if dog.status not in ["available", "reclaim"]:
                messages.error(request, "This dog is no longer pending payment.")
                return redirect("adoption_detail", dog_id=dog.id)
            if is_reclaim and (not reclaim_request or reclaim_request.status != "approved"):
                messages.error(request, "Wait for admin approval of your reclaim request before paying.")
                return redirect("adoption_detail", dog_id=dog.id)
            if can_adopt and (not adoption_request or adoption_request.status != "approved"):
                messages.error(request, "Wait for admin approval of your adoption request before paying.")
                return redirect("adoption_detail", dog_id=dog.id)
            reference = f"penalty-{dog.id}-{int(time.time())}"
            success_url = request.build_absolute_uri(
                reverse("payment_success") + f"?ref={reference}"
            )
            cancel_url = request.build_absolute_uri(reverse("penalties"))
            payment = Payment.objects.create(
                user=request.user,
                dog=dog,
                amount=outstanding_total,
                method="gcash",
                reference=reference,
                status="pending",
            )
            try:
                session = start_payment(
                    payment=payment,
                    description=f"Penalty payment for {dog.name}",
                    success_url=success_url,
                    cancel_url=cancel_url,
                    email=request.user.email,
                )
            except PaymongoError as exc:
                messages.error(request, f"Unable to start payment: {exc}")
            else:
                return redirect(session.checkout_url)

    # Hide the dog selector on the detail page; render as hidden input only.
    if adoption_form:
        adoption_form.fields["dog"].widget = forms.HiddenInput()
    return render(
        request,
        "user/adopt_dog_detail.html",
        {
            "dog": dog,
            "adoption_form": adoption_form,
            "adoption_request": adoption_request,
            "outstanding_total": outstanding_total,
            "unpaid_penalties": unpaid_penalties,
            "can_adopt": can_adopt,
            "is_reclaim": is_reclaim,
            "reclaim_request": reclaim_request,
            "reclaim_form": reclaim_form,
        },
    )
