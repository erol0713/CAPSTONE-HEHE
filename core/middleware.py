from django.conf import settings
from django.http import HttpResponseRedirect


class AdminHostRedirectMiddleware:
    """
    Force admin access through a specific host (settings.ADMIN_HOST).
    Useful when keeping user traffic on localhost while limiting admin to a LAN IP.
    """

    def __init__(self, get_response):
        self.get_response = get_response
        self.admin_host = getattr(settings, "ADMIN_HOST", None)

    def __call__(self, request):
        if self.admin_host and request.path.startswith("/admin"):
            current_host = request.get_host().split(":")[0]
            if current_host != self.admin_host:
                scheme = "https" if request.is_secure() else "http"
                port = request.get_port()
                host_with_port = f"{self.admin_host}:{port}" if port else self.admin_host
                new_url = f"{scheme}://{host_with_port}{request.get_full_path()}"
                return HttpResponseRedirect(new_url)
        return self.get_response(request)
