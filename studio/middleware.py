import time

from django.conf import settings
from django.db import transaction
from django.http import HttpResponse
from django.utils.crypto import salted_hmac

from .models import Bucket


def throttled(request):
    ip = request.META.get("REMOTE_ADDR", "unknown")
    if request.path in ("/login/", "/register/", "/account/"):
        group, limit = "auth", 12
    elif request.path == "/upload/":
        group, limit = "upload", 15
    else:
        group, limit = "write", 90
    window = int(time.time() // 300)
    key = salted_hmac(
        "lab.rate", f"{ip}|{group}|{window}", algorithm="sha256"
    ).hexdigest()
    with transaction.atomic():
        bucket, _ = Bucket.objects.select_for_update().get_or_create(
            key=key, defaults={"window": window}
        )
        if bucket.hits >= limit:
            return True
        bucket.hits += 1
        bucket.save(update_fields=["hits"])
        Bucket.objects.filter(window__lt=window - 1).delete()
    return False


class Guard:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.get_host()
        if request.method not in ("HEAD", "GET"):
            try:
                size = int(request.META.get("CONTENT_LENGTH") or 0)
            except ValueError:
                return HttpResponse(status=400)
            if size > settings.MAX_ASSET + 262144 or size < 0:
                return HttpResponse(status=413)
            if throttled(request):
                return HttpResponse(
                    "Too many requests", status=429, headers={"Retry-After": "300"}
                )
        response = self.get_response(request)
        response["Cache-Control"] = "private, no-store"
        response["Content-Security-Policy"] = (
            "default-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
        )
        response["Cross-Origin-Resource-Policy"] = "same-origin"
        return response
