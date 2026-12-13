"""Optional Chromium checks against a disposable Django database."""

import os
from io import BytesIO
from pathlib import Path

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from PIL import Image
from playwright.sync_api import sync_playwright


class Browser(StaticLiveServerTestCase):
    def setUp(self):
        playwright = sync_playwright().start()
        self.addCleanup(playwright.stop)
        self.browser = playwright.chromium.launch(
            executable_path=os.getenv("CHROMIUM") or None
        )
        self.addCleanup(self.browser.close)
        self.errors = []
        self.page = self.new_page()

    def new_page(self):
        page = self.browser.new_page(
            viewport={"width": 1440, "height": 960}, locale="en-US"
        )
        page.set_default_timeout(5000)
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.on(
            "console",
            lambda m: self.errors.append(m.text) if m.type == "error" else None,
        )
        return page

    def go(self, path):
        r = self.page.goto(self.live_server_url + path)
        self.assertEqual(r.status, 200, path)
        self.page.evaluate("document.fonts.ready")

    def shot(self, name):
        if out := os.getenv("SHOTS"):
            self.page.evaluate("document.fonts.ready")
            self.page.screenshot(
                path=str(Path(out) / (name + ".jpg")), quality=87, full_page=True
            )

    def test_layouts(self):
        page = self.page
        for language in ["en", "ru", "uz"]:
            self.go("/")
            with page.expect_navigation():
                page.select_option("select[name=language]", language)
            self.assertEqual(page.locator("html").get_attribute("lang"), language)
            for width in [360, 390, 768, 1090, 1440]:
                page.set_viewport_size({"width": width, "height": 900})
                for route in [
                    "/",
                    "/library/",
                    "/library/454661/",
                    "/studio/",
                    "/atlas/",
                    "/academy/",
                    "/register/",
                ]:
                    self.go(route)
                    self.assertTrue(
                        page.evaluate(
                            "document.documentElement.scrollWidth <= innerWidth"
                        ),
                        (width, route, language),
                    )
                    if (language, width, route) in {
                        ("en", 1440, "/"),
                        ("ru", 390, "/"),
                        ("uz", 390, "/library/454661/"),
                        ("en", 1440, "/atlas/"),
                    }:
                        self.shot(
                            language + str(width) + (route.split("/")[1] or "home")
                        )
            page.set_viewport_size({"width": 360, "height": 760})
            page.click(".mobile")
            self.assertTrue(page.locator("nav").is_visible())
        self.assertFalse(self.errors, self.errors[:2])

    def test_studio(self):
        self.go("/studio/")
        p = self.page
        p.wait_for_function("Array.from(document.images).every(img=>img.naturalWidth)")
        p.click("#swap")
        self.assertEqual(p.input_value("#a"), "327385")
        p.locator("#zoom").fill("1.7")
        p.locator(".stage").press("ArrowLeft")
        self.assertIn("-20px", p.locator(".stage img").first.get_attribute("style"))
        self.shot("studio")
        p.select_option("#mode", "wipe")
        p.locator("#mix").fill("33")
        self.assertIn("33%", p.locator(".stage div").last.get_attribute("style"))
        p.select_option("#mode", "opacity")
        self.assertIn("0.33", p.locator(".stage div").last.get_attribute("style"))
        p.click("#reset")
        self.assertEqual(p.input_value("#zoom"), "1")
        p.click("summary")
        p.fill("#first", "α\nβ")
        p.fill("#second", "α\nγ")
        self.assertEqual(p.locator(".different").count(), 2)
        self.assertFalse(self.errors, self.errors[:2])

    def register(self, page, name):
        page.goto(self.live_server_url + "/register/")
        page.fill("#id_username", name)
        for sel in ("#id_password1", "#id_password2"):
            page.fill(sel, "Local-Synthetic-test-908!")
        page.click("main button")
        page.wait_for_url("**/workspace/")

    def test_workspace(self):
        owner = self.page
        other = self.new_page()
        self.register(owner, "owner_fixture")
        self.register(other, "reviewer_fixture")
        self.go("/library/454661/")
        owner.click('form[action="study/"] button')
        owner.wait_for_url("**/record/*/")
        self.assertIn("2004.87", owner.inner_text("main"))
        self.assertEqual(other.request.get(owner.url).status, 404)
        self.go("/workspace/")
        owner.click("a[href='/upload/']")
        owner.fill("#id_title", "Synthetic sample")
        data = BytesIO()
        Image.new("RGB", (180, 120), "teal").save(data, "PNG")
        owner.set_input_files(
            "#id_asset",
            {"name": "test.png", "mimeType": "image/png", "buffer": data.getvalue()},
        )
        owner.check("#id_synthetic")
        owner.click("main button")
        owner.wait_for_url("**/record/*/")
        url = owner.url
        self.assertEqual(other.request.get(url).status, 404)
        owner.fill("#id_observation", "A single colour")
        owner.fill("#id_citation", "Synthetic fixture")
        owner.click('[value="note"]')
        owner.locator(".log").wait_for()
        owner.locator("details").filter(has_text="Invite reviewer").locator(
            "summary"
        ).click()
        owner.fill("#id_username", "reviewer_fixture")
        owner.click('[value="invite"]')
        other.goto(url)
        other.fill("#id_comment", "Independent test comment")
        other.click('[value="review"]')
        owner.reload()
        self.assertIn("Independent test comment", owner.inner_text("main"))
        owner.locator("details").filter(has_text="Invite reviewer").locator(
            "summary"
        ).click()
        owner.click('[value="revoke"]')
        self.assertEqual(other.request.get(url + "image/").status, 404)
        self.assertFalse(self.errors, self.errors[:2])

    def test_local_reproduction(self):
        page = self.page
        self.register(page, "reproduction_fixture")
        page.locator("main details summary").click()
        page.select_option("#preset", "ISic000545")
        page.click("#run-local button")
        page.wait_for_url("**/record/*/")
        self.assertIn("insufficient_evidence", page.inner_text("main"))
        exported = page.request.get(page.url + "export/").json()
        self.assertEqual(
            exported["entries"][0]["data"]["parameters"]["case"], "ISic000545"
        )
        self.assertEqual(exported["entries"][0]["data"]["hypotheses"], [])
        self.assertFalse(self.errors, self.errors[:2])
