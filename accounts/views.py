from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from .forms import LoginForm, RegisterForm, ProfileForm, StaffCreateForm
from .models import UserProfile
from payments.models import Payment
from staff.decorators import staff_required


def _get_safe_next(request):
    next_url = request.GET.get("next") or request.POST.get("next")
    if next_url and url_has_allowed_host_and_scheme(
        url=next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return next_url
    return ""


def login_view(request):
    form = LoginForm(request.POST or None)
    next_url = _get_safe_next(request)
    if request.method == 'POST' and form.is_valid():
        user = authenticate(
            request,
            username=form.cleaned_data['username'],
            password=form.cleaned_data['password'],
        )
        if user:
            login(request, user)
            if next_url:
                return redirect(next_url)
            # Staff/superusers land in staff dashboard; others to home
            if user.is_staff or getattr(user, "userprofile", None) and user.userprofile.role == "staff":
                return redirect('staff_dashboard')
            return redirect('home')
        form.add_error(None, 'Invalid credentials')
    return render(request, 'accounts/login.html', {'form': form, 'next_url': next_url})


def logout_view(request):
    logout(request)
    return redirect('home')


def register_view(request):
    form = RegisterForm(request.POST or None)
    next_url = _get_safe_next(request)
    if request.method == 'POST' and form.is_valid():
        form.save()
        if next_url:
            return redirect(f"{redirect('login').url}?next={next_url}")
        return redirect('login')
    return render(request, 'accounts/register.html', {'form': form, 'next_url': next_url})


def _profile_payload(request):
    """Shared profile form handling for both user and staff screens."""
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    form = ProfileForm(request.POST or None, request.FILES or None, instance=profile)
    saved = False
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Profile updated.')
        saved = True
    return profile, form, saved


@login_required
def profile_view(request):
    profile, form, saved = _profile_payload(request)

    # Staff/admin accounts use the dedicated staff profile page.
    if request.user.is_staff or profile.role == "staff":
        return redirect('staff_profile')

    if saved:
        return redirect('profile')

    payments = (
        Payment.objects.filter(user=request.user, status="paid")
        .select_related("dog")
        .order_by("-created_at")
    )
    return render(
        request,
        'accounts/profile.html',
        {
            'profile': profile,
            'form': form,
            'payments': payments,
        },
    )


@staff_required
def staff_profile_view(request):
    profile, form, saved = _profile_payload(request)
    if saved:
        return redirect('staff_profile')
    payments = (
        Payment.objects.filter(user=request.user, status="paid")
        .select_related("dog")
        .order_by("-created_at")
    )
    return render(
        request,
        'accounts/profile_staff.html',
        {'profile': profile, 'form': form, 'payments': payments},
    )


@login_required
def staff_create_view(request):
    if not request.user.is_staff:
        return redirect('home')
    form = StaffCreateForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Staff account created.")
        return redirect("staff_dashboard")
    return render(request, "accounts/staff_create.html", {"form": form})
