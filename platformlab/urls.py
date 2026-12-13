from django.conf import settings
from django.urls import path
from django.views.generic import TemplateView
from django.views.i18n import set_language

from preview.urls import urlpatterns as exhibit
from studio import views as v

urlpatterns = (
    [
        path("", v.home, name="home"),
        path("language/", set_language),
        path("library/<int:pk>/study/", v.study, name="study"),
        path("library/", v.library, name="library"),
        path("library/<int:pk>/", v.specimen, name="specimen"),
        path("studio/", v.compare, name="studio"),
        path("atlas/", v.atlas, name="atlas"),
        path(
            "academy/",
            TemplateView.as_view(template_name="academy.html"),
            name="academy",
        ),
        path("logout/", v.signout, name="logout"),
        path("workspace/", v.workspace, name="workspace"),
        path("upload/", v.upload, name="upload"),
        path("record/<uuid:pk>/", v.record, name="record"),
        path("record/<uuid:pk>/export/", v.export, name="export"),
    ]
    + [
        path(f"{mode}/", v.auth, {"mode": mode}, name=mode)
        for mode in ["register", "login", "account"]
    ]
    + [
        path(f"record/<uuid:pk>/{mode}/", v.asset, {"mode": mode}, name=mode)
        for mode in ["image", "original"]
    ]
)


urlpatterns += exhibit
if settings.MODE == "local":
    from preview.local import reproduce

    urlpatterns.append(path("reproduce/<slug:key>/", reproduce, name="reproduce"))
