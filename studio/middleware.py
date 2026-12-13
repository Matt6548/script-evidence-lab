import logging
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
    elif request.path == "/upload/" or request.path.startswith("/reproduce/"):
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


def audit(request, response):
    # Only URL names and server-defined events. Never log form data, URLs or headers.
    match = request.resolver_match
    if not match or match.url_name not in {
        "register",
        "login",
        "account",
        "logout",
        "study",
        "upload",
        "reproduce",
        "record",
        "image",
        "original",
        "export",
        "workspace",
    }:
        return

    def token(namespace, value):
        if value is None:
            return "-"
        return salted_hmac(namespace, str(value), algorithm="sha256").hexdigest()[:24]

    logging.getLogger("studio.audit").info(
        "time=%d route=%s event=%s status=%d actor=%s object=%s",
        time.time(),
        match.url_name,
        getattr(request, "evidence_event", "request"),
        response.status_code,
        token("actor", getattr(request.user, "pk", None)),
        token("object", match.kwargs.get("pk")),
    )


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
        audit(request, response)
        response["Cache-Control"] = "private, no-store"
        response.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'",
        )
        response["Cross-Origin-Resource-Policy"] = "same-origin"
        return response
