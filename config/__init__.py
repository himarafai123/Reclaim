from celery import Celery

app = Celery("reclaim")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
