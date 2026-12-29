from unittest.mock import patch

from django.core import mail, signing
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from .models import User
from .tasks import verification


class AccountTests(TestCase):
    def setUp(self):
        cache.clear()

    @patch("accounts.views.verification", wraps=verification)
    def test_signup_requires_email_verification(self, send):
        password = "Jasmine.demo!1144"
        self.client.post(
            reverse("signup"),
            dict(
                username="testname",
                email="TEST@example.org",
                password1=password,
                password2=password,
            ),
        )
        user = User.objects.get()
        self.assertFalse(user.is_active)
        self.assertTrue(user.password.startswith("argon2"))
        self.assertEqual(user.email, "test@example.org")
        self.assertEqual(
            self.client.post(
                reverse("login"), dict(username=user.username, password=password)
            ).status_code,
            200,
        )
        self.assertNotIn("_auth_user_id", self.client.session)
        send.assert_called_once_with(user.pk)
        link = mail.outbox[-1].body.splitlines()[-1].split("8000")[-1]
        self.assertEqual(self.client.get(link).status_code, 200)
        self.assertFalse(User.objects.get().is_active)
        self.assertRedirects(self.client.post(link), reverse("login"))
        self.assertRedirects(
            self.client.post(
                reverse("login"), dict(username=user.username, password=password)
            ),
            reverse("home"),
        )
        self.assertEqual(self.client.post(link).status_code, 400)

    @patch("accounts.views.verification.delay", side_effect=AssertionError)
    def test_resend_delivers_once_without_worker(self, enqueue):
        User.objects.create_user(
            "pending", email="pending@example.org", is_active=False, pending=True
        )
        for _ in range(2):
            self.client.post(reverse("resend"), {"email": "pending@example.org"})
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["pending@example.org"])
        enqueue.assert_not_called()

    @patch("accounts.views.verification", side_effect=TimeoutError("private"))
    def test_signup_timeout_keeps_account_pending(self, send):
        with self.assertLogs("accounts.views", level="ERROR") as logs:
            response = self.client.post(
                reverse("signup"),
                dict(
                    username="pending",
                    email="pending@example.org",
                    password1="Jasmine.demo!1144",
                    password2="Jasmine.demo!1144",
                ),
            )
        self.assertNotIn("private", str(logs.output))
        self.assertContains(response, "Resend verification email", status_code=503)
        self.assertTrue(User.objects.get().pending)
        self.assertFalse(User.objects.get().is_active)

    def test_invalid_token(self):
        self.assertEqual(
            self.client.post(reverse("confirm", args=["bad"])).status_code, 400
        )

    def test_disabled_account_cannot_be_reactivated(self):
        user = User.objects.create_user("x", email="x@example.com", is_active=False)
        token = signing.dumps([user.pk, user.email], salt="confirm-account")
        self.assertEqual(
            self.client.post(reverse("confirm", args=[token])).status_code, 400
        )

    def test_login_lockout(self):
        for _ in range(5):
            response = self.client.post(
                reverse("login"), {"username": "unknown", "password": "never"}
            )
        self.assertEqual(response.status_code, 429)

    def test_private_inbox(self):
        user = User.objects.create_user("one", email="one@example.org")
        user.alerts.create(text="Only for account one")
        self.client.force_login(
            User.objects.create_user("two", email="two@example.org")
        )
        self.assertNotContains(
            self.client.get(reverse("inbox")), "Only for account one"
        )
        self.client.post(reverse("read"))
        self.assertFalse(user.alerts.get().read)
