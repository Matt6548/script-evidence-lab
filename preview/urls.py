from django.urls import path

from . import views

urlpatterns = [
    path("visit/<slug:lang>/", views.page),
    path("visit/<slug:lang>/academy/", views.page, {"key": "academy"}),
    path("visit/<slug:lang>/<slug:key>/", views.page),
    path("visit/<slug:lang>/<slug:key>/sources/", views.page, {"sources": True}),
]
