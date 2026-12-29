from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.limits import post_limit
from accounts.models import notify
from reports.models import Report

from .services import apply, threads, transition


@login_required
@require_POST
@post_limit(15, 3600)
def submit(request, pk):
    apply(request.user, pk, request.POST.get("answer", "").strip())
    messages.success(request, "Your response is in My reports.")
    return redirect("mine")


@login_required
@require_POST
def decide(request, pk, action, claim_id=None):
    transition(request.user, pk, action, claim_id)
    return redirect("detail", pk)


@login_required
def thread(request, pk):
    claim = get_object_or_404(threads(request.user), pk=pk)
    chat = claim.chat.select_related("sender").order_by("-pk")[:100]
    template = "messages.html" if request.GET.get("fragment") else "thread.html"
    return render(request, template, {"claim": claim, "chat": reversed(list(chat))})


@login_required
@require_POST
@transaction.atomic
@post_limit(25, 60)
def send(request, pk):
    body = request.POST.get("body", "").strip()
    if not 1 <= len(body) <= 800:
        return HttpResponseBadRequest()
    claim = get_object_or_404(threads(request.user), pk=pk, status="approved")
    get_object_or_404(
        Report.objects.select_for_update(),
        pk=claim.report_id,
        hidden=False,
        state="reserved",
    )
    claim = get_object_or_404(threads(request.user), pk=pk, status="approved")
    claim.chat.create(sender=request.user, body=body)
    other = (
        claim.applicant if request.user == claim.report.owner else claim.report.owner
    )
    notify(other, "You have a new handover message.", "thread", pk)
    transaction.on_commit(
        lambda: async_to_sync(get_channel_layer().group_send)(
            f"chat.{pk}", {"type": "changed"}
        ),
        robust=True,
    )
    return redirect("thread", pk)
