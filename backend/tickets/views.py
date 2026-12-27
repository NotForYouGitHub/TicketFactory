import hashlib
import json

from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_not_required
from django.core.cache import cache
from django.core.exceptions import BadRequest
from django.forms.models import model_to_dict
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .forms import ProjectForm, SignupForm, TicketForm
from .models import Project, Ticket, User

LOGIN_TRIES = 5
LOCK_SECONDS = 15 * 60


# Every lookup of private data starts from one of these two functions.
def my_projects(request):
    return Project.objects.filter(owner=request.user)


def my_tickets(request):
    return Ticket.objects.filter(project__owner=request.user)


def read_json(request):
    try:
        data = json.loads(request.body)
    except ValueError:
        raise BadRequest("Not valid JSON")
    if not isinstance(data, dict):
        raise BadRequest("Expected a JSON object")
    return data


def form_errors(form):
    return JsonResponse({"errors": form.errors}, status=400)


def project_json(project):
    return {"id": project.pk, "name": project.name}


def ticket_json(ticket):
    return {
        "id": ticket.pk,
        "title": ticket.title,
        "description": ticket.description,
        "type": ticket.type,
        "status": ticket.status,
        "created": ticket.created,
        "updated": ticket.updated,
    }


# --- Accounts ---


@login_not_required
@ensure_csrf_cookie
@require_GET
def me(request):
    user = request.user
    return JsonResponse({"email": user.email if user.is_authenticated else None})


@login_not_required
@require_POST
def signup(request):
    form = SignupForm(read_json(request))
    if not form.is_valid():
        return form_errors(form)
    user = User.objects.create_user(**form.cleaned_data)
    login(request, user)
    return JsonResponse({"email": user.email}, status=201)


@login_not_required
@require_POST
def log_in(request):
    data = read_json(request)
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    # Count the try before checking it, so guesses sent at the same time all count.
    key = "login:" + hashlib.sha256(email.encode()).hexdigest()
    cache.add(key, 0, LOCK_SECONDS)
    if cache.incr(key) > LOGIN_TRIES:
        return JsonResponse({"error": "Too many tries. Wait 15 minutes."}, status=429)

    user = authenticate(request, username=email, password=password)
    if user is None:
        # Same answer for a wrong password and an unknown email.
        return JsonResponse({"error": "Wrong email or password."}, status=401)
    cache.delete(key)
    login(request, user)
    return JsonResponse({"email": user.email})


@require_POST
def log_out(request):
    logout(request)
    return JsonResponse({})


# --- Projects and tickets ---


@require_http_methods(["GET", "POST"])
def projects(request):
    if request.method == "GET":
        found = my_projects(request).order_by("name", "pk")
        return JsonResponse({"projects": [project_json(p) for p in found]})
    form = ProjectForm(read_json(request), instance=Project(owner=request.user))
    if not form.is_valid():
        return form_errors(form)
    return JsonResponse(project_json(form.save()), status=201)


@require_http_methods(["PATCH"])
def project(request, pk):
    found = get_object_or_404(my_projects(request), pk=pk)
    form = ProjectForm(read_json(request), instance=found)
    if not form.is_valid():
        return form_errors(form)
    return JsonResponse(project_json(form.save()))


@require_http_methods(["GET", "POST"])
def tickets(request, pk):
    parent = get_object_or_404(my_projects(request), pk=pk)
    if request.method == "GET":
        found = parent.ticket_set.order_by("-updated")
        return JsonResponse({"tickets": [ticket_json(t) for t in found]})
    data = {"status": Ticket.Status.NEW, **read_json(request)}
    form = TicketForm(data, instance=Ticket(project=parent))
    if not form.is_valid():
        return form_errors(form)
    return JsonResponse(ticket_json(form.save()), status=201)


@require_http_methods(["PATCH"])
def ticket(request, pk):
    found = get_object_or_404(my_tickets(request), pk=pk)
    # Fields the request leaves out keep their current value.
    data = {**model_to_dict(found, TicketForm.Meta.fields), **read_json(request)}
    form = TicketForm(data, instance=found)
    if not form.is_valid():
        return form_errors(form)
    return JsonResponse(ticket_json(form.save()))
