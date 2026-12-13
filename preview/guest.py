from django.urls import path
from django.views.generic import RedirectView

from .urls import urlpatterns as exhibit

urlpatterns = [path("", RedirectView.as_view(url="/visit/en/")), *exhibit]
