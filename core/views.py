from django.conf import settings
from django.shortcuts import redirect, render


def home(request):
    admin_host = getattr(settings, "ADMIN_HOST", None)
    current_host = request.get_host().split(":")[0]
    if admin_host and current_host == admin_host:
        return redirect("staff_dashboard")
    return render(request, "core/index.html")
