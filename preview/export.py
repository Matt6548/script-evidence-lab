"""Build a portable, deterministic preview. Never walk a source or output tree."""

import argparse
import base64
import json
import os
import re
from hashlib import sha256
from html.parser import HTMLParser
from io import BytesIO
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from .assets import DESIGN, FONTS, KMNIST, STATIC, STELA
from .protocol import CASES, PIN, PLATE, ROOT, verified

# Explicit review inventory. New dynamic endpoints never become export pages by default.
CASES_V4 = ("km-r0-c11", "km-r0-c22", "km-r0-c29", "ISic000503", "ISic000545")
ROUTES = {
    f"/visit/{lang}/" + (part + "/" if part else ""): (
        "index"
        if lang == "en" and not part
        else lang + ("-" + part.replace("/", "-") if part else "")
    )
    + ".html"
    for lang in ("en", "ru", "uz")
    for part in (
        "",
        "museum",
        "methods",
        "academy",
        *CASES_V4,
        *(key + "/sources" for key in CASES_V4),
    )
}
POLICY = (
    "default-src 'none'; script-src 'self'; style-src 'self'; "
    "img-src 'self'; font-src data:; connect-src 'none'; base-uri 'none'; "
    "object-src 'none'; form-action 'none'"
)
CITATIONS = {"github.com", "doi.org", "creativecommons.org", "www.metmuseum.org"}


def data_uri(mime, data):
    return "data:" + mime + ";base64," + base64.b64encode(data).decode("ascii")


def assets(museum):
    output = {}
    for name in DESIGN:
        if name.endswith(".css"):
            css = (STATIC / name).read_text(encoding="utf8")
            for font in FONTS:
                url = "../" + font
                if css.count(url) != 1:
                    raise ValueError("unrecognized font source")
                css = css.replace(
                    url, data_uri("font/woff2", (STATIC / font).read_bytes())
                )
            if "@import" in css or re.search(r"url\((?!data:font/woff2;base64,)", css):
                raise ValueError("unexpected CSS asset")
            output[name] = css.encode()
        else:
            output[name] = (STATIC / name).read_bytes()
    for name, mime, digest in [
        (STELA, "image/webp", museum["sha256"]),
        (KMNIST, "image/png", PLATE),
    ]:
        uri = data_uri(mime, verified(STATIC / name, digest))
        output[name + ".js"] = f'const bundledPhoto = "{uri}";\n'.encode()
    for license in ("ibm-plex-sans.txt", "source-serif-4.txt"):
        output[license] = (ROOT / "docs/licenses" / license).read_bytes()
    output["notices.txt"] = (ROOT / "preview/notices.txt").read_bytes()
    return output


def portable(html):
    def relative(m):
        attr, path = m.groups()
        route, sep, fragment = path.partition("#")
        target = (
            route.removeprefix("/static/")
            if route.startswith("/static/")
            else ROUTES[route]
        )
        return f'{attr}="{target}{sep}{fragment}"'

    html = re.sub(r'(href|src)="(/[^"]*)"', relative, html)
    html = html.replace(
        '<meta charset="UTF-8">',
        f'<meta charset="UTF-8"><meta http-equiv="Content-Security-Policy" content="{POLICY}">',
    )
    image = (
        STELA
        if "data-image=" in html
        else KMNIST
        if ("data-glyph" in html or 'id="plate-source"' in html)
        else None
    )
    if image:
        start = '<script src="evidence/site.js"'
        html = html.replace(start, f'<script src="{image}.js" defer></script>' + start)
    return html.encode()


class Page(HTMLParser):
    def __init__(self, raw):
        super().__init__()
        self.links = []
        self.ids = set()
        self.feed(raw.decode())
        self.close()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if (
            tag
            in ("iframe", "embed", "object", "base", "form", "video", "audio", "style")
            or any(
                k.startswith("on") or k in ("style", "srcset", "ping", "action")
                for k in a
            )
            or (tag == "meta" and a.get("http-equiv", "").lower() == "refresh")
            or (tag == "script" and not a.get("src"))
        ):
            raise ValueError("unexpected active content")
        if "id" in a:
            if a["id"] in self.ids:
                raise ValueError("duplicate id")
            self.ids.add(a["id"])
        for attr in ("href", "src"):
            if attr in a:
                self.links.append((tag, a[attr]))


def verify_links(files):
    pages = {name: Page(files[name]) for name in ROUTES.values()}
    navigation = {key: set() for key in pages}
    external = set()
    used = set()
    for name, page in pages.items():
        if POLICY.encode() not in files[name]:
            raise ValueError("missing content policy")
        for tag, url in page.links:
            parts = urlsplit(url)
            if parts.scheme == "https" and parts.netloc in CITATIONS and tag == "a":
                external.add(url)
                continue
            target = parts.path or name
            if (
                parts.scheme
                or parts.netloc
                or parts.query
                or target not in files
                or (tag == "a" and target not in pages)
                or (
                    parts.fragment
                    and (target not in pages or parts.fragment not in pages[target].ids)
                )
            ):
                raise ValueError(f"unexpected or broken reference {name} {url}")
            if tag == "a":
                navigation[name].add(target)
            elif tag == "script":
                if target not in {
                    "evidence/site.js",
                    "evidence/museum.js",
                    STELA + ".js",
                    KMNIST + ".js",
                }:
                    raise ValueError("unapproved script")
            elif target not in {"evidence/site.css", "evidence/mark.svg"}:
                raise ValueError("unapproved asset")
            used.add(target)
    reachable = {"index.html"}
    pending = list(reachable)
    while pending:
        for target in navigation[pending.pop()] - reachable:
            pending.append(target)
            reachable.add(target)
    if reachable != pages.keys():
        raise ValueError("unreachable page")
    if set(files) - used != {"notices.txt", "ibm-plex-sans.txt", "source-serif-4.txt"}:
        raise ValueError("unexpected or unused file")
    return sorted(external)


def build():
    from django.conf import settings
    from django.test import Client

    if (
        settings.MODE != "visitor"
        or settings.ROOT_URLCONF != "preview.guest"
        or settings.DATABASES["default"]["ENGINE"] != "django.db.backends.dummy"
        or set(CASES_V4) != set(CASES)
    ):
        raise RuntimeError("visitor-only export")
    from .views import RECORD

    files = assets(RECORD["museum"])
    client = Client(HTTP_HOST="localhost")
    for route, name in ROUTES.items():
        r = client.get(route)
        if (
            r.status_code != 200
            or r.cookies
            or r.headers.get("Content-Language") != route.split("/")[2]
        ):
            raise ValueError(route)
        files[name] = portable(r.content.decode())
    manifest = {
        "format": "sel.static.v1",
        "review": "HOLD",
        "replay_revision": PIN,
        "comparison_revision": RECORD["pin"],
        "links": verify_links(files),
        "files": {
            name: {"bytes": len(data), "sha256": sha256(data).hexdigest()}
            for name, data in files.items()
        },
    }
    files["manifest.json"] = (
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    ).encode()
    result = BytesIO()
    with ZipFile(result, "w") as archive:
        for name in sorted(files):
            info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(
                info, files[name], compress_type=ZIP_DEFLATED, compresslevel=9
            )
    return result.getvalue()


if __name__ == "__main__":
    import django

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zip", type=Path, help="New .zip file, never overwritten")
    target = parser.parse_args().zip
    if target.suffix != ".zip":
        parser.error("expected .zip")
    os.environ["LAB_MODE"] = "visitor"
    os.environ["DJANGO_SETTINGS_MODULE"] = "platformlab.settings"
    django.setup()
    data = build()
    with target.open("xb") as archive:
        archive.write(data)
    print(
        f"{len(ROUTES)} pages · {len(data)} bytes · SHA-256 {sha256(data).hexdigest()}"
    )
