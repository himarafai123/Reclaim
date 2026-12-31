from django.contrib.auth import views as auth
from django.urls import path

from accounts import views as accounts
from accounts.recovery import RecoveryView, SignInView
from claims import views as claims
from reports import api, views

urlpatterns = [
    path("", views.browse, name="home"),
    path("accounts/signup/", accounts.signup, name="signup"),
    path("accounts/confirm/<str:token>/", accounts.confirm, name="confirm"),
    path("accounts/resend/", accounts.resend, name="resend"),
    path(
        "accounts/login/",
        SignInView.as_view(),
        name="login",
    ),
    path("accounts/recover/", RecoveryView.as_view(), name="password_reset"),
    path("accounts/recover/sent/", auth.PasswordResetDoneView.as_view(
        template_name="message.html",
        extra_context={"title": "Check your inbox", "body": (
            "If a verified account uses that address, we’ll email its username "
            "and a password reset link. Check spam too. Allow five minutes before "
            "requesting another link."
        )},
    ), name="password_reset_done"),
    path("accounts/reset/<uidb64>/<token>/", auth.PasswordResetConfirmView.as_view(
        template_name="account.html",
        extra_context={"title": "Set a new password", "resetting": True},
    ), name="password_reset_confirm"),
    path("accounts/reset-complete/", auth.PasswordResetCompleteView.as_view(
        template_name="message.html",
        extra_context={"title": "Password updated", "body": "Sign in with your email and new password."},
    ), name="password_reset_complete"),
    path("accounts/logout/", auth.LogoutView.as_view(), name="logout"),
    path("inbox/", accounts.inbox, name="inbox"),
    path("inbox/read/", accounts.read, name="read"),
    path("reports/new/", views.create, name="create"),
    path("reports/mine/", views.mine, name="mine"),
    path("reports/<uuid:pk>/", views.detail, name="detail"),
    path("photos/<int:pk>/", views.photo, name="photo"),
    path("reports/<uuid:pk>/flag/", views.flag, name="flag"),
    path("reports/<uuid:pk>/claim/", claims.submit, name="submit"),
    path("reports/<uuid:pk>/close/", claims.decide, {"action": "close"}, name="close"),
    path(
        "reports/<uuid:pk>/claims/<uuid:claim_id>/<str:action>/",
        claims.decide,
        name="decide",
    ),
    path("messages/<uuid:pk>/", claims.thread, name="thread"),
    path("messages/<uuid:pk>/send/", claims.send, name="send"),
    path("staff/", views.moderation, name="moderation"),
    path("staff/<uuid:pk>/", views.review, name="review"),
    path("api/reports/", api.PublicFeed.as_view(), name="api"),
    path("api/reports/<uuid:pk>/", api.PublicDetail.as_view(), name="api-detail"),
]
