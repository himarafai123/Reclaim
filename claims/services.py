from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404

from accounts.models import notify
from reports.models import Event, Report

from .models import Claim


def threads(user):
    return Claim.objects.filter(
        Q(applicant=user) | Q(report__owner=user),
        report__hidden=False,
        status__in=["approved", "returned"],
    ).select_related("report", "applicant", "report__owner")


def log(item, user, action, claim=None):
    Event.objects.create(
        actor=user, report=item, action=f"{action} {claim.pk}" if claim else action
    )


def decline_pending(item):
    for c in item.claims.filter(status="pending"):
        c.status = "declined"
        c.save(update_fields=["status"])
        notify(c.applicant, "A claim has been closed.", "mine")


@transaction.atomic
def apply(user, pk, answer):
    item = get_object_or_404(
        Report.objects.select_for_update(), pk=pk, state="open", hidden=False
    )
    if item.owner_id == user.pk or item.sample or not 5 <= len(answer) <= 500:
        raise PermissionDenied
    c, new = Claim.objects.get_or_create(
        report=item, applicant=user, defaults={"answer": answer}
    )
    if new:
        log(item, user, "submitted", c)
        notify(item.owner, "You received a new response.", "detail", pk)
    return c


@transaction.atomic
def transition(user, pk, action, claim_id=None):
    item = get_object_or_404(
        Report.objects.select_for_update(), pk=pk, owner=user, hidden=False
    )
    if action == "close" and item.state == "open":
        item.state = "closed"
        decline_pending(item)
        log(item, user, "closed")
    else:
        claim = get_object_or_404(item.claims, pk=claim_id)
        if (
            item.state == "open"
            and claim.status == "pending"
            and action in ("approve", "decline")
        ):
            claim.status = "approved" if action == "approve" else "declined"
            if action == "approve":
                item.state = "reserved"
        elif (
            item.state == "reserved"
            and claim.status == "approved"
            and action in ("return", "cancel")
        ):
            item.state = "returned" if action == "return" else "open"
            claim.status = "returned" if action == "return" else "withdrawn"
        else:
            raise PermissionDenied
        claim.save(update_fields=["status"])
        if action in ("approve", "return"):
            decline_pending(item)
        log(item, user, action, claim)
        notify(claim.applicant, f"Your claim is now {claim.status}.", "mine")
    item.save(update_fields=["state"])
