"""Acceptance evidence for reviewers. No private fixture or external network."""

import base64
import json
import os
import signal
import subprocess
import sys
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import skipUnless
from unittest.mock import patch
from zipfile import ZipFile

from django.conf import settings
from django.test import SimpleTestCase, override_settings

from checks.verify_export import verify

from . import export, worker
from .assets import DESIGN, FONTS, KMNIST, STATIC, STELA, VISITOR
from .protocol import ROOT, digest


@override_settings(
    ROOT_URLCONF="preview.guest",
    MIDDLEWARE=settings.GUEST_MIDDLEWARE,
    TEMPLATES=[{**settings.TEMPLATES[0], "OPTIONS": {"context_processors": []}}],
    APPEND_SLASH=False,
)
class Visitor(SimpleTestCase):
    def test_no_db_no_worker(self):
        with patch.object(worker, "execute", side_effect=AssertionError):
            for path in export.ROUTES:
                with self.subTest(path=path):
                    response = self.client.get(path)
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(self.client.head(path).status_code, 200)
                    self.assertEqual(self.client.post(path).status_code, 405)
                    self.assertEqual(response["X-Robots-Tag"], "noindex, nofollow")
                    self.assertIn(
                        "frame-ancestors 'none'", response["Content-Security-Policy"]
                    )
                    self.assertFalse(response.cookies)

    def test_asset_exclusions(self):
        for name in VISITOR:
            path = "/static/" + name
            self.assertEqual(self.client.get(path).status_code, 200)
            self.assertEqual(self.client.post(path).status_code, 405)
        for name in (
            "lab.js",
            "lab.css",
            "collection/322006.webp",
            "collection/454034.webp",
            "fonts/",
            "evidence/",
            "preview/proofs.json",
        ):
            self.assertEqual(self.client.get("/static/" + name).status_code, 404)
        for path in (
            "museum/sources/",
            "academy/sources/",
            "methods/sources/",
            "museum/upload/",
            "unknown/",
        ):
            self.assertEqual(self.client.get("/visit/en/" + path).status_code, 404)
        self.assertEqual(self.client.post("/").status_code, 405)

    def test_review_boundaries(self):
        for lang in ("en", "ru", "uz"):
            methods = self.client.get(f"/visit/{lang}/methods/")
            self.assertContains(methods, "HOLD</b>", count=3)
            for fraction in (
                "71/120",
                "80/120",
                "42/120",
                "33/120",
                "62/100",
                "6/64",
                "56/64",
                "0/64",
            ):
                self.assertContains(methods, fraction)
            museum = self.client.get(f"/visit/{lang}/museum/")
            for item in (
                "12.184",
                "544320",
                "548476",
                "A1",
                "0.86412816",
                "0.77706766",
                "0.77247855",
            ):
                self.assertContains(museum, item)
            self.assertContains(museum, "data-turn=", count=3)


class Archive(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        with TemporaryDirectory() as folder:
            path = Path(folder) / "read-only.zip"
            cmd = [sys.executable, "-B", "-m", "preview.export", str(path)]
            env = {
                "PATH": os.environ["PATH"],
                "LAB_MODE": "local",
                "LAB_DB": str(Path(folder) / "canary.sqlite3"),
            }
            first = subprocess.run(
                cmd, cwd=ROOT, env=env, capture_output=True, check=True
            )
            cls.payload_count = verify(path)
            raw = path.read_bytes()
            cls.other = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True)
            if path.read_bytes() != raw or Path(env["LAB_DB"]).exists():
                raise ValueError("overwritten file or database access")
            with ZipFile(path, "a") as extra:
                extra.writestr("unlisted.txt", b"fixture")
            try:
                verify(path)
            except ValueError:
                pass
            else:
                raise AssertionError("unlisted file accepted")
            path.unlink()
            second = subprocess.run(
                cmd, cwd=ROOT, env=env, capture_output=True, check=True
            )
            if path.read_bytes() != raw or first.stdout != second.stdout:
                raise ValueError("non-reproducible archive")
            with ZipFile(BytesIO(raw)) as z:
                if z.testzip() or len(z.namelist()) != len(set(z.namelist())):
                    raise ValueError("damaged or duplicate archive entry")
                cls.files = {name: z.read(name) for name in z.namelist()}
            cls.manifest = json.loads(cls.files.pop("manifest.json"))

    def test_exact_inventory(self):
        self.assertEqual(self.payload_count, 51)
        self.assertNotEqual(self.other.returncode, 0)
        self.assertEqual(len(export.ROUTES), 42)
        expected = {
            *export.ROUTES.values(),
            *DESIGN,
            STELA + ".js",
            KMNIST + ".js",
            "notices.txt",
            "ibm-plex-sans.txt",
            "source-serif-4.txt",
        }
        self.assertEqual(self.files.keys(), expected)
        self.assertEqual(
            self.manifest["files"],
            {k: {"bytes": len(v), "sha256": digest(v)} for k, v in self.files.items()},
        )
        self.assertEqual(export.verify_links(self.files), self.manifest["links"])
        self.assertEqual(self.manifest["review"], "HOLD")
        self.assertIn(
            "https://github.com/Matt6548/script-evidence-lab/issues/10",
            self.manifest["links"],
        )

    def test_bundled_sources(self):
        for name in (STELA, KMNIST):
            encoded = (
                self.files[name + ".js"].split(b";base64,")[1].removesuffix(b'";\n')
            )
            self.assertEqual(
                base64.b64decode(encoded, validate=True), (STATIC / name).read_bytes()
            )
        css = self.files["evidence/site.css"]
        self.assertEqual(css.count(b"data:font/woff2"), 8)
        for font in FONTS:
            self.assertIn(base64.b64encode((STATIC / font).read_bytes()), css)
        for name in DESIGN:
            if not name.endswith(".css"):
                self.assertEqual(self.files[name], (STATIC / name).read_bytes())

    def test_rendered_pages(self):
        for name in export.ROUTES.values():
            html = self.files[name]
            self.assertIn(b"connect-src 'none'", html)
            self.assertNotRegex(
                html,
                rb"HD[0-9]{6}|[.]veritas/|test[.]jsonl|training[=:]|csrfmiddlewaretoken|/workspace/|/reproduce/|/account/|/login/|/upload/|/register/|/admin/|/record/|/static/",
            )
            self.assertIn(b'content="no-referrer"', html)

    def test_reject_unapproved_links(self):
        for value in (
            b'<script src="https://github.com/script.js"></script>',
            b'<a href="ru.html#missing"></a>',
            b'<a href="data:text/html,x">X</a>',
            b'<img src="https://www.metmuseum.org/asset">',
            b'<a href="/account/">',
            b"<form></form>",
            b"<script>alert(1)</script>",
            b'<input onfocus="x">',
        ):
            with self.subTest(value=value), self.assertRaises(ValueError):
                export.verify_links(
                    {**self.files, "index.html": self.files["index.html"] + value}
                )

    def test_wrong_profile_refused(self):
        with self.assertRaises(RuntimeError):
            export.build()


@skipUnless(sys.platform == "linux", "worker is Linux-only")
class WorkerLimits(SimpleTestCase):
    def probe(self, action):
        code = (
            "import sys; sys.path.insert(0,sys.argv[1]); import child; child.bound()\n"
            + action
        )
        return subprocess.run(
            [sys.executable, "-I", "-S", "-B", "-c", code, str(ROOT / "preview")],
            capture_output=True,
            env={},
            timeout=8,
        )

    def test_real_memory_ceiling(self):
        p = self.probe(
            "try: bytearray(210*1024*1024)\nexcept MemoryError: print('bounded')"
        )
        self.assertEqual((p.returncode, p.stdout, p.stderr), (0, b"bounded\n", b""))

    def test_real_cpu_ceiling(self):
        p = self.probe("while True: pass")
        self.assertEqual(p.returncode, -signal.SIGKILL)

    def test_real_timeout_and_recovery(self):
        # Keep the actual host timeout/cleanup and replace only the child workload.
        run = subprocess.run

        def late(argv, **kwargs):
            self.assertEqual(kwargs["timeout"], 4)
            return run(
                [sys.executable, "-I", "-S", "-c", "import time; time.sleep(12)"],
                **kwargs,
            )

        with (
            patch.object(subprocess, "run", side_effect=late) as patched,
            self.assertRaises(worker.Unavailable),
        ):
            worker.execute("ISic000503")
        patched.assert_called_once()
        self.assertEqual(
            worker.execute("ISic000545")[1]["parameters"]["status"],
            "insufficient_evidence",
        )
