from django import forms
from django.contrib.auth.password_validation import validate_password

from .models import Project, Ticket, User


class SignupForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["email", "password"]

    def clean_email(self):
        return self.cleaned_data["email"].lower()

    def clean_password(self):
        password = str(self.data["password"])  # untrimmed, exactly as typed
        validate_password(password, User(email=self.cleaned_data.get("email", "")))
        return password


# "owner" and "project" are left out on purpose: a request can't choose them.
class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ["name"]


class TicketForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ["title", "description", "type", "status"]
