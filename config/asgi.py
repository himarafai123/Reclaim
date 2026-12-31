import os

from channels.auth import AuthMiddlewareStack
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.security.websocket import AllowedHostsOriginValidator
from django.core.asgi import get_asgi_application
from django.urls import path

if os.getenv("VERCEL_ENV") == "preview":
    os.environ["DJANGO_SETTINGS_MODULE"] = "config.preview"
else:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.production")
django_app = get_asgi_application()
from claims.consumer import Updates  # noqa: E402

application = ProtocolTypeRouter(
    {
        "http": django_app,
        "websocket": AllowedHostsOriginValidator(
            AuthMiddlewareStack(
                URLRouter([path("ws/claims/<uuid:pk>/", Updates.as_asgi())])
            )
        ),
    }
)
