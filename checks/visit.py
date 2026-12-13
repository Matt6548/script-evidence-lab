"""Run against the loopback visitor process. No remote navigation."""

import os
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8897"


def check():
    issues = []
    seen = 0
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.getenv("CHROMIUM") or None)
        t = b.new_page()
        t.set_default_timeout(7000)
        t.on("pageerror", lambda e: issues.append(str(e)))
        t.on("console", lambda m: issues.append(m.text) if m.type == "error" else None)
        t.on(
            "request",
            lambda r: (
                issues.append(r.url) if not r.url.startswith(BASE + "/") else None
            ),
        )
        for path in (
            "/register/",
            "/upload/",
            "/login/",
            "/workspace/",
            "/account/",
            "/admin/",
            "/record/",
            "/reproduce/km-r0-c11/",
        ):
            assert t.request.get(BASE + path).status == 404
            assert t.request.post(BASE + path).status == 404
        assert t.request.post(BASE + "/visit/en/").status == 405
        for lang in ("en", "ru", "uz"):
            for w in (360, 390, 768, 1440):
                t.set_viewport_size({"width": w, "height": 900})
                for path in (
                    "",
                    "km-r0-c11/",
                    "km-r0-c22/",
                    "km-r0-c29/",
                    "km-r0-c11/sources/",
                    "ISic000503/",
                    "ISic000545/",
                    "ISic000503/sources/",
                    "academy/",
                ):
                    r = t.goto(f"{BASE}/visit/{lang}/{path}")
                    assert r.status == 200
                    t.evaluate("document.fonts.ready")
                    assert t.locator("html").get_attribute("lang") == lang
                    assert t.locator("form").count() == 0
                    if t.locator("#show").count():
                        t.locator("#show").click()
                        assert t.is_visible(".interpret")
                        if path == "ISic000545/":
                            assert not t.locator(".rank").count()
                        else:
                            assert t.locator(".rank").count() == 5
                            t.locator(".rank").nth(1).press("Enter")
                            assert (
                                t.inner_text("#candidate")
                                == t.locator(".rank strong").nth(1).inner_text()
                            )
                        if path.startswith("km"):
                            t.locator("#zoom").press("ArrowRight")
                            assert "1.1" in t.locator(
                                ".duo canvas"
                            ).first.get_attribute("style")
                            t.locator("#zoom").press("Home")
                            t.locator(".rank").first.press("Enter")
                            assert t.locator(".picks a[aria-current]").count() == 1
                    if path == "academy/":
                        t.locator(".lesson button").last.press("Enter")
                        assert t.inner_text("#feedback")
                    assert t.evaluate(
                        "document.documentElement.scrollWidth<=innerWidth"
                    ), (w, lang, path)
                    seen += 1
                    key = {
                        (1440, "en", ""): "home",
                        (1440, "en", "km-r0-c11/"): "evidence",
                        (390, "ru", "km-r0-c11/"): "mobile",
                        (360, "uz", "ISic000503/"): "latin",
                        (768, "ru", "ISic000545/"): "abstention",
                    }.get((w, lang, path))
                    if key and os.getenv("SHOTS"):
                        t.screenshot(
                            path=str(Path(os.environ["SHOTS"]) / (key + ".jpg")),
                            full_page=True,
                            quality=89,
                        )
        assert not issues, issues[:4]
        assert not t.context.cookies()
        t.route("**/plate.png", lambda r: r.fulfill(status=200, body="bad digest"))
        t.goto(BASE + "/visit/en/km-r0-c11/")
        t.wait_for_function(
            "document.querySelector('#status').textContent===document.querySelector('#status').dataset.error"
        )
        assert t.locator("#show").is_disabled()
        print(
            "Chromium",
            b.version,
            seen,
            "layouts, guest routes, no cookies, failed asset check OK",
        )
        b.close()


if __name__ == "__main__":
    check()
