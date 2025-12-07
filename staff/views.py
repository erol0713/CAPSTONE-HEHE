from datetime import timedelta
from django.contrib import messages
from django.db.models import Count, Max, Prefetch
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from payments.models import Payment, Penalty, ViolationType
from payments.forms import ViolationTypeForm
from .decorators import staff_required
from .forms import DogRecordForm, RequestCapturePromptForm, CaptureRecordForm
from .models import DogRecord
from user.models import AdoptionRequest, ReclaimRequest


def _create_penalty_record(dog_obj, violation, notes):
    """Create a penalty tied to the dog using the violation default amount."""
    Penalty.objects.create(
        dog=dog_obj,
        violation_type=violation,
        reason=notes or violation.name,
        amount=violation.amount,
    )


def _create_missing_penalties(dog_obj, violations, notes):
    """Create penalties for violations not already assigned to the dog."""
    existing_ids = set(
        dog_obj.penalties.values_list("violation_type_id", flat=True)
    )
    for violation in violations:
        if violation and violation.id not in existing_ids:
            _create_penalty_record(dog_obj, violation, notes)


def _apply_adoptable_rule(dog_obj):
    """Auto-set adoptable date based on status; reclaim/hold enforce 3-day rule."""
    today = timezone.now().date()
    if dog_obj.status == "available":
        dog_obj.adoptable_from = today
    elif dog_obj.status == "reclaim":
        dog_obj.adoptable_from = today + timedelta(days=3)
    return dog_obj


@staff_required
def dashboard(request):
    dog_total = DogRecord.objects.count()
    available_total = DogRecord.objects.filter(status="available").count()
    reclaim_total = DogRecord.objects.filter(status="reclaim").count()
    adopted_total = AdoptionRequest.objects.filter(status="approved").count()
    penalties_total = Penalty.objects.count()
    pending_adoptions = AdoptionRequest.objects.filter(status="pending").count()
    pending_reclaims = ReclaimRequest.objects.filter(status="pending").count()
    graph_total = max(
        available_total + reclaim_total + adopted_total + pending_adoptions + pending_reclaims,
        1,
    )
    graph_data = [
        {
            "label": "Available",
            "count": available_total,
            "percent": round(available_total / graph_total * 100, 1),
            "color": "var(--bs-success)",
        },
        {
            "label": "Reclaim",
            "count": reclaim_total,
            "percent": round(reclaim_total / graph_total * 100, 1),
            "color": "var(--bs-warning)",
        },
        {
            "label": "Adopted",
            "count": adopted_total,
            "percent": round(adopted_total / graph_total * 100, 1),
            "color": "var(--bs-secondary)",
        },
        {
            "label": "Adoption pending",
            "count": pending_adoptions,
            "percent": round(pending_adoptions / graph_total * 100, 1),
            "color": "var(--bs-primary)",
        },
        {
            "label": "Reclaim pending",
            "count": pending_reclaims,
            "percent": round(pending_reclaims / graph_total * 100, 1),
            "color": "var(--bs-info)",
        },
    ]
    return render(
        request,
        "staff/dashboard.html",
        {
            "dog_total": dog_total,
            "available_total": available_total,
            "reclaim_total": reclaim_total,
            "adopted_total": adopted_total,
            "penalties_total": penalties_total,
            "pending_adoptions": pending_adoptions,
            "pending_reclaims": pending_reclaims,
        "graph_data": graph_data,
        },
    )


@staff_required
def manage_dogs(request):
    dog_cards = []
    add_form = DogRecordForm()
    edit_target_id = None
    message = None
    message_class = "success"
    invalid_edit_form = None
    redirect_response = None

    if request.method == "POST":
        form_type = request.POST.get("form_type")
        if form_type == "add_dog":
            if request.POST.get("add_dog_submit") == "1":
                add_form = DogRecordForm(request.POST, request.FILES)
                if add_form.is_valid():
                    new_dog = add_form.save(commit=False)
                    _apply_adoptable_rule(new_dog)
                    new_dog.save()
                    extra_violations = add_form.cleaned_data.get("penalty_violations") or []
                    notes = add_form.cleaned_data.get("penalty_notes")
                    _create_missing_penalties(new_dog, extra_violations, notes)
                    messages.success(request, "Dog added.")
                    redirect_response = redirect("manage_dogs")
                else:
                    message = "Please fix the errors below."
                    message_class = "danger"
            else:
                add_form = DogRecordForm()
        elif form_type == "edit_dog":
            edit_target_id = request.POST.get("dog_id")
            dog_obj = DogRecord.objects.filter(pk=edit_target_id).first()
            if not dog_obj:
                messages.error(request, "Dog not found or may have been removed.")
                redirect_response = redirect("manage_dogs")
                edit_target_id = None
                invalid_edit_form = None
            else:
                invalid_edit_form = DogRecordForm(request.POST, request.FILES, instance=dog_obj)
                if invalid_edit_form.is_valid():
                    updated_dog = invalid_edit_form.save(commit=False)
                    _apply_adoptable_rule(updated_dog)
                    updated_dog.save()
                    extra_violations = invalid_edit_form.cleaned_data.get("penalty_violations") or []
                    notes = invalid_edit_form.cleaned_data.get("penalty_notes")
                    _create_missing_penalties(updated_dog, extra_violations, notes)
                    messages.success(request, "Dog updated.")
                    invalid_edit_form = None
                    redirect_response = redirect("manage_dogs")
                else:
                    message = "Please fix the errors below."
                    message_class = "danger"
        elif form_type == "delete_dog":
            edit_target_id = None
            invalid_edit_form = None
            dog_id = request.POST.get("dog_id")
            dog_obj = DogRecord.objects.filter(pk=dog_id).first()
            if not dog_obj:
                messages.error(request, "Dog not found or may have already been deleted.")
            else:
                dog_name = dog_obj.name
                dog_obj.delete()
                messages.success(request, f"{dog_name} deleted.")
                redirect_response = redirect("manage_dogs")

    if redirect_response:
        return redirect_response

    for dog in (
        DogRecord.objects.select_related("penalty_violation")
        .prefetch_related("penalties__violation_type")
        .all()
    ):
        if invalid_edit_form and str(dog.id) == str(edit_target_id):
            edit_form = invalid_edit_form
        else:
            edit_form = DogRecordForm(instance=dog)
        dog_cards.append(
            {
                "dog": dog,
                "edit_form": edit_form,
            }
        )

    return render(
        request,
        "staff/manage_dogs.html",
        {
            "dog_cards": dog_cards,
            "add_form": add_form,
            "edit_target_id": edit_target_id,
            "message": message,
            "message_class": message_class,
            "today": timezone.now().date(),
        },
    )



@staff_required
def captured_reports_admin(request):
    request_form = RequestCapturePromptForm(request.POST or None)
    success = False

    if request.method == "POST":
        if request_form.is_valid():
            success = True
            request_form = RequestCapturePromptForm()

    return render(
        request,
        "staff/captured_reports_admin.html",
        {
            "reports": [],
            "disabled": True,
            "request_form": request_form,
            "success": success,
        },
    )


@staff_required
def match_dogs(request):
    capture_form = CaptureRecordForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and capture_form.is_valid():
        capture_form.save()
        messages.success(request, "Capture record added.")
        return redirect("match_dogs")

    dogs = (
        DogRecord.objects.filter(status__in=["available", "reclaim"])
        .annotate(
            capture_count=Count("captures"),
            last_captured=Max("captures__captured_at"),
            penalty_count=Count("penalties"),
        )
        .prefetch_related("captures", "penalties__violation_type")
        .order_by("-capture_count", "name")
    )
    history_dogs = DogRecord.objects.filter(status__in=["adopted", "reclaimed"]).prefetch_related(
        Prefetch(
            "adoption_requests",
            queryset=AdoptionRequest.objects.filter(status="approved")
            .select_related("user")
            .order_by("-created_at"),
            to_attr="approved_adoption_requests",
        ),
        Prefetch(
            "reclaim_requests",
            queryset=ReclaimRequest.objects.filter(status="approved")
            .select_related("user")
            .order_by("-created_at"),
            to_attr="approved_reclaim_requests",
        ),
        Prefetch(
            "payment_set",
            queryset=Payment.objects.filter(status="paid").order_by("-created_at"),
            to_attr="paid_payments",
        ),
    )
    history_entries = []
    for dog in history_dogs:
        history_req = None
        entry_type = None
        if dog.status == "adopted":
            history_req = dog.approved_adoption_requests[0] if dog.approved_adoption_requests else None
            entry_type = "Adopted"
        elif dog.status == "reclaimed":
            history_req = dog.approved_reclaim_requests[0] if dog.approved_reclaim_requests else None
            entry_type = "Reclaimed"
        if not entry_type:
            continue
        payment = dog.paid_payments[0] if getattr(dog, "paid_payments", None) else None
        history_entries.append(
            {
                "dog": dog,
                "type": entry_type,
                "user": getattr(history_req, "user", None),
                "date": payment.created_at if payment else history_req.created_at if history_req else dog.created_at,
                "notes": history_req.message if history_req else "",
            }
        )
    history_entries.sort(key=lambda entry: entry["date"] or timezone.now(), reverse=True)
    return render(
        request,
        "staff/match_dogs.html",
        {
            "dogs": dogs,
            "capture_form": capture_form,
            "history_entries": history_entries,
        },
    )


@staff_required
def adoption_requests(request):
    requests_qs = AdoptionRequest.objects.select_related("dog", "user").order_by("-created_at")
    reclaim_qs = ReclaimRequest.objects.select_related("dog", "user").order_by("-created_at")

    if request.method == "POST":
        request_id = request.POST.get("request_id")
        action = request.POST.get("action")
        request_type = request.POST.get("request_type", "adopt")
        if action in ["approve", "decline"] and request_id:
            if request_type == "reclaim":
                reclaim_obj = get_object_or_404(ReclaimRequest, pk=request_id)
                reclaim_obj.status = "approved" if action == "approve" else "declined"
                reclaim_obj.save(update_fields=["status"])
                messages.success(
                    request,
                    f"Reclaim request for {reclaim_obj.dog.name} set to {reclaim_obj.status}.",
                )
            else:
                adoption_obj = get_object_or_404(AdoptionRequest, pk=request_id)
                adoption_obj.status = "approved" if action == "approve" else "declined"
                adoption_obj.save(update_fields=["status"])
                messages.success(request, f"Adoption request for {adoption_obj.dog.name} set to {adoption_obj.status}.")
            return redirect("adoption_requests_admin")

    return render(
        request,
        "staff/adoption_requests.html",
        {
            "requests": requests_qs,
            "reclaim_requests": reclaim_qs,
            "disabled": False,
        },
    )


@staff_required
def reclaim_requests(request):
    requests_qs = ReclaimRequest.objects.select_related("dog", "user").all()

    if request.method == "POST":
        request_id = request.POST.get("request_id")
        action = request.POST.get("action")
        if action in ["approve", "decline"] and request_id:
            reclaim_obj = get_object_or_404(ReclaimRequest, pk=request_id)
            reclaim_obj.status = "approved" if action == "approve" else "declined"
            reclaim_obj.save(update_fields=["status"])
            messages.success(
                request,
                f"Reclaim request for {reclaim_obj.dog.name} set to {reclaim_obj.status}.",
            )
            return redirect("reclaim_requests_admin")

    return render(
        request,
        "staff/reclaim_requests.html",
        {
            "requests": requests_qs,
        },
    )


@staff_required
def payments_admin(request):
    payments = (
        Payment.objects.select_related("user", "dog")
        .order_by("-created_at")
    )
    penalties = Penalty.objects.select_related("user", "violation_type", "dog").all()
    violation_types = ViolationType.objects.all()

    violation_form = ViolationTypeForm(prefix="violation")

    if request.method == "POST" and "violation-submit" in request.POST:
        violation_form = ViolationTypeForm(request.POST, prefix="violation")
        if violation_form.is_valid():
            violation_form.save()
            return redirect("payments_admin")

    return render(
        request,
        "staff/payments_admin.html",
        {
            "payments": payments,
            "penalties": penalties,
            "violation_form": violation_form,
            "violation_types": violation_types,
        },
    )
