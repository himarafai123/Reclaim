from functools import wraps

from django.core.cache import cache
from django.http import HttpResponse


def post_limit(count, seconds):
    """Fixed-window write limit per authenticated account and view."""

    def decorate(view):
        @wraps(view)
        def limited(request, *args, **kwargs):
            if request.method == "POST":
                key = f"limit:{view.__module__}.{view.__name__}:{request.user.pk}"
                cache.add(key, 0, seconds)
                try:
                    hits = cache.incr(key)
                except ValueError:
                    cache.add(key, 1, seconds)
                    hits = 1
                if hits > count:
                    return HttpResponse(
                        "Please wait before trying again.",
                        status=429,
                        headers={"Retry-After": str(seconds)},
                    )
            return view(request, *args, **kwargs)

        return limited

    return decorate
