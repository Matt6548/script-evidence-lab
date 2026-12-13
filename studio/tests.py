import hashlib
import json
from io import BytesIO
from pathlib import Path

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase
from PIL import Image

from .models import Entry, Record
from .views import CATALOG

PASSWORD = "Synthetic-pass-2026!!"


def sample():
    dest = BytesIO()
    Image.new("RGB", (12, 10), "green").save(dest, "PNG")
    return SimpleUploadedFile("example.png", dest.getvalue(), "image/png")


class Public(TestCase):
    def test_catalog_rights_hash(self):
        self.assertEqual(len(CATALOG), 8)
        for obj in CATALOG:
            self.assertIs(obj["isPublicDomain"], True)
            path = (
                Path(__file__).parent
                / "static"
                / "collection"
                / f"{obj['objectID']}.webp"
            )
            self.assertEqual(
                hashlib.sha256(path.read_bytes()).hexdigest(), obj["sha256"]
            )
            self.assertContains(
                self.client.get(f"/library/{obj['objectID']}/"), obj["accessionNumber"]
            )

    def test_locales(self):
        for code, title in [
            ("en", "Explore ancient"),
            ("ru", "Исследуйте"),
            ("uz", "Qadimiy"),
        ]:
            self.client.post("/language/", {"language": code})
            self.assertContains(self.client.get("/"), title)
            for area in ("library", "studio", "atlas", "academy", "register", "login"):
                self.assertContains(self.client.get(f"/{area}/"), f'lang="{code}"')

    def test_search(self):
        r = self.client.get("/library/", {"q": "Ташкент", "group": "folio"})
        self.assertContains(r, "454661")
        self.assertNotContains(r, "327385")

    def test_registration_session_rotation_logout(self):
        self.client.post(
            "/register/",
            {"username": "pupil", "password1": PASSWORD, "password2": PASSWORD},
        )
        user = User.objects.get(username="pupil")
        self.assertTrue(user.password.startswith("argon2$"))
        self.assertContains(self.client.get("/workspace/"), "pupil")
        second = Client()
        self.assertEqual(
            second.post(
                "/login/", {"username": "pupil", "password": PASSWORD}
            ).status_code,
            302,
        )
        before = self.client.session.session_key
        self.client.post(
            "/account/",
            {
                "old_password": PASSWORD,
                "new_password1": PASSWORD + "xy",
                "new_password2": PASSWORD + "xy",
            },
        )
        self.assertNotEqual(before, self.client.session.session_key)
        self.assertEqual(second.get("/workspace/").status_code, 302)
        self.assertEqual(self.client.get("/logout/").status_code, 405)
        self.client.post("/logout/")
        self.assertEqual(self.client.get("/workspace/").status_code, 302)

    def test_cookies_csrf_and_headers(self):
        c = Client(enforce_csrf_checks=True)
        self.assertEqual(c.post("/login/", {}).status_code, 403)
        c.force_login(User.objects.create_user("reader"))
        r = c.get("/workspace/")
        self.assertIn("no-store", r["Cache-Control"])
        self.assertIn("object-src 'none'", r["Content-Security-Policy"])
        self.assertEqual(r["X-Frame-Options"], "DENY")
        self.assertEqual(c.post("/upload/", {"asset": sample()}).status_code, 403)

    def test_throttle(self):
        for _i in range(12):
            self.assertEqual(self.client.post("/login/", {}).status_code, 200)
        self.assertEqual(self.client.post("/register/", {}).status_code, 429)
        self.assertEqual(
            self.client.post("/register/", {}, REMOTE_ADDR="127.0.0.2").status_code, 200
        )


class Research(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user("one", password=PASSWORD)
        cls.other = User.objects.create_user("two")

    def setUp(self):
        self.client.force_login(self.owner)
        self.other_client = Client()
        self.other_client.force_login(self.other)
        self.client.post(
            "/upload/",
            {
                "title": "My object",
                "asset": sample(),
                "source": "https://example.org/n",
                "rights": "Own synthetic test",
                "synthetic": "on",
                "public_consent": "on",
            },
        )
        self.r = Record.objects.get()
        self.url = f"/record/{self.r.id}/"

    def test_default_private(self):
        self.assertFalse(self.r.public_consent or self.r.training_consent)
        self.assertNotContains(self.other_client.get("/workspace/"), "My object")
        self.assertNotContains(self.other_client.get("/studio/"), "My object")
        for path in ("", "original/", "image/", "export/"):
            self.assertEqual(self.other_client.get(self.url + path).status_code, 404)
            self.assertEqual(Client().get(self.url + path).status_code, 302)
        for action in ("delete", "note", "review", "invite", "permissions"):
            self.assertEqual(
                self.other_client.post(self.url, {"action": action}).status_code, 404
            )

    def test_review_and_revoke(self):
        self.client.post(self.url, {"action": "invite", "username": "two"})
        c = self.other_client
        self.assertContains(c.get(self.url), "Peer review")
        self.assertEqual(c.get(self.url + "image/").status_code, 200)
        self.assertEqual(c.get(self.url + "original/").status_code, 404)
        self.assertEqual(c.get(self.url + "export/").status_code, 404)
        self.assertEqual(
            c.post(
                self.url, {"action": "permissions", "public_consent": "on"}
            ).status_code,
            404,
        )
        self.assertEqual(
            c.post(
                self.url,
                {"action": "review", "verdict": "revise", "comment": "Try another"},
            ).status_code,
            302,
        )
        self.assertContains(self.client.get(self.url), "Try another")
        self.client.post(self.url, {"action": "revoke", "username": "two"})
        self.assertEqual(c.get(self.url + "image/").status_code, 404)
        self.assertEqual(c.post(self.url, {"action": "review"}).status_code, 404)

    def test_independent_permissions_and_withdrawal(self):
        for public, training in [(True, False), (False, True), (False, False)]:
            self.client.post(
                self.url,
                {
                    "action": "permissions",
                    "public_consent": public,
                    "training_consent": training,
                },
            )
            self.r.refresh_from_db()
            self.assertEqual(
                (self.r.public_consent, self.r.training_consent), (public, training)
            )
            self.assertNotContains(self.other_client.get("/library/"), "My object")
        self.assertEqual(Entry.objects.count(), 3)

    def test_provenance_required(self):
        for field, value in [("source", ""), ("rights", "unknown")]:
            Record.objects.update(**{field: value})
            self.assertContains(
                self.client.post(
                    self.url, {"action": "permissions", "training_consent": True}
                ),
                "known rights",
            )
            self.r.save()
        self.assertFalse(Entry.objects.exists())

    def test_original_preserved_and_preview_reencoded(self):
        raw = self.client.get(self.url + "original/")
        self.assertEqual(raw.content, sample().read())
        self.assertIn("attachment", raw["Content-Disposition"])
        self.assertEqual(
            self.client.get(self.url + "image/")["Content-Type"], "image/jpeg"
        )
        self.assertEqual(hashlib.sha256(raw.content).hexdigest(), self.r.digest)

    def test_invalid_files(self):
        for name, content in [
            ("x.jpg", b"not jpeg"),
            ("x.pdf", b"<script>"),
            ("x.txt", b"\xff"),
            ("x.svg", b"<svg>"),
            ("x.txt", b"a" * 5300000),
        ]:
            self.client.post(
                "/upload/", {"title": "Bad", "asset": SimpleUploadedFile(name, content)}
            )
        self.assertEqual(Record.objects.count(), 1)

    def test_document(self):
        self.client.post(
            "/upload/",
            {"title": "Text", "asset": SimpleUploadedFile("x.txt", "نقش".encode())},
        )
        r = Record.objects.get(title="Text")
        self.assertIsNone(r.preview)
        self.assertEqual(self.client.get(f"/record/{r.id}/image/").status_code, 404)

    def test_import_contract(self):
        d = {
            "schema": "sel.run.v1",
            "method": "fixture",
            "version": "0",
            "input_sha256": "mismatch",
            "preprocessing": [],
            "parameters": {},
            "seed": 1,
            "observations": [],
            "hypotheses": [],
            "limitations": "Synthetic",
            "evidence": ["fixture"],
        }
        for change in (
            {},
            {"schema": "v2"},
            {"seed": None},
            {"parameters": {"invalid": float("inf")}},
        ):
            self.client.post(
                self.url, {"action": "run", "payload": json.dumps({**d, **change})}
            )
        self.assertFalse(Entry.objects.exists())
        d["input_sha256"] = self.r.digest
        self.client.post(self.url, {"action": "run", "payload": json.dumps(d)})
        data = self.client.get(self.url + "export/").json()
        self.assertEqual(data["entries"][0]["data"], d)

    def test_note_and_delete(self):
        self.client.post(
            self.url,
            {"action": "note", "observation": "<script>text</script>", "citation": "A"},
        )
        self.assertContains(self.client.get(self.url), "&lt;script&gt;text")
        self.client.post(self.url, {"action": "delete", "password": "wrong"})
        self.assertTrue(Record.objects.exists())
        self.client.post(self.url, {"action": "delete", "password": PASSWORD})
        self.assertFalse(Record.objects.exists() or Entry.objects.exists())

    def test_study_public_object_privately(self):
        route = "/library/454661/study/"
        self.assertEqual(Client().post(route).status_code, 302)
        self.assertEqual(self.client.get(route).status_code, 405)
        for _ in range(2):
            self.assertEqual(self.client.post(route).status_code, 302)
        obj = Record.objects.get(extension="webp")
        self.assertIn("2004.87", obj.rights)
        url = f"/record/{obj.pk}/image/"
        self.assertEqual(self.client.get(url)["Content-Type"], "image/webp")
        self.assertEqual(self.other_client.get(url).status_code, 404)
        self.assertEqual(self.client.post("/library/99999/study/").status_code, 404)

    def test_pdf_download_only(self):
        data = b"%PDF-1.4\n% synthetic envelope\n%%EOF"
        self.client.post(
            "/upload/",
            {"title": "Paper", "asset": SimpleUploadedFile("example.pdf", data)},
        )
        obj = Record.objects.get(extension="pdf")
        url = f"/record/{obj.pk}/"
        self.assertEqual(self.client.get(url + "image/").status_code, 404)
        self.assertEqual(
            self.client.get(url + "original/")["Content-Type"],
            "application/octet-stream",
        )
        self.assertEqual(self.other_client.get(url + "original/").status_code, 404)

    def test_quota_applies_to_both_import_paths(self):
        for i in range(24):
            Record.objects.create(
                owner=self.owner,
                title=str(i),
                original=b"example",
                extension="txt",
                digest=hashlib.sha256(b"example").hexdigest(),
            )
        self.assertEqual(self.client.post("/library/327384/study/").status_code, 413)
        self.assertEqual(
            self.client.post(
                "/upload/", {"title": "Limit", "asset": sample()}
            ).status_code,
            413,
        )

    def test_superuser_has_no_implicit_research_authority(self):
        admin = User.objects.create(
            username="root_fixture", is_superuser=True, is_staff=True
        )
        c = Client()
        c.force_login(admin)
        for suffix in ("", "image/", "original/", "export/"):
            self.assertEqual(c.get(self.url + suffix).status_code, 404)
        for action in ("delete", "invite", "permissions"):
            self.assertEqual(c.post(self.url, {"action": action}).status_code, 404)
        self.assertNotContains(c.get("/workspace/"), self.r.title)
        self.assertEqual(c.get("/admin/").status_code, 404)

    def test_audit_minimization(self):
        with self.assertLogs("studio.audit", level="INFO") as log:
            self.client.post(
                self.url,
                {
                    "action": "note",
                    "observation": "TenantCanary",
                    "citation": "NeverLog",
                },
            )
            self.other_client.get(self.url + "original/?secret=NeverLog")
        text = " ".join(log.output)
        self.assertIn("event=note", text)
        self.assertIn("status=404", text)
        for secret in (
            "TenantCanary",
            "NeverLog",
            self.r.title,
            str(self.r.pk),
            self.r.digest,
        ):
            self.assertNotIn(secret, text)

    def test_private_inputs_cannot_approve_public_use(self):
        self.client.post(
            self.url,
            {
                "action": "permissions",
                "scope": "public",
                "training_authorization": "true",
                "review_status": "accepted",
                "shared_index": "true",
                "historical_benchmark": "true",
            },
        )
        self.r.refresh_from_db()
        self.assertFalse(self.r.training_consent or self.r.public_consent)
        self.assertNotContains(self.other_client.get("/library/"), self.r.title)
        self.assertEqual(
            self.client.get(self.url + "original/")["Content-Security-Policy"],
            "sandbox; default-src 'none'",
        )
