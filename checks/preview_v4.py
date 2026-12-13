"""Real Chromium checks of visitor pages, the extracted ZIP and a nested local URL."""

import argparse
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from zipfile import ZipFile

import django
from playwright.sync_api import sync_playwright

from preview.export import ROUTES, build

VISITOR = "http://127.0.0.1:8897/"
WIDTHS = (360, 390, 768, 1440)


class Silent(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def screenshot(page, name):
    if os.getenv("SHOTS"):
        page.screenshot(
            path=str(Path(os.environ["SHOTS"]) / (name + ".jpg")),
            full_page=True,
            quality=90,
        )


def museum(page, width):
    options = page.locator(".options button")
    assert options.count() == 3
    assert page.locator(".explanation:visible").get_attribute("id") == "info-a3"
    select = page.locator(".quick button") if width < 731 else options
    select.nth(1).press("Enter")
    assert "0.77706766" in page.inner_text("#info-a2")
    select.last.press("Space")
    assert page.is_visible("#info-b1") and "0.77247855" in page.inner_text("#info-b1")
    assert page.is_visible("#rotation")

    def detail():
        return page.locator("#detail").evaluate("c=>c.toDataURL()")

    rotated = detail()
    page.locator("#aligned").press("Space")
    assert rotated != detail()
    page.locator("#aligned").press("Space")
    assert rotated == detail()
    page.locator("#scale").press("ArrowRight")
    assert rotated != detail()
    page.locator("#scale").press("Home")
    page.locator("#mono").press("Space")
    assert (
        page.locator("#detail").evaluate("c=>getComputedStyle(c).filter")
        == "grayscale(1)"
    )
    page.locator("#mono").press("Space")
    page.locator(".full summary").press("Enter")
    assert page.is_visible("#full")
    page.locator(".full summary").press("Enter")
    assert page.locator(".options [aria-pressed=true]").get_attribute("data-id") == "B1"


def methods(page):
    assert page.locator("aside b").all_inner_texts() == ["HOLD"] * 3
    for key, a, b in (
        ("dedication", "22/60", "23/60"),
        ("funerary", "49/60", "19/60"),
        ("all", "71/120", "42/120"),
    ):
        page.locator(f'[data-group="{key}"]').press("Enter")
        assert page.locator(
            "[data-subset]:visible .row:first-child code"
        ).all_inner_texts() == [a, b]
        assert page.locator("meter:visible").count() == 9
    page.locator(".full summary").press("Enter")
    assert "56/64" in page.inner_text(".full") and "0/64" in page.inner_text(".full")


def visit(browser, mode, base, widths):
    issues = []
    page = browser.new_page()
    page.set_default_timeout(5000)
    page.on("pageerror", lambda e: issues.append(str(e)))
    page.on(
        "console", lambda m: issues.append(m.text[:150]) if m.type == "error" else None
    )

    def guard(route):
        url = route.request.url
        if route.request.method != "GET" or not url.startswith((base, "data:")):
            issues.append(url[:150])
            route.abort()
        else:
            route.continue_()

    page.route("**/*", guard)
    page.on(
        "response", lambda r: issues.append(r.url[:150]) if r.status >= 400 else None
    )
    seen = 0
    for w in widths:
        page.set_viewport_size({"width": w, "height": 900})
        for path, name in ROUTES.items():
            _, _, language, key, *rest = path.split("/")
            if mode == "visitor" and key not in ("", "museum", "methods"):
                continue
            r = page.goto(base + (path[1:] if mode == "visitor" else name))
            assert r.status == 200, (name, r.status)
            page.evaluate("document.fonts.ready")
            assert page.locator("html").get_attribute("lang") == language
            assert page.locator("h1").count() == 1
            assert (
                page.locator(".languages [aria-current]").get_attribute("lang")
                == language
            )
            assert not page.locator(
                "form, iframe, [contenteditable], input[type=file]"
            ).count()
            assert page.locator('a[href$="/issues/10"]').count() >= 1
            if not key or key == "museum":
                page.wait_for_selector("#photo-status", state="hidden")
            if key == "museum":
                museum(page, w)
            elif key == "methods":
                methods(page)
            elif key == "academy":
                page.locator(".lesson button").last.press("Enter")
                assert page.inner_text("#feedback")
            elif key:
                if key.startswith("km"):
                    page.wait_for_selector("#status", state="hidden")
                if rest[0] == "sources":
                    page.locator("summary").press("Enter")
                    assert page.is_visible("details code")
                else:
                    page.locator("#show").press("Enter")
                    assert page.is_visible(".interpret")
                    if key == "ISic000545":
                        assert not page.locator(".rank").count()
                    else:
                        assert page.locator(".rank").count() == 5
                        page.locator(".rank").nth(1).press("Enter")
                        assert (
                            page.inner_text("#candidate")
                            == page.locator(".rank strong").nth(1).inner_text()
                        )
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                w,
                name,
                mode,
            )
            assert not issues, (mode, name, issues[:3])
            if mode == "file":
                capture = {
                    (1440, "index.html"): "home",
                    (1440, "en-museum.html"): "stela",
                    (1440, "en-methods.html"): "methods",
                    (360, "uz.html"): "uz360",
                    (390, "ru-museum.html"): "ru390",
                    (768, "uz-methods.html"): "uz768",
                }.get((w, name))
                if capture:
                    screenshot(page, capture)
            seen += 1
    assert not page.context.cookies()
    if mode == "visitor":
        page.route("**/544320.webp", lambda r: r.fulfill(status=200, body="corrupt"))
        page.goto(base + "visit/ru/museum/")
        page.wait_for_function(
            "document.querySelector('#photo-status').textContent===document.querySelector('#photo-status').dataset.error"
        )
        assert not page.is_visible(".stela")
    else:
        page.goto(base + "index.html")
        page.locator(".lead .btn").click()
        page.wait_for_selector(".stela", state="visible")
        page.locator(".languages a").nth(1).click()
        assert page.url == base + "ru-museum.html"
        page.wait_for_selector(".stela", state="visible")
        page.locator(".heading a").click()
        assert page.url.endswith("#provenance")
        page.locator(".credits a").nth(3).click()
        assert page.url == base + "ru-methods.html#rights"
        page.wait_for_load_state("networkidle")
    assert not issues, issues[:3]
    page.context.close()
    print(
        f"{mode}: {seen} layouts, no unexpected requests, browser errors or cookies",
        flush=True,
    )


def run(path):
    # Never extract user-supplied bytes or execute a different build.
    if path.read_bytes() != build():
        raise ValueError("archive does not match a fresh build")
    with TemporaryDirectory() as folder, sync_playwright() as engine:
        sub = Path(folder) / "review"
        with ZipFile(path) as archive:
            archive.extractall(sub)
        browser = engine.chromium.launch(executable_path=os.getenv("CHROMIUM") or None)
        print("Chromium", browser.version, flush=True)
        visit(browser, "visitor", VISITOR, WIDTHS)
        visit(browser, "file", sub.as_uri() + "/", WIDTHS)
        with ThreadingHTTPServer(
            ("127.0.0.1", 0), partial(Silent, directory=folder)
        ) as server:
            Thread(target=server.serve_forever, daemon=True).start()
            try:
                visit(
                    browser,
                    "http",
                    f"http://127.0.0.1:{server.server_port}/review/",
                    [390],
                )
            finally:
                server.shutdown()
        browser.close()


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    os.environ["LAB_MODE"] = "visitor"
    os.environ["DJANGO_SETTINGS_MODULE"] = "platformlab.settings"
    django.setup()
    run(parser.parse_args().archive)
