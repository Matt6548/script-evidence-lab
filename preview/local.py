"""Authenticated reproduction exists only in the local developer route table."""

from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import Http404, HttpResponse
from django.shortcuts import redirect
from django.views.decorators.http import require_POST

from studio.language import words
from studio.models import Entry, Record

from .protocol import CASES
from .worker import Unavailable, execute


@login_required
@require_POST
def reproduce(request, key):
    if (
        key not in CASES
        or request.GET
        or request.FILES
        or request.content_type != "application/x-www-form-urlencoded"
        or set(request.POST) - {"csrfmiddlewaretoken"}
        or len(request.POST.getlist("csrfmiddlewaretoken")) > 1
    ):
        raise Http404
    user = request.user
    if user.records.count() >= 25:
        return HttpResponse(words(request)["quota"], status=413)
    try:
        original, run = execute(key)
    except Unavailable:
        return HttpResponse(words(request)["offline"], status=503)
    row = CASES[key]
    image = row["request"]["task"] == "shape"
    with transaction.atomic():
        if user.records.count() >= 25:
            return HttpResponse(words(request)["quota"], status=413)
        record = Record.objects.create(
            owner=user,
            title=f"VERITAS · {key}",
            source=row["source"],
            rights=row["license"] + " · " + run["evidence"][1],
            original=original,
            preview=None,
            extension="png" if image else "txt",
            digest=run["input_sha256"],
        )
        Entry.objects.create(record=record, author=user, kind="run", data=run)
    return redirect("record", pk=record.pk)
