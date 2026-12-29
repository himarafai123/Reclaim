from datetime import timedelta
from io import BytesIO

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from django.utils.timezone import localdate
from PIL import Image

from accounts.models import Notice, User

from .forms import ReportForm, sanitize
from .models import Match, Report
from .tasks import match_report, score


def listing(owner, kind="Lost", **changes):
    fields = dict(
        owner=owner,
        title="Canvas bag",
        category="Bags",
        date=localdate(),
        town="Kandy",
        colour="Blue",
        description="Bag by the lake",
        kind=kind,
        question="Inside label?",
        handover="Private gate seven",
    )
    return Report.objects.create(**{**fields, **changes})


class Reports(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.a = User.objects.create_user("one", email="one@example.org")
        cls.b = User.objects.create_user("two", email="two@example.org")
        cls.item = listing(cls.a)

    def test_public_privacy(self):
        for url in [
            reverse("api"),
            reverse("api-detail", args=[self.item.pk]),
            reverse("detail", args=[self.item.pk]),
        ]:
            result = self.client.get(url)
            self.assertContains(result, "Canvas bag")
            self.assertNotContains(result, self.item.handover)
            self.assertNotContains(result, self.a.email)
            self.assertIn("frame-ancestors 'none'", result["Content-Security-Policy"])

    def test_search(self):
        for params, n in [
            ({"q": "Blue"}, 1),
            ({"category": "Books"}, 0),
            ({"kind": "Found"}, 0),
            ({"town": "Kandy"}, 1),
            ({"q": "lake"}, 1),
        ]:
            self.assertEqual(self.client.get(reverse("api"), params).json()["count"], n)

    def test_private_hidden(self):
        self.item.hidden = True
        self.item.save()
        self.assertEqual(
            self.client.get(reverse("detail", args=[self.item.pk])).status_code, 404
        )
        self.assertEqual(self.client.get(reverse("api")).json()["count"], 0)

    def test_matching_repeat_safe(self):
        other = listing(self.b, "Found")
        listing(self.a, "Found")
        listing(self.b, "Found", hidden=True)
        match_report(str(self.item.pk))
        match_report(str(other.pk))
        self.assertEqual(Match.objects.count(), 2)
        self.assertEqual(Notice.objects.count(), 2)

    def test_time_order(self):
        self.assertEqual(
            score(
                self.item,
                listing(self.b, "Found", date=localdate() - timedelta(days=3)),
            ),
            0,
        )

    def test_no_future_dates(self):
        self.assertIn(
            "date", ReportForm({"date": localdate() + timedelta(days=1)}).errors
        )

    def test_upload_rejects_disguised_markup(self):
        with self.assertRaises(ValidationError):
            sanitize(SimpleUploadedFile("item.jpg", b"<svg>not a photo</svg>"))

    def test_strip_metadata(self):
        raw = BytesIO()
        img = Image.new("RGB", (1400, 40))
        exif = Image.Exif()
        exif[270] = "private metadata"
        img.save(raw, "JPEG", exif=exif)
        file = sanitize(SimpleUploadedFile("item.jpg", raw.getvalue()))
        with Image.open(file) as clean:
            self.assertFalse(clean.getexif())
            self.assertLessEqual(clean.width, 1280)

    def test_moderation(self):
        self.client.force_login(self.b)
        path = reverse("review", args=[self.item.pk])
        self.client.post(
            reverse("flag", args=[self.item.pk]), {"reason": "Misleading details"}
        )
        self.client.post(path, {"action": "hide"})
        self.item.refresh_from_db()
        self.assertFalse(self.item.hidden)
        self.b.is_staff = True
        self.b.save()
        self.assertContains(
            self.client.get(reverse("moderation")), "Misleading details"
        )
        self.client.post(path, {"action": "hide"})
        self.item.refresh_from_db()
        self.assertTrue(self.item.hidden)
        self.assertTrue(self.item.flag_set.get().reviewed)
