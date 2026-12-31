"""Read-only Vercel design previews. No live services or account data."""
import os

from django.core.exceptions import ImproperlyConfigured
from django.core.management.utils import get_random_secret_key

from .settings import *  # noqa: F403

if os.getenv("VERCEL_ENV") != "preview":
    raise ImproperlyConfigured("Only Vercel previews may use the sample site.")

SECRET_KEY = get_random_secret_key()
ALLOWED_HOSTS = [
    os.environ[k] for k in ("VERCEL_URL", "VERCEL_BRANCH_URL")
    if os.environ.get(k) and os.environ[k].endswith(".vercel.app")
    and "*" not in os.environ[k] and not os.environ[k].startswith(".")
]
ROOT_URLCONF = "config.preview_urls"
DATABASES = {"default": {"ENGINE": "django.db.backends.dummy"}}
EMAIL_BACKEND = "django.core.mail.backends.dummy.EmailBackend"
SESSION_ENGINE = "django.contrib.sessions.backends.signed_cookies"
SESSION_COOKIE_NAME = "reclaim_preview"
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = True
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
WHITENOISE_USE_FINDERS = True
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "config.middleware.headers",
    "django.middleware.common.CommonMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
