import hashlib
import json
from pathlib import Path

from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import (
    AuthenticationForm,
    PasswordChangeForm,
    UserCreationForm,
)
from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.db.models import Case, Q, Value, When
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from preview.protocol import CASES

from . import forms
from .language import words
from .models import Entry, Record

CATALOG = json.loads(
    Path(__file__).with_name("catalog.json").read_text(encoding="utf8")
)


def collection(request):
    lang = ["en", "ru", "uz"].index(request.LANGUAGE_CODE)
    t = words(request)
    return [
        dict(
            row,
            id=str(row["objectID"]),
            name=row["labels"][lang],
            category=t[row["group"]],
            image=f"/static/collection/{row['objectID']}.webp",
        )
        for row in CATALOG
    ]


def objects_for(user):
    return (
        Record.objects.filter(Q(owner=user) | Q(reviewers=user))
        .distinct()
        .defer("original", "preview")
        .annotate(
            preview_available=Case(
                When(preview__isnull=True, then=Value(False)), default=Value(True)
            )
        )
        .select_related("owner")
        .order_by("-created")
    )


def home(request):
    items = collection(request)
    return render(request, "home.html", {"items": items[:4], "hero": items[4]})


def library(request):
    q = request.GET.get("q", "").strip()[:90]
    group = request.GET.get("group", "")
    items = [
        a
        for a in collection(request)
        if (not group or a["group"] == group)
        and q.casefold()
        in " ".join(
            [
                a["title"],
                *a["labels"],
                a["id"],
                a["accessionNumber"],
                a["category"],
                a["medium"],
                a["objectDate"],
            ]
        ).casefold()
    ]
    return render(request, "library.html", {"items": items, "q": q, "group": group})


def specimen(request, pk):
    for item in collection(request):
        if item["objectID"] == pk:
            return render(request, "specimen.html", {"a": item})
    raise Http404


@login_required
@require_POST
@transaction.atomic
def study(request, pk):
    """Bind the private record to a specific version of the local museum image."""
    item = next((a for a in collection(request) if a["objectID"] == pk), None)
    if not item:
        raise Http404
    existing = request.user.records.filter(
        source=item["objectURL"], digest=item["sha256"], extension="webp"
    ).first()
    if existing:
        return redirect("record", pk=existing.pk)
    if request.user.records.count() >= 25:
        return HttpResponse(words(request)["quota"], status=413)
    data = (Path(__file__).parent / "static" / "collection" / f"{pk}.webp").read_bytes()
    if hashlib.sha256(data).hexdigest() != item["sha256"]:
        return HttpResponse(status=503)
    r = request.user.records.create(
        title=item["name"],
        original=data,
        preview=data,
        extension="webp",
        digest=item["sha256"],
        source=item["objectURL"],
        rights=item["rights"]
        + " · "
        + item["accessionNumber"]
        + " · "
        + item["retrieved"],
    )
    return redirect("record", pk=r.pk)


def atlas(request):
    items = sorted(collection(request), key=lambda x: x["objectBeginDate"])
    return render(request, "atlas.html", {"items": items})


def compare(request):
    items = collection(request)
    if request.user.is_authenticated:
        for r in objects_for(request.user).filter(preview__isnull=False):
            items.append(
                {
                    "id": str(r.id),
                    "name": r.title,
                    "image": f"/record/{r.id}/image/",
                    "category": words(request)["private"],
                }
            )
    ids = {x["id"] for x in items}
    a = request.GET.get("a", "327384")
    b = request.GET.get("b", "327385")
    if a not in ids or b not in ids:
        raise Http404
    return render(request, "compare.html", {"items": items, "a": a, "b": b})


@require_http_methods(["POST", "GET"])
def auth(request, mode):
    if mode == "account" and not request.user.is_authenticated:
        return redirect("login")
    if mode != "account" and request.user.is_authenticated:
        return redirect("workspace")
    data = request.POST if request.method == "POST" else None
    if mode == "account":
        form = PasswordChangeForm(request.user, data)
    elif mode == "login":
        form = AuthenticationForm(request, data)
    else:
        form = UserCreationForm(data)
    if form.is_valid():
        if mode == "account":
            update_session_auth_hash(request, form.save())
            messages.success(request, words(request)["saved"])
            return redirect("account")
        try:
            user = form.get_user() if mode == "login" else form.save()
        except IntegrityError:
            return HttpResponse(status=409)
        login(request, user)
        return redirect("workspace")
    return render(request, "auth.html", {"form": form, "mode": mode})


@require_POST
def signout(request):
    logout(request)
    return redirect("home")


@login_required
def workspace(request):
    return render(
        request,
        "workspace.html",
        {"records": objects_for(request.user), "presets": list(CASES)},
    )


@login_required
@require_http_methods(["GET", "POST"])
def upload(request):
    form = (
        forms.Upload(request.POST, request.FILES)
        if request.method == "POST"
        else forms.Upload()
    )
    if form.is_valid():
        obj = form.save(commit=False)
        obj.owner = request.user
        obj.original, obj.extension, obj.preview = form.cleaned_data["asset"]
        obj.digest = hashlib.sha256(obj.original).hexdigest()
        with transaction.atomic():
            if request.user.records.count() >= 25:
                return HttpResponse(words(request)["quota"], status=413)
            obj.save()
        return redirect("record", pk=obj.pk)
    return render(request, "upload.html", {"form": form})


@login_required
def asset(request, pk, mode):
    r = get_object_or_404(objects_for(request.user), pk=pk)
    if mode == "image":
        if not r.preview:
            raise Http404
        return HttpResponse(
            r.preview,
            content_type="image/webp" if r.extension == "webp" else "image/jpeg",
        )
    if r.owner_id != request.user.id:
        raise Http404
    return HttpResponse(
        r.original,
        content_type="application/octet-stream",
        headers={
            "Content-Disposition": f'attachment; filename="{pk}.{r.extension}"',
            "Content-Security-Policy": "sandbox; default-src 'none'",
        },
    )


@login_required
def export(request, pk):
    r = get_object_or_404(request.user.records, pk=pk)
    entries = list(
        r.entries.values("id", "kind", "data", "created", "author__username")
    )
    return JsonResponse(
        {
            "schema": "sel.record.v1",
            "id": pk,
            "created": r.created,
            "title": r.title,
            "sha256": r.digest,
            "extension": r.extension,
            "source": r.source,
            "rights": r.rights,
            "synthetic": r.synthetic,
            "public_consent": r.public_consent,
            "training_consent": r.training_consent,
            "entries": entries,
        },
        headers={"Content-Disposition": f'attachment; filename="{pk}.json"'},
    )


@login_required
@require_http_methods(["GET", "POST"])
def record(request, pk):
    r = get_object_or_404(objects_for(request.user), pk=pk)
    owner = r.owner_id == request.user.pk
    options = (
        {
            "note": forms.Note,
            "permissions": forms.Permissions,
            "invite": forms.Invite,
            "run": forms.Run,
        }
        if owner
        else {"review": forms.Review}
    )
    panels = {name: cls() for name, cls in options.items()}
    if owner:
        panels["permissions"] = forms.Permissions(
            initial={
                "public_consent": r.public_consent,
                "training_consent": r.training_consent,
            }
        )
    error = None
    if request.method == "POST":
        action = request.POST.get("action")
        with transaction.atomic():
            r = get_object_or_404(objects_for(request.user), pk=pk)
            if (
                owner
                and action == "delete"
                and request.user.check_password(request.POST.get("password", ""))
            ):
                request.evidence_event = "delete"
                r.delete()
                return redirect("workspace")
            if owner and action == "revoke":
                request.evidence_event = "revoke"
                r.reviewers.remove(
                    *r.reviewers.filter(username=request.POST.get("username"))
                )
                return redirect("record", pk=pk)
            if action not in options:
                if owner and action == "delete":
                    return HttpResponse(status=403)
                raise Http404
            form = panels[action] = options[action](request.POST)
            if form.is_valid():
                d = form.cleaned_data
                if action == "invite":
                    target = (
                        User.objects.filter(username=d["username"], is_active=True)
                        .exclude(pk=request.user.id)
                        .first()
                    )
                    if target:
                        r.reviewers.add(target)
                    else:
                        error = "missing"
                elif action == "permissions":
                    if any(d.values()) and (
                        not r.source
                        or not r.rights
                        or r.rights.casefold()
                        in {"unknown", "неизвестно", "noma’lum", "?"}
                    ):
                        error = "rights_needed"
                    else:
                        r.public_consent = d["public_consent"]
                        r.training_consent = d["training_consent"]
                        r.save(update_fields=["public_consent", "training_consent"])
                elif action == "run":
                    d = d["payload"]
                    if d["input_sha256"] != r.digest:
                        error = "wrong_hash"
                if not error:
                    request.evidence_event = action
                    if action != "invite":
                        Entry.objects.create(
                            record=r, kind=action, author=request.user, data=d
                        )
                    return redirect("record", pk=pk)
            else:
                error = "invalid"
    entries = r.entries.select_related("author")
    if not owner:
        entries = entries.exclude(kind="permissions")
    return render(
        request,
        "record.html",
        {"r": r, "owner": owner, "entries": entries, "panels": panels, "error": error},
    )
