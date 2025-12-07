from functools import wraps
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect


def staff_required(view_func):
    @wraps(view_func)
    @login_required
    def _wrapped(request, *args, **kwargs):
        profile = getattr(request.user, 'userprofile', None)
        is_staff_member = request.user.is_staff or (
            profile and profile.role == 'staff'
        )
        if is_staff_member:
            return view_func(request, *args, **kwargs)
        return redirect('home')

    return _wrapped
