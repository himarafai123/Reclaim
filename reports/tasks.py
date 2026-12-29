import re
from datetime import timedelta

from celery import shared_task
from django.db import transaction

from accounts.models import notify

from .models import Match, Report


def score(a, b):
    """Rank compatible reports. Dates allow one day of uncertainty."""
    lost, found = (a, b) if a.kind == "Lost" else (b, a)
    days = (found.date - lost.date).days
    if days < -1 or days > 30 or a.kind == b.kind or a.category != b.category:
        return 0

    def words(text):
        return set(re.findall(r"\w{3,}", text.casefold())) - {
            "the",
            "and",
            "lost",
            "found",
            "with",
            "from",
            "has",
            "for",
            "was",
            "this",
            "that",
        }

    common = words(a.title + " " + a.description) & words(b.title + " " + b.description)
    return (
        (30 if a.town == b.town and a.town != "Other" else 0)
        + (25 if a.colour.casefold() == b.colour.casefold() else 0)
        + max(0, 20 - abs(days) * 2)
        + min(25, len(common) * 10)
    )


@shared_task
def match_report(pk):
    eligible = Report.objects.filter(state="open", hidden=False, sample="")
    item = eligible.filter(pk=pk).first()
    if not item:
        return
    nearby = (
        eligible.filter(
            category=item.category,
            date__range=(
                item.date - timedelta(days=30),
                item.date + timedelta(days=30),
            ),
        )
        .exclude(kind=item.kind)
        .exclude(owner=item.owner)
        .order_by("pk")
    )
    for candidate in nearby.iterator(chunk_size=200):
        points = score(item, candidate)
        if points < 60:
            continue
        with transaction.atomic():
            # Stable ordering prevents worker pairs locking in opposite order.
            for a, b in sorted(
                [(item, candidate), (candidate, item)], key=lambda pair: pair[0].pk
            ):
                _, new = Match.objects.get_or_create(
                    source=a, target=b, defaults={"score": points}
                )
                if new:
                    notify(
                        a.owner, "A possible match is ready for review.", "detail", a.pk
                    )
