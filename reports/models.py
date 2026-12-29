import uuid

from django.conf import settings
from django.core.validators import MaxValueValidator
from django.db import models
from django.utils import timezone

from .catalog import CATEGORIES, TOWNS


class Report(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name="reports", on_delete=models.CASCADE
    )
    kind = models.CharField(
        max_length=5, choices=[("Lost", "Lost"), ("Found", "Found")]
    )
    title = models.CharField(max_length=80)
    category = models.CharField(max_length=24, choices=[(k, k) for k in CATEGORIES])
    colour = models.CharField(max_length=30)
    town = models.CharField(max_length=40, choices=[(k, k) for k in sorted(TOWNS)])
    date = models.DateField(validators=[MaxValueValidator(timezone.localdate)])
    description = models.TextField(max_length=600)
    question = models.CharField(
        max_length=190,
        help_text="Ask about a detail that is missing from the public description.",
    )
    handover = models.CharField(
        max_length=260,
        help_text="Private until approval. Suggest a staffed public meeting point. Never include a home address.",
    )
    state = models.CharField(
        max_length=12,
        default="open",
        choices=[(x, x) for x in ("open", "reserved", "returned", "closed")],
    )
    hidden = models.BooleanField(default=False)
    created = models.DateTimeField(auto_now_add=True)
    sample = models.CharField(max_length=24, blank=True)

    class Meta:
        ordering = ["-created"]
        indexes = [models.Index(fields=["state", "hidden", "category", "kind"])]

    def __str__(self):
        return self.title


class Photo(models.Model):
    report = models.ForeignKey(Report, related_name="photos", on_delete=models.CASCADE)
    image = models.ImageField(upload_to="items/")

    def __str__(self):
        return f"Photo {self.pk}"


class Match(models.Model):
    source = models.ForeignKey(
        Report, on_delete=models.CASCADE, related_name="suggestions"
    )
    target = models.ForeignKey(Report, on_delete=models.CASCADE, related_name="paired")
    score = models.PositiveSmallIntegerField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["source", "target"], name="unique_pair")
        ]

    def __str__(self):
        return f"Match {self.pk}"


class Flag(models.Model):
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    report = models.ForeignKey(Report, on_delete=models.CASCADE)
    reason = models.CharField(max_length=400)
    reviewed = models.BooleanField(default=False)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["author", "report"], name="one_flag")
        ]

    def __str__(self):
        return f"Flag {self.pk}"


class Event(models.Model):
    report = models.ForeignKey(Report, on_delete=models.CASCADE, related_name="events")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    action = models.CharField(max_length=80)
    created = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Event {self.pk}"
