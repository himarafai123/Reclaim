import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q


class Claim(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    report = models.ForeignKey(
        "reports.Report", on_delete=models.CASCADE, related_name="claims"
    )
    applicant = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="claims"
    )
    answer = models.CharField(max_length=500)
    status = models.CharField(
        max_length=12,
        default="pending",
        choices=[
            (x, x) for x in ("pending", "approved", "declined", "returned", "withdrawn")
        ],
    )
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["report", "applicant"], name="one_claim"),
            models.UniqueConstraint(
                fields=["report"],
                condition=Q(status__in=["approved", "returned"]),
                name="single_winner",
            ),
        ]

    def __str__(self):
        return f"Claim {self.pk}"


class Message(models.Model):
    claim = models.ForeignKey(Claim, on_delete=models.CASCADE, related_name="chat")
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    body = models.CharField(max_length=800)
    created = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Message {self.pk}"
