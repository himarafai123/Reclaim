"""Explicit GET-only routes for displaying the real templates with fictional data."""
import json
from collections import Counter
from datetime import timedelta
from uuid import UUID

from django.conf import settings
from django.core.paginator import Paginator
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import path
from django.utils.timezone import localdate
from django.views.decorators.http import require_safe

from accounts.recovery import RecoveryForm, SignInForm
from accounts.views import Signup
from reports.catalog import CATEGORIES, TOWNS
from reports.management.commands.seed_demo import EXAMPLES

SAMPLES = [
    dict(pk=UUID(int=index+1), sample=key, kind=kind, title=title,
         category=category, colour=colour, town=town, description=description,
         date=localdate()-timedelta(days=index//2))
    for index, (key,kind,title,category,colour,town,description) in enumerate(EXAMPLES)
]


@require_safe
def browse(request):
    params = request.GET
    q = params.get("q", "").strip().casefold()
    rows = [
        row for row in SAMPLES
        if all(not params.get(k) or row[k] == params[k] for k in ("town","category","kind"))
        and any(q in row[k].casefold() for k in ("title","description","colour","category","town"))
    ]
    if params.get("sort") == "oldest":
        rows.reverse()
    return render(request, "browse.html", {
        "preview": True, "page": Paginator(rows, 12).get_page(1),
        "towns": TOWNS, "categories": CATEGORIES,
        "totals": dict(Counter(r["town"] for r in rows)),
        "geometry": json.loads((settings.BASE_DIR / "static/island.json").read_text()),
    })


@require_safe
def detail(request, pk):
    item = next((r for r in SAMPLES if r["pk"] == pk), None)
    if item is None:
        raise Http404
    return render(request, "detail.html", {
        "preview": True, "item": item, "towns": TOWNS, "point": TOWNS[item["town"]],
    })


@require_safe
def account(request, view):
    form, title = {
        "signin": (SignInForm, "Sign in"),
        "signup": (Signup, "Create account"),
        "recover": (RecoveryForm, "Recover your account"),
    }[view]
    return render(request, "account.html", {
        "preview": True, "title": title, "form": form(), view: True,
    })


@require_safe
def login_required(request):
    return redirect("login")


urlpatterns = [
    path("", browse, name="home"),
    path("reports/<uuid:pk>/", detail, name="detail"),
    path("reports/new/", login_required, name="create"),
    path("accounts/login/", account, {"view":"signin"}, name="login"),
    path("accounts/signup/", account, {"view":"signup"}, name="signup"),
    path("accounts/recover/", account, {"view":"recover"}, name="password_reset"),
    path("accounts/resend/", login_required, name="resend"),
]
