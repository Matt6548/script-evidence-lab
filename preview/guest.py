"""Loopback visitor server with no static-file discovery or media mount."""

from django.urls import path
from django.views.decorators.http import require_safe
from django.views.generic import RedirectView
from django.views.static import serve

from .assets import STATIC, VISITOR
from .urls import urlpatterns as exhibit

urlpatterns = [
    path("", require_safe(RedirectView.as_view(url="/visit/en/"))),
    *exhibit,
    *[
        path(
            "static/" + name,
            require_safe(serve),
            {"path": name, "document_root": STATIC},
        )
        for name in VISITOR
    ],
]
