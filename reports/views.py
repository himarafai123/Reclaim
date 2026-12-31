import json
from django.conf import settings
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.http import FileResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from accounts.limits import post_limit
from accounts.models import notify
from claims.models import Claim

from .catalog import CATEGORIES, TOWNS
from .forms import ReportForm
from .models import Event, Flag, Photo, Report
from .selectors import filtered
from .tasks import match_report


def browse(request):
    results = filtered(request.GET)
    totals = dict(results.order_by().values("town").annotate(total=Count("pk")).values_list("town", "total"))
    page = Paginator(results, 12).get_page(request.GET.get("page"))
    query = request.GET.copy()
    query.pop("page", None)
    return render(
        request,
        "browse.html",
        {
            "page": page,
            "totals": totals,
            "geometry": json.loads((settings.BASE_DIR / "static/island.json").read_text()),
            "towns": TOWNS,
            "categories": CATEGORIES,
            "query": query.urlencode(),
        },
    )


def visible(user):
    condition = Q(hidden=False, state="open")
    if user.is_authenticated:
        condition |= Q(owner=user) | Q(
            hidden=False,
            claims__applicant=user,
            claims__status__in=["approved", "returned"],
        )
        if user.is_staff:
            return Report.objects.all()
    return Report.objects.filter(condition).distinct()


def photo(request, pk):
    obj = get_object_or_404(Photo, pk=pk, report__in=visible(request.user))
    return FileResponse(obj.image.open("rb"), content_type="image/jpeg")


def detail(request, pk):
    item = get_object_or_404(visible(request.user), pk=pk)
    context = {"item": item, "towns": TOWNS, "point": TOWNS.get(item.town)}
    if request.user == item.owner:
        context["matches"] = (
            item.suggestions.filter(target__hidden=False, target__state="open")
            .select_related("target")
            .order_by("-score")[:8]
        )
        context["applications"] = item.claims.select_related("applicant").order_by(
            "-created"
        )
    elif request.user.is_authenticated:
        context["claim"] = item.claims.filter(applicant=request.user).first()
    return render(request, "detail.html", context)


@login_required
@require_http_methods(["GET", "POST"])
@post_limit(10, 3600)
def create(request):
    form = (
        ReportForm(request.POST, request.FILES)
        if request.method == "POST"
        else ReportForm(initial={"kind": request.GET.get("kind", "Lost")})
    )
    if form.is_valid():
        with transaction.atomic():
            item = form.save(commit=False)
            item.owner = request.user
            item.save()
            for file in form.photos:
                Photo.objects.create(report=item, image=file)
            Event.objects.create(report=item, actor=request.user, action="published")
            transaction.on_commit(lambda: match_report.delay(str(item.pk)), robust=True)
        messages.success(
            request, "Report published. Check My reports for suggested matches."
        )
        return redirect("detail", item.pk)
    return render(
        request, "form.html", {"form": form, "title": "Report an item", "upload": True}
    )


@login_required
def mine(request):
    reports = (
        request.user.reports.prefetch_related("photos")
        .annotate(total=Count("claims", filter=Q(claims__status="pending")))
        .order_by("-created")
    )
    return render(
        request,
        "mine.html",
        {
            "items": Paginator(reports, 12).get_page(request.GET.get("page")),
            "claims": request.user.claims.select_related("report").order_by("-created"),
        },
    )


@login_required
@require_POST
@post_limit(12, 3600)
def flag(request, pk):
    item = get_object_or_404(visible(request.user), pk=pk)
    reason = request.POST.get("reason", "").strip()
    if not 5 <= len(reason) <= 400:
        return HttpResponseBadRequest("Give a reason in 5 to 400 characters.")
    Flag.objects.get_or_create(
        author=request.user, report=item, defaults={"reason": reason}
    )
    messages.success(request, "Thank you. This report has been flagged for review.")
    return redirect("home")


@staff_member_required(login_url="login")
def moderation(request):
    return render(
        request,
        "moderation.html",
        {
            "stats": Report.objects.filter(sample="")
            .order_by()
            .values("state")
            .annotate(total=Count("pk")),
            "flags": Flag.objects.filter(reviewed=False).select_related(
                "report", "author"
            ),
            "hidden": Report.objects.filter(hidden=True),
            "claim_count": Claim.objects.count(),
            "events": Paginator(
                Event.objects.select_related("actor", "report").order_by(
                    "-created", "-pk"
                ),
                50,
            ).get_page(request.GET.get("page")),
        },
    )


@staff_member_required(login_url="login")
@require_POST
@transaction.atomic
def review(request, pk):
    item = get_object_or_404(Report.objects.select_for_update(), pk=pk)
    action = request.POST.get("action")
    if action not in ("hide", "restore", "dismiss"):
        return HttpResponseBadRequest()
    if action != "dismiss":
        item.hidden = action == "hide"
        item.save(update_fields=["hidden"])
        notify(item.owner, "A moderator changed your listing visibility.", "mine")
    item.flag_set.update(reviewed=True)
    Event.objects.create(actor=request.user, report=item, action=action)
    return redirect("moderation")
