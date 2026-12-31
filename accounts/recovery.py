"""Account recovery uses Django's standard reset tokens and session checks."""
from django.conf import settings
from django.contrib.auth.forms import AuthenticationForm, PasswordResetForm
from django.contrib.auth.views import PasswordResetView
from django.core.cache import cache
from django.http import HttpResponseRedirect
from django.urls import reverse_lazy


from django import forms
from django.contrib.auth.views import LoginView
from django.db.models import Q

from .models import User


class SignInForm(AuthenticationForm):
    remember = forms.BooleanField(required=False, label="Keep me signed in for 30 days")
    error_messages = {
        **AuthenticationForm.error_messages,
        "invalid_login": (
            "Sign-in failed. Check your email or username and password. "
            "If you just registered, verify your email first."
        ),
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        identity = self.fields["username"]
        identity.label = "Email or username"
        identity.max_length = 254
        identity.widget.attrs.update(maxlength=254, autocapitalize="none", spellcheck="false")

    def clean_username(self):
        # Keep Django's own password validation, inactive-user checks and Axes.
        identity = self.cleaned_data["username"].strip()
        matches = list(User.objects.filter(
            Q(email__iexact=identity) | Q(username__iexact=identity)
        ).values_list("username", flat=True)[:2])
        # For ambiguous legacy identifiers only the exact username works.
        return matches[0] if len(matches) == 1 else identity


class SignInView(LoginView):
    authentication_form = SignInForm
    template_name = "account.html"
    extra_context = {"title": "Sign in", "signin": True}

    def form_valid(self, form):
        response = super().form_valid(form)
        user = form.get_user()
        persistent = form.cleaned_data["remember"] and not user.is_staff
        self.request.session.set_expiry(30 * 86400 if persistent else settings.SESSION_COOKIE_AGE)
        return response


class RecoveryForm(PasswordResetForm):
    def get_users(self, email):
        for user in super().get_users(email):
            if not user.pending and cache.add(f"recover-user:{user.pk}", 1, 300):
                yield user


class RecoveryView(PasswordResetView):
    form_class = RecoveryForm
    template_name = "account.html"
    email_template_name = "recovery_email.txt"
    subject_template_name = "recovery_subject.txt"
    success_url = reverse_lazy("password_reset_done")
    extra_context = {"title": "Recover your account", "recover": True}

    def form_valid(self, form):
        # Use a trusted origin for links, independent of the incoming Host header.
        self.extra_email_context = {"site_url": settings.SITE_URL.rstrip("/")}
        key = "recover-ip:" + self.request.META.get("REMOTE_ADDR", "local")
        cache.add(key, 0, 900)
        try:
            limited = cache.incr(key) > 10
        except ValueError:
            limited = True
        if limited:
            return HttpResponseRedirect(self.get_success_url())
        return super().form_valid(form)
