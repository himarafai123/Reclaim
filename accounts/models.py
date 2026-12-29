from django.contrib.auth.models import AbstractUser
from django.db import models
from django.urls import reverse


class User(AbstractUser):
    email = models.EmailField(unique=True)
    pending = models.BooleanField(default=False)


class Notice(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="alerts")
    text = models.CharField(max_length=220)
    link = models.CharField(max_length=160, default="/")
    created = models.DateTimeField(auto_now_add=True)
    read = models.BooleanField(default=False)

    def __str__(self):
        return self.text


def notify(user, text, route, *args):
    from django.db import transaction

    from .tasks import mail

    notice = Notice.objects.create(user=user, text=text, link=reverse(route, args=args))
    transaction.on_commit(lambda: mail.delay(notice.pk), robust=True)
