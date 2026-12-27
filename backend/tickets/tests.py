from django.core.cache import cache
from django.test import Client, TestCase

from config.urls import urlpatterns

from .models import Project, Ticket, User

PASSWORD = "correct horse battery"
PUBLIC = {"", "static/<path:path>", "api/me", "api/signup", "api/login"}
METHODS = ["get", "post", "put", "patch", "delete"]


class BaseTest(TestCase):
    def setUp(self):
        cache.clear()
        self.alice = User.objects.create_user("alice@example.com", PASSWORD)
        self.bob = User.objects.create_user("bob@example.com", PASSWORD)
        self.project = Project.objects.create(owner=self.alice, name="Alice's secret project")
        self.ticket = Ticket.objects.create(
            project=self.project, title="Alice's secret ticket", type="bug"
        )

    def send(self, method, url, data=None):
        return getattr(self.client, method)(url, data or {}, content_type="application/json")

    def log_in(self, email, password=PASSWORD):
        return self.send("post", "/api/login", {"email": email, "password": password})


class SeparationTests(BaseTest):
    """These read the real list of addresses, so a new page is checked automatically."""

    def url(self, route):
        pk = self.ticket.pk if "tickets/<" in route else self.project.pk
        return "/" + route.replace("<int:pk>", str(pk))

    def test_logged_out_visitor_reaches_nothing_private(self):
        for route in (str(p.pattern) for p in urlpatterns):
            if route in PUBLIC:
                continue
            for method in METHODS:
                with self.subTest(route=route, method=method):
                    self.assertEqual(self.send(method, self.url(route)).status_code, 401)

    def test_other_user_cannot_open_or_change_anything(self):
        self.client.force_login(self.bob)
        change = {"name": "hacked", "title": "hacked", "type": "bug"}
        for route in (str(p.pattern) for p in urlpatterns):
            if "<int:pk>" not in route:
                continue
            answers = []
            for method in METHODS:
                with self.subTest(route=route, method=method):
                    response = self.send(method, self.url(route), change)
                    # 405 means the address has no such action for anyone.
                    self.assertIn(response.status_code, [404, 405])
                    self.assertNotIn(b"secret", response.content)
                    answers.append(response.status_code)
            self.assertIn(404, answers)
        self.project.refresh_from_db()
        self.ticket.refresh_from_db()
        self.assertEqual(self.project.name, "Alice's secret project")
        self.assertEqual(self.ticket.title, "Alice's secret ticket")
        self.assertEqual(Ticket.objects.count(), 1)

    def test_lists_and_profile_show_only_your_own(self):
        self.client.force_login(self.bob)
        self.assertEqual(self.client.get("/api/projects").json(), {"projects": []})
        self.assertEqual(self.client.get("/api/me").json(), {"email": "bob@example.com"})

    def test_request_cannot_choose_the_owner_or_project(self):
        self.client.force_login(self.bob)
        made = self.send("post", "/api/projects", {"name": "Mine", "owner": self.alice.pk}).json()
        self.assertEqual(Project.objects.get(pk=made["id"]).owner, self.bob)

        url = f"/api/projects/{made['id']}/tickets"
        ticket = self.send("post", url, {"title": "T", "type": "bug"}).json()
        self.send("patch", f"/api/tickets/{ticket['id']}", {"project": self.project.pk})
        self.assertEqual(Ticket.objects.get(pk=ticket["id"]).project_id, made["id"])


class AccountTests(BaseTest):
    def test_signup_logs_in_and_stores_only_a_hash(self):
        data = {"email": "New@Example.com", "password": " spaces kept here "}
        self.assertEqual(self.send("post", "/api/signup", data).status_code, 201)
        self.assertEqual(self.client.get("/api/projects").status_code, 200)
        user = User.objects.get(email="new@example.com")
        self.assertNotIn("spaces", user.password)
        self.assertTrue(user.check_password(" spaces kept here "))
        columns = {f.name for f in User._meta.concrete_fields}
        self.assertEqual(columns, {"id", "email", "password"})

    def test_signup_refuses_bad_details(self):
        for email, password in [
            ("ALICE@example.com", PASSWORD),  # taken, whatever the capitals
            ("not-an-email", PASSWORD),
            ("new@example.com", "short"),
            ("new@example.com", "password1234"),
            ("new@example.com", ""),
        ]:
            with self.subTest(email=email, password=password):
                data = {"email": email, "password": password}
                self.assertEqual(self.send("post", "/api/signup", data).status_code, 400)
        self.assertEqual(self.send("post", "/api/signup", {}).status_code, 400)

    def test_login_and_logout(self):
        self.assertEqual(self.log_in("Alice@Example.com").status_code, 200)
        self.assertEqual(self.client.get("/api/projects").status_code, 200)
        self.send("post", "/api/logout")
        self.assertEqual(self.client.get("/api/projects").status_code, 401)

    def test_failed_login_does_not_reveal_who_has_an_account(self):
        wrong = self.log_in("alice@example.com", "wrong")
        unknown = self.log_in("nobody@example.com", "wrong")
        self.assertEqual((wrong.status_code, wrong.content), (unknown.status_code, unknown.content))

    def test_account_locks_after_five_wrong_passwords(self):
        for _ in range(5):
            self.assertEqual(self.log_in("alice@example.com", "wrong").status_code, 401)
        self.assertEqual(self.log_in("alice@example.com").status_code, 429)
        self.assertEqual(self.log_in("bob@example.com").status_code, 200)

    def test_changes_need_the_csrf_token(self):
        strict = Client(enforce_csrf_checks=True)
        strict.force_login(self.alice)
        response = strict.post("/api/projects", {"name": "x"}, content_type="application/json")
        self.assertEqual(response.status_code, 403)


class TicketTests(BaseTest):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.alice)

    def test_create_edit_and_list(self):
        url = f"/api/projects/{self.project.pk}/tickets"
        made = self.send("post", url, {"title": "Broken", "description": "Why?", "type": "bug"})
        self.assertEqual((made.status_code, made.json()["status"]), (201, "new"))

        edited = self.send("patch", f"/api/tickets/{made.json()['id']}", {"status": "merged"})
        self.assertEqual(edited.json()["status"], "merged")
        self.assertEqual(edited.json()["description"], "Why?")
        self.assertEqual(len(self.client.get(url).json()["tickets"]), 2)

    def test_rename_project(self):
        self.send("patch", f"/api/projects/{self.project.pk}", {"name": "Renamed"})
        self.project.refresh_from_db()
        self.assertEqual(self.project.name, "Renamed")

    def test_bad_input_is_refused(self):
        url = f"/api/projects/{self.project.pk}/tickets"
        for data in [
            {"type": "bug"},
            {"title": "T", "type": "nonsense"},
            {"title": "T", "type": "bug", "status": "nonsense"},
            {"title": "x" * 201, "type": "bug"},
        ]:
            with self.subTest(data=data):
                self.assertEqual(self.send("post", url, data).status_code, 400)
        for body in ["not json", "[]"]:
            response = self.client.post(url, body, content_type="application/json")
            self.assertEqual(response.status_code, 400)
