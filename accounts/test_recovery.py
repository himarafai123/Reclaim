from datetime import timedelta
from urllib.parse import urlsplit

from django.core import mail
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import User


@override_settings(SITE_URL="https://reclaim.example")
class RecoveryTests(TestCase):
    def setUp(self):
        cache.clear()
        self.password = "A-strong-Sample!1984"
        self.user = User.objects.create_user(
            "ExampleUser", "me@example.org", self.password
        )

    def test_fresh_session_accepts_same_credentials(self):
        fields = {"username": self.user.username, "password": self.password}
        self.assertRedirects(self.client.post(reverse("login"), fields), "/")
        session = self.client.session
        session.set_expiry(timedelta(days=-1))
        session.save()
        self.assertEqual(self.client.get(reverse("mine")).status_code, 302)
        self.assertRedirects(self.client.post(reverse("login"), fields), "/")

    def test_email_and_unique_username_ignore_capitalization(self):
        for identifier in ("exampleuser", "ME@EXAMPLE.ORG"):
            self.client.logout()
            response = self.client.post(reverse("login"), {"username": identifier, "password": self.password})
            self.assertRedirects(response, "/")
            self.assertEqual(self.client.session.get_expiry_age(), 86400)

    def test_remember_reopen_and_sign_out(self):
        from django.test import Client
        from django.conf import settings

        response = self.client.post(reverse("login"), {
            "username": self.user.email, "password": self.password, "remember": "on", "next": reverse("mine")
        })
        self.assertRedirects(response, reverse("mine"))
        cookie = response.cookies[settings.SESSION_COOKIE_NAME]
        self.assertEqual(int(cookie["max-age"]), 30 * 86400)
        fresh = Client()
        fresh.cookies[settings.SESSION_COOKIE_NAME] = cookie.value
        self.assertEqual(fresh.get(reverse("mine")).status_code, 200)
        fresh.post(reverse("logout"))
        self.assertEqual(self.client.get(reverse("mine")).status_code, 302)

    def test_pending_cannot_sign_in_by_email(self):
        self.user.pending = True
        self.user.is_active = False
        self.user.save()
        response = self.client.post(reverse("login"), {"username": self.user.email, "password": self.password})
        self.assertContains(response, "verify your email first")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_recovery_round_trip(self):
        for _ in range(2):
            self.assertRedirects(
                self.client.post(reverse("password_reset"), {"email": self.user.email}),
                reverse("password_reset_done"),
            )
        self.assertEqual(len(mail.outbox), 1)
        body = mail.outbox[0].body
        self.assertIn(self.user.username, body)
        link = next(line for line in body.splitlines() if line.startswith("https://"))
        self.assertEqual(urlsplit(link).netloc, "reclaim.example")
        path = urlsplit(link).path
        clean = self.client.get(path).url
        self.assertContains(self.client.get(clean), "new_password1")
        new = "Another-long-sample!4932"
        self.assertRedirects(
            self.client.post(clean, {"new_password1": new, "new_password2": new}),
            reverse("password_reset_complete"),
        )
        self.assertContains(self.client.get(path), "already used")
        self.user.refresh_from_db()
        self.assertFalse(self.user.check_password(self.password))
        self.assertTrue(self.user.check_password(new))

    def test_pending_and_unknown_accounts_do_not_receive_resets(self):
        self.user.pending = True
        self.user.is_active = False
        self.user.save()
        for email in (self.user.email, "absent@example.org"):
            self.assertRedirects(
                self.client.post(reverse("password_reset"), {"email": email}),
                reverse("password_reset_done"),
            )
        self.assertEqual(len(mail.outbox), 0)
