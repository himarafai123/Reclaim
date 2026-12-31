from celery import shared_task
from django.conf import settings
from django.core import signing
from django.core.mail import send_mail
from django.urls import reverse

from .models import Notice, User


@shared_task
def mail(pk):
    n = Notice.objects.select_related("user").get(pk=pk)
    if n.user.is_active:
        send_mail(
            "Reclaim activity",
            f"{n.text}\n{settings.SITE_URL}{n.link}",
            settings.DEFAULT_FROM_EMAIL,
            [n.user.email],
        )


@shared_task
def verification(pk):
    user = User.objects.get(pk=pk)
    token = signing.dumps([pk, user.email], salt="confirm-account")
    link = settings.SITE_URL + reverse("confirm", args=[token])
    send_mail(
        "Verify your Reclaim account",
        f"Welcome to Reclaim. Open the link below within 24 hours and select Verify email. You only need to do this once. Then sign in with your email and password. If you did not register, ignore this message.\n{link}",
        settings.DEFAULT_FROM_EMAIL,
        [user.email],
    )
