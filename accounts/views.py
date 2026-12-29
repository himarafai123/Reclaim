import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.core import signing
from django.core.cache import cache
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from .models import User
from .tasks import verification


logger = logging.getLogger(__name__)


def send_verification(pk):
    """Deliver during the request, even when no Celery worker is running."""
    try:
        verification(pk)
    except OSError as exc:
        # SMTP exceptions can contain addresses or provider response text.
        logger.error(
            "Verification email failed (%s, SMTP code %s)",
            type(exc).__name__,
            getattr(exc, "smtp_code", "unknown"),
        )
        return False
    return True


class Signup(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")

    def clean_email(self):
        return self.cleaned_data["email"].lower()


@require_http_methods(["GET", "POST"])
def signup(request):
    form = Signup(request.POST if request.method == "POST" else None)
    if request.method == "POST":
        key = "register:" + request.META.get("REMOTE_ADDR", "local")
        cache.add(key, 0, 900)
        if cache.incr(key) > 10:
            return HttpResponse("Try again in 15 minutes.", status=429)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_active = False
            user.pending = True
            user.save()
            if not send_verification(user.pk):
                return render(
                    request,
                    "message.html",
                    {
                        "title": "Account created",
                        "body": "We couldn't send your verification email. "
                        "Use Resend verification email on the sign-in page later.",
                    },
                    status=503,
                )
            return render(
                request,
                "message.html",
                {
                    "title": "Check your email",
                    "body": "Open the verification link within 24 hours to activate your account.",
                },
            )
    return render(
        request, "form.html", {"form": form, "title": "Create account", "signup": True}
    )


@require_http_methods(["GET", "POST"])
def confirm(request, token):
    try:
        pk, email = signing.loads(token, salt="confirm-account", max_age=86400)
        user = User.objects.get(pk=pk, email=email, is_active=False, pending=True)
    except (signing.BadSignature, User.DoesNotExist):
        return render(
            request,
            "message.html",
            {
                "title": "Invalid or expired link",
                "body": "Request a new link on the sign-in page.",
            },
            status=400,
        )
    if request.method == "POST":
        user.is_active = True
        user.pending = False
        user.save(update_fields=["is_active", "pending"])
        messages.success(request, "Email verified. You can now sign in.")
        return redirect("login")
    return render(request, "form.html", {"title": "Verify email"})


@require_POST
def resend(request):
    user = User.objects.filter(
        email=request.POST.get("email", "").strip().lower(),
        is_active=False,
        pending=True,
    ).first()
    if user and not user.is_staff and cache.add(f"resend:{user.pk}", True, 300):
        send_verification(user.pk)
    messages.info(request, "If verification is pending, check your email.")
    return redirect("login")


@login_required
def inbox(request):
    return render(
        request,
        "inbox.html",
        {"alerts": request.user.alerts.order_by("-created")[:100]},
    )


@login_required
@require_POST
def read(request):
    request.user.alerts.update(read=True)
    return redirect("inbox")
