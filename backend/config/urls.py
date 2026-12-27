from django.conf import settings
from django.contrib.auth.decorators import login_not_required
from django.urls import path
from django.views.static import serve

from tickets import views

# shortcut: Django serves the page files itself, use a real web server when online
public_file = login_not_required(serve)

urlpatterns = [
    path("", public_file, {"path": "index.html", "document_root": settings.FRONTEND_DIR}),
    path("static/<path:path>", public_file, {"document_root": settings.FRONTEND_DIR}),
    path("api/me", views.me),
    path("api/signup", views.signup),
    path("api/login", views.log_in),
    path("api/logout", views.log_out),
    path("api/projects", views.projects),
    path("api/projects/<int:pk>", views.project),
    path("api/projects/<int:pk>/tickets", views.tickets),
    path("api/tickets/<int:pk>", views.ticket),
]
