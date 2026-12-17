"""Static ZIP checks plus optional local Pages and browser rehearsal."""

import argparse
import json
import os
from html.parser import HTMLParser
from http.client import HTTPConnection
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from zipfile import ZipFile

from checks.v5.https import CSP, HEADERS, MIME
from checks.v5.package import verified_files

from .pages import KM, MET, OLD_KM, OLD_MET, canonical, check, record

BASE = "http://127.0.0.1:8788"
MISSING = [
    "/not-a-page",
    "/private/data",
    "/login/",
    "/admin/",
    "/register/",
    "/account/",
    "/workspace/",
    "/upload/",
    "/reproduce/km-r0-c11/",
    "/visit/en/",
    "/collection/",
    "/evidence/",
    "/missing.js",
    "/review.json",
    "/_worker.js",
    "/_redirects",
]


def path(name):
    return "/" + canonical(name).lstrip("/")


class Document(HTMLParser):
    def __init__(self, data):
        super().__init__()
        self.ids = set()
        self.links = []
        self.feed(data.decode())
        self.close()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        assert tag not in {"base", "form", "iframe", "object", "embed"}
        assert not any(k.startswith("on") or k == "style" for k in a)
        if tag == "script":
            assert a.get("src")
        if "id" in a:
            assert a["id"] not in self.ids
            self.ids.add(a["id"])
        for k in ["href", "src"]:
            if k in a:
                self.links.append(a[k])


def inventory(source, target):
    review = json.loads(check(source, target))
    with ZipFile(target) as z:
        assert sorted(z.namelist()) == sorted([*review["public"], "_headers"])
        assert all(f.external_attr >> 16 == 0o100644 for f in z.infolist())
        assert z.testzip() is None
        files = {n: z.read(n) for n in z.namelist()}
    assert {"_headers": record(files.pop("_headers"))} == review["provider_only"]
    original = verified_files(source)
    assert set(files) == set(original) | {"404.html"}
    assert {n: record(d) for n, d in files.items()} == review["public"]
    manifest = json.loads(files["manifest.json"])
    assert manifest["review"] == "HOLD"
    assert manifest["files"] == {
        n: record(d) for n, d in files.items() if n != "manifest.json"
    }
    assert all(
        files[n] == original[n]
        for n in original
        if n.endswith((".js", ".css", ".svg"))
        or n.endswith("-4.txt")
        or n == "ibm-plex-sans.txt"
    )
    docs = {path(n): Document(d) for n, d in files.items() if n.endswith(".html")}
    assert len(docs) == 43
    routes = {path(n) for n in files}
    citations = set()
    links = fragments = 0
    for route, doc in docs.items():
        for ref in doc.links:
            target_url = urlsplit(urljoin(BASE + route, ref))
            if target_url.netloc != "127.0.0.1:8788":
                assert ref.startswith("https://")
                citations.add(ref)
                continue
            assert target_url.path in routes, (route, ref)
            links += 1
            if target_url.fragment:
                assert target_url.fragment in docs[target_url.path].ids, (route, ref)
                fragments += 1
    assert sorted(citations) == manifest["links"] and KM in citations
    assert sum(link.startswith(MET) for link in citations) == 6
    assert all(
        OLD_KM.encode() not in d and OLD_MET.encode() not in d for d in files.values()
    )
    print(
        "ZIP and manifests verified",
        len(files),
        "public + 1 control",
        links,
        "local links,",
        fragments,
        "fragments,",
        len(citations),
        "citations",
        flush=True,
    )
    return files


def policy(response):
    for name, value in HEADERS.items():
        if name != "strict-transport-security":
            assert response.getheader(name) == value, (name, response.getheader(name))
    assert {
        s.strip() for s in response.getheader("Content-Security-Policy", "").split(";")
    } == CSP
    for name in ["Set-Cookie", "Access-Control-Allow-Origin", "Report-To", "NEL"]:
        assert response.getheader(name) is None, name


def transport(files, redirect):
    c = HTTPConnection("127.0.0.1", 8788, timeout=10)

    def request(url, method="GET"):
        c.request(method, url)
        r = c.getresponse()
        return r, r.read()

    try:
        for name, data in files.items():
            for method in ["GET", "HEAD"]:
                r, body = request(path(name), method)
                assert r.status == 200 and body == (data if method == "GET" else b""), (
                    method,
                    name,
                    r.status,
                )
                expected_type = MIME[Path(name).suffix]
                if name.endswith(".js") and redirect == 307:
                    expected_type = "text/javascript"
                assert r.headers.get_content_type() == expected_type, name
                policy(r)
            if name.endswith(".html"):
                r, _ = request("/" + name)
                assert r.status == redirect and r.getheader("Location") == path(name), (
                    name
                )
        for url in MISSING:
            r, body = request(url)
            assert r.status == 404 and body == files["404.html"], (url, r.status)
            policy(r)
        print(
            "53 GET + 53 HEAD, 43 redirects,",
            len(MISSING),
            "missing paths with policy OK",
            flush=True,
        )
        reserved = []
        for url in ["/_headers", "/_headers/"]:
            r, body = request(url)
            assert b"Content-Security-Policy" not in body
            if r.status != 404 or body != files["404.html"]:
                reserved.append((url, r.status))
            else:
                policy(r)
        return reserved
    finally:
        c.close()


def browser(files, axe, shots):
    from playwright.sync_api import sync_playwright

    from checks.preview_v4 import methods, museum

    problems = []
    scans = layouts = 0
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.getenv("CHROMIUM") or None)
        print("Chromium", b.version, flush=True)
        page = b.new_page()
        page.set_default_timeout(6500)

        def guard(route):
            r = route.request
            if r.method != "GET" or not r.url.startswith((BASE + "/", "data:")):
                problems.append(r.url)
                return route.abort()
            route.continue_()

        page.route("**/*", guard)
        page.on("pageerror", lambda err: problems.append(str(err)))
        page.on(
            "console",
            lambda m: (
                problems.append(m.text[:160])
                if m.type == "error" and "404 (Not Found)" not in m.text
                else None
            ),
        )
        page.on(
            "response",
            lambda r: (
                problems.append(r.url)
                if r.status >= 400 and r.url != BASE + "/private/data"
                else None
            ),
        )
        if axe:
            page.add_init_script(path=str(axe))
        for width in (360, 390, 1440):
            page.set_viewport_size({"width": width, "height": 900})
            for name in sorted(files):
                if not name.endswith(".html"):
                    continue
                missing = name == "404.html"
                url = BASE + ("/private/data" if missing else path(name))
                response = page.goto(url)
                assert response.status == (404 if missing else 200) and page.url == url
                page.evaluate("document.fonts.ready")
                assert page.locator("h1").count() == 1
                assert page.evaluate(
                    "document.fonts.size>0 && [...document.fonts].some(f=>f.status==='loaded')"
                ), name
                if missing:
                    assert page.locator("main a").count() == 3
                else:
                    lang = name[:2] if name != "index.html" else "en"
                    assert page.locator("html").get_attribute("lang") == lang
                    assert (
                        page.locator(".languages [aria-current]").get_attribute("lang")
                        == lang
                    )
                    assert page.locator(".languages a").count() == 3
                    # QALQON V6 found that literal .html links missed clean paths.
                    is_nav = name in {
                        "index.html",
                        "uz.html",
                        "ru.html",
                    } or name.endswith(
                        ("-academy.html", "-methods.html", "-museum.html")
                    )
                    assert page.locator('nav a[aria-current="page"]').count() == int(
                        is_nav
                    ), name
                    assert page.evaluate("""() => [...document.querySelectorAll('nav a,.picks a')].every(
                        a => (a.pathname===location.pathname)===(a.getAttribute('aria-current')==='page'))"""), (
                        name
                    )
                    if page.locator(".picks").count():
                        assert (
                            page.locator('.picks a[aria-current="page"]').count() == 1
                        ), name
                if page.locator("[data-image]").count():
                    page.wait_for_selector("#photo-status", state="hidden")
                if name.endswith("-museum.html"):
                    museum(page, width)
                elif name.endswith("-methods.html"):
                    methods(page)
                elif name.endswith("-academy.html"):
                    buttons = page.locator(".lesson button")
                    buttons.first.press("Space")
                    first = page.inner_text("#feedback")
                    buttons.last.press("Enter")
                    assert first and first != page.inner_text("#feedback")
                elif name.endswith("-sources.html"):
                    page.locator("summary").press("Enter")
                    assert page.is_visible("details code")
                elif page.locator("#show").count():
                    page.locator("#show").press("Enter")
                    assert page.is_visible(".interpret")
                    assert page.locator(".rank").count() == (
                        0 if "ISic000545" in name else 5
                    )
                assert page.evaluate(
                    "document.documentElement.scrollWidth<=innerWidth"
                ), (width, name)
                assert not page.context.cookies()
                assert await_empty_storage(page), name
                assert not problems, problems[:3]
                if axe and width != 390:
                    result = page.evaluate(
                        """async()=>{const r=await axe.run({runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}});return [...r.violations,...r.incomplete].map(x=>[x.id,x.nodes.map(n=>n.target)])}"""
                    )
                    assert not result, (width, name, result)
                    scans += 1
                if shots and (width, name) in {
                    (360, "uz.html"),
                    (390, "ru-museum.html"),
                    (1440, "index.html"),
                    (1440, "en-methods.html"),
                    (390, "404.html"),
                }:
                    page.screenshot(
                        path=str(shots / f"{width}-{name[:-5]}.jpg"),
                        full_page=True,
                        quality=92,
                    )
                layouts += 1
            page.goto(BASE + "/en-museum.html#provenance")
            assert page.url == BASE + "/en-museum#provenance" and page.is_visible(
                "#provenance"
            )
            for lang in ("ru", "uz", "en"):
                page.locator(f'.languages a[lang="{lang}"]').press("Enter")
                page.wait_for_url(BASE + "/" + lang + "-museum")
                page.locator(".heading a").press("Enter")
                page.wait_for_url("**-museum#provenance")
                page.locator(".credits a").nth(3).press("Enter")
                page.wait_for_url(BASE + "/" + lang + "-methods#rights")
                assert page.is_visible("#rights")
                page.go_back()
            page.goto(BASE + "/private/data")
            page.locator('a[href="/ru"]').press("Enter")
            page.wait_for_url(BASE + "/ru")
            assert not problems, problems[:3]
            print(width, "complete", layouts, "layouts", scans, "axe scans", flush=True)
        b.close()


def await_empty_storage(page):
    return page.evaluate("""async()=>!localStorage.length && !sessionStorage.length &&
        !(await indexedDB.databases()).length && !(await caches.keys()).length &&
        !(await navigator.serviceWorker.getRegistrations()).length""")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("target", type=Path)
    p.add_argument("--local", action="store_true")
    p.add_argument(
        "--assets",
        action="store_true",
        help="Static Assets expects 307 instead of Pages 308",
    )
    p.add_argument("--axe", type=Path)
    p.add_argument("--shots", type=Path)
    args = p.parse_args()
    public = inventory(args.source, args.target)
    if not args.local and (args.axe or args.shots or args.assets):
        p.error("Browser options require --local")
    if args.local:
        failures = transport(public, 307 if args.assets else 308)
        browser(public, args.axe, args.shots)
        if failures:
            raise SystemExit(f"HOLD provider-only routes {failures}")
        print("Both provider-only routes denied with 404 and policy. Release HOLD.")
