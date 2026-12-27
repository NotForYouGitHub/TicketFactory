from django.contrib.auth.middleware import LoginRequiredMiddleware
from django.http import JsonResponse


class PrivateByDefaultMiddleware(LoginRequiredMiddleware):
    """Every address needs a login unless its view is marked login_not_required."""

    def handle_no_permission(self, request, view_func):
        return JsonResponse({"error": "Please log in."}, status=401)

    def process_response(self, request, response):
        # Keeps private data out of the browser's cache after logging out.
        response["Cache-Control"] = "no-store"
        return response
