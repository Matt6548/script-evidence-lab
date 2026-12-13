from pathlib import Path

from django.http import Http404
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from .protocol import CASES, PIN, PLATE, evidence

LANGS = ("en", "ru", "uz")
MESSAGES = {}
for line in (
    Path(__file__).with_name("copy.txt").read_text(encoding="utf8").splitlines()
):
    key, *texts = line.split("|")
    MESSAGES[key] = dict(zip(LANGS, texts, strict=True))


@require_safe
@never_cache
def page(request, lang, key="", sources=False):
    if lang not in LANGS or key not in ("", "academy") and key not in CASES:
        raise Http404
    ctx = {
        "language": lang,
        "x": {k: v[lang] for k, v in MESSAGES.items()},
        "slug": key,
        "base": f"/visit/{lang}/",
        "suffix": request.path[len("/visit/en/") :],
        "languages": LANGS,
        "pin": PIN,
        "plate": PLATE,
        "crops": sorted(k for k in CASES if k.startswith("km-")),
    }
    template = "academy" if key == "academy" else "landing"
    if key in CASES:
        row = CASES[key]
        run = evidence(key, row["result"])
        shape = row["request"]["task"] == "shape"
        ranks = []
        for item in row["result"]["hypotheses"]:
            label = item.get("reference_id") if shape else item["proposed_span"]
            ranks.append(
                {
                    "label": label,
                    "score": format(item["score"], ".6f"),
                    "row": label[4] if shape else "",
                }
            )
        ctx.update(row=row, run=run, shape=shape, ranks=ranks)
        if not shape:
            left, right = row["request"]["text"].split(
                "?" * len(row["editorial_proposal"])
            )
            ctx.update(left=left, right=right, gap="?" * len(row["editorial_proposal"]))
        template = "sources" if sources else "case"
    response = render(request, "exhibit/" + template + ".html", ctx)
    response["Content-Language"] = lang
    response["Content-Security-Policy"] = (
        "default-src 'self'; frame-ancestors 'none'; form-action 'none'; object-src 'none'; base-uri 'none'"
    )
    response["X-Robots-Tag"] = "noindex, nofollow"
    return response
