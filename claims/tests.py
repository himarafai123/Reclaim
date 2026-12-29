from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.test import Client, TestCase
from django.urls import reverse

from accounts.models import User
from reports.tests import listing

from .models import Claim
from .services import apply, transition


class Workflow(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.a, cls.b, cls.c = [
            User.objects.create_user(n, email=f"{n}@example.org")
            for n in ["lena", "ajay", "nimal"]
        ]
        cls.item = listing(cls.a, "Found")
        cls.claim = apply(cls.b, cls.item.pk, "green label")
        cls.thread = reverse("thread", args=[cls.claim.pk])
        cls.send = reverse("send", args=[cls.claim.pk])
        cls.detail = reverse("detail", args=[cls.item.pk])

    def setUp(self):
        cache.clear()
        self.client.force_login(self.b)

    def decide(self, action):
        transition(self.a, self.item.pk, action, self.claim.pk)

    def test_no_self_claim(self):
        self.client.force_login(self.a)
        self.assertEqual(
            self.client.post(
                reverse("submit", args=[self.item.pk]), {"answer": "answer"}
            ).status_code,
            403,
        )

    def test_duplicates(self):
        apply(self.b, self.item.pk, "different answer")
        self.assertEqual(Claim.objects.count(), 1)
        self.assertEqual(Claim.objects.get().answer, "green label")

    def test_pending_secrecy(self):
        self.assertNotContains(self.client.get(self.detail), self.item.handover)
        self.assertEqual(self.client.get(self.thread).status_code, 404)
        self.client.force_login(self.c)
        self.assertNotContains(self.client.get(self.detail), "green label")

    def test_owner_only_approval(self):
        url = reverse("decide", args=[self.item.pk, self.claim.pk, "approve"])
        self.assertEqual(self.client.post(url).status_code, 404)
        self.assertEqual(self.client.get(url).status_code, 405)

    def test_approval_and_return(self):
        other = apply(self.c, self.item.pk, "my answer")
        self.decide("approve")
        other.refresh_from_db()
        self.assertEqual(other.status, "declined")
        self.assertContains(self.client.get(self.thread), self.item.handover)
        self.client.post(self.send, {"body": "<script>text</script>"})
        self.assertContains(self.client.get(self.thread), "&lt;script&gt;")
        self.decide("return")
        self.assertEqual(self.client.post(self.send, {"body": "more"}).status_code, 404)
        self.assertEqual(self.item.events.count(), 4)

    def test_database_prevents_two_winners(self):
        self.decide("approve")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Claim.objects.create(
                report=self.item, applicant=self.c, status="approved", answer="test"
            )

    def test_unrelated_user_cannot_read_or_send(self):
        self.decide("approve")
        self.client.force_login(self.c)
        self.assertEqual(self.client.get(self.thread).status_code, 404)
        self.assertEqual(self.client.post(self.send, {"body": "test"}).status_code, 404)

    def test_revocation(self):
        self.decide("approve")
        self.decide("cancel")
        self.assertEqual(self.client.get(self.thread).status_code, 404)
        self.assertNotContains(self.client.get(self.detail), self.item.handover)

    def test_csrf_enforced(self):
        browser = Client(enforce_csrf_checks=True)
        browser.force_login(self.a)
        self.assertEqual(
            browser.post(reverse("close", args=[self.item.pk])).status_code, 403
        )

    def test_hide_stops_messages(self):
        self.decide("approve")
        self.item.hidden = True
        self.item.save()
        self.assertEqual(self.client.get(self.thread).status_code, 404)
        self.assertEqual(self.client.post(self.send, {"body": "more"}).status_code, 404)
