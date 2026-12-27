from django.conf import settings
from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.db import models


class UserManager(BaseUserManager):
    def create_user(self, email, password):
        user = self.model(email=email.lower())
        user.set_password(password)  # stores a one-way hash, never the password
        user.save()
        return user

    def get_by_natural_key(self, email):
        return self.get(email=email.lower())


class User(AbstractBaseUser):
    """An email address and a password hash. Nothing else about a person is stored."""

    last_login = None  # drops the column Django would add
    email = models.EmailField(
        unique=True,
        error_messages={"unique": "That email can't be used for a new account."},
    )

    USERNAME_FIELD = "email"
    objects = UserManager()


class Project(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)


class Ticket(models.Model):
    class Type(models.TextChoices):
        BUG = "bug", "Bug"
        TASK = "task", "Task"
        TODO = "todo", "To-do"

    # The board in frontend/src/main.ts sorts these into columns: change both together.
    class Status(models.TextChoices):
        SUGGESTED = "suggested", "Suggested"
        NEW = "new", "New"
        ANALYSING = "analysing", "Analysing"
        FIXING = "fixing", "Fixing"
        WAITING = "waiting", "Waiting for approval"
        APPROVED = "approved", "Approved"
        MERGED = "merged", "Merged"
        NEEDS_YOU = "needs_you", "Needs you"
        REJECTED = "rejected", "Rejected"
        DISMISSED = "dismissed", "Dismissed"

    project = models.ForeignKey(Project, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, max_length=20_000)
    type = models.CharField(max_length=10, choices=Type)
    status = models.CharField(max_length=10, choices=Status, default=Status.NEW)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)
