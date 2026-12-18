"""Regression tests on a deterministic #24 rebuild. No provider accounts or network."""

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from checks.v6 import pages

from . import audit, release
from .rehearse import launch_args


class Release(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.tmp = Path(tmp.name)
        original = cls.tmp / "original.zip"
        subprocess.run(
            [sys.executable, "-m", "preview.export", original],
            capture_output=True,
            check=True,
        )
        cls.host = cls.tmp / "host.zip"
        cls.host.write_bytes(pages.build(original)[0])
        cls.entries = release.prepare(cls.host)

    def setUp(self):
        self.root = self.tmp / self._testMethodName

    def test_byte_identity_and_boundary(self):
        self.assertEqual(self.entries["candidate.zip"], self.host.read_bytes())
        self.assertEqual(self.entries, release.prepare(self.host))
        release.stage(self.root, self.entries)
        public = self.root / "public"
        self.assertEqual(sum(p.is_file() for p in public.rglob("*")), 54)
        self.assertEqual(sum(p.suffix == ".html" for p in public.rglob("*")), 43)
        self.assertIn("Internal review only", (public / "notices.txt").read_text())
        receipt = json.loads(self.entries["receipt.json"])
        self.assertIsNone(receipt["origin"])
        self.assertEqual(receipt["deployment"], "HOLD")
        self.assertEqual(receipt["public_count"], 53)
        self.assertEqual(
            json.loads(self.entries["assets.json"]),
            {
                "name": "script-evidence-lab",
                "compatibility_date": "2026-06-01",
                "workers_dev": True,
                "preview_urls": False,
                "observability": {"enabled": False},
                "assets": {
                    "directory": "./public",
                    "html_handling": "auto-trailing-slash",
                    "not_found_handling": "404-page",
                },
            },
        )

    def test_actual_candidate(self):
        entries = release.prepare(self.host, True)
        release.stage(self.root, entries)
        self.assertEqual(entries["receipt.json"], audit.RECEIPT.read_bytes())
        self.assertEqual(entries, release.prepare(self.host, True))
        self.assertEqual(
            {
                k
                for k in entries
                if k.startswith("public/") and entries[k] != self.entries[k]
            },
            {"public/notices.txt", "public/manifest.json"},
        )
        result = audit.audit(self.host, self.root / "candidate.zip")
        self.assertEqual(
            pages.encode(result), (audit.RECEIPT.parent / "review.json").read_bytes()
        )
        self.assertEqual(len(result["public"]), 53)
        self.assertEqual(result["deployment"], "HOLD")

    def test_audit_refuses_old_candidate(self):
        with self.assertRaises(ValueError):
            audit.audit(self.host, self.host)

    def test_audit_refuses_modified_container(self):
        data = release.prepare(self.host, True)["candidate.zip"]
        self.root.write_bytes(data[:-1] + b"X")
        with self.assertRaises(ValueError):
            audit.audit(self.host, self.root)

    def test_refuses_overwrite(self):
        self.root.mkdir()
        with self.assertRaises(FileExistsError):
            release.stage(self.root, self.entries)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_rejects_altered_archive(self):
        self.root.write_bytes(self.host.read_bytes() + b"x")
        with self.assertRaises(ValueError):
            release.prepare(self.root)

    def test_rejects_unlisted_paths(self):
        release.stage(self.root, self.entries)
        for path in [
            ".env",
            "public/.assetsignore",
            "public/_worker.js",
            "public/lesson.html",
            "public/evidence/secrets.txt",
        ]:
            extra = self.root / path
            extra.write_text("synthetic")
            with self.assertRaises(ValueError):
                release.verify(self.root, self.entries)
            extra.unlink()

    def test_rejects_missing_or_changed_bytes(self):
        release.stage(self.root, self.entries)
        for path in [
            "public/manifest.json",
            "public/notices.txt",
            "public/_headers",
            "assets.json",
            "receipt.json",
            "public/index.html",
        ]:
            f = self.root / path
            f.unlink()
            with self.assertRaises(ValueError):
                release.verify(self.root, self.entries)
            f.write_bytes(b"x" + self.entries[path][1:])
            with self.assertRaises(ValueError):
                release.verify(self.root, self.entries)
            f.write_bytes(self.entries[path])

    def test_rejects_links(self):
        release.stage(self.root, self.entries)
        path = self.root / "public/ru.html"
        other = self.tmp / "same.html"
        path.rename(other)
        for create in [path.symlink_to, path.hardlink_to]:
            create(other)
            with self.assertRaises(ValueError):
                release.verify(self.root, self.entries)
            path.unlink()

    def test_no_software_approval(self):
        with (
            patch.object(release, "APPROVED_NOTICE_SHA", None),
            self.assertRaisesRegex(ValueError, "HOLD"),
        ):
            release.prepare(self.host, True)

    def test_synthetic_notice_scope(self):
        # Exercise the future transformation in memory only.
        text = b"TEST FIXTURE ONLY. PRIVATE."
        before = release.read_host(self.host)
        with (
            patch.object(release, "APPROVED_NOTICE_SHA", release.sha(text)),
            patch.object(Path, "read_bytes", return_value=text),
        ):
            after = release.derivative(before)
        self.assertEqual(set(after), set(before))
        self.assertEqual(
            {n for n in before if before[n] != after[n]},
            {"notices.txt", "manifest.json"},
        )
        self.assertEqual(
            before["notices.txt"].partition(release.CREDITS)[1:],
            after["notices.txt"].partition(release.CREDITS)[1:],
        )
        manifest = json.loads(after["manifest.json"])
        self.assertEqual(manifest["review"], "HOLD")
        self.assertEqual(
            manifest["files"]["notices.txt"], pages.record(after["notices.txt"])
        )
        with (
            patch.object(release, "APPROVED_NOTICE_SHA", release.sha(text)),
            patch.object(Path, "read_bytes", return_value=text + b"x"),
            self.assertRaises(ValueError),
        ):
            release.derivative(before)

    def test_cli_environment(self):
        with patch.dict(
            os.environ,
            {"CLOUDFLARE_API_TOKEN": "synthetic", "NODE_OPTIONS": "synthetic"},
        ):
            env, dry, dev = launch_args(Path("wrangler"), self.tmp, False)
        self.assertNotIn("CLOUDFLARE_API_TOKEN", env)
        self.assertNotIn("NODE_OPTIONS", env)
        self.assertEqual(env["WRANGLER_SEND_METRICS"], "false")
        self.assertIn("--dry-run", dry)
        self.assertIn("--local", dev)
        self.assertIn("127.0.0.1", dev)
        self.assertNotIn("--remote", dev)
