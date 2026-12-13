from pathlib import Path

from django.conf import settings

MESSAGES = {}
for line in (
    Path(__file__).with_name("labels.txt").read_text(encoding="utf8").splitlines()
):
    key, en, ru, uz = line.split("|")
    MESSAGES[key] = {"en": en, "ru": ru, "uz": uz}


def words(request):
    return {key: row[request.LANGUAGE_CODE] for key, row in MESSAGES.items()}


def copy(request):
    return {
        "local": settings.MODE == "local",
        "t": words(request),
        "lang": request.LANGUAGE_CODE,
    }
