"""Use a real export from the unchanged #17 producer for packaging regressions."""

import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from . import pages
from .verify import inventory


class Hosting(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        cls.source = cls.root / "source.zip"
        subprocess.run(
            [sys.executable, "-m", "preview.export", cls.source],
            check=True,
            capture_output=True,
        )
        cls.data, cls.review = pages.build(cls.source)

    def test_identity(self):
        self.assertEqual(pages.build(self.source), (self.data, self.review))
        candidate = self.root / "good.zip"
        candidate.write_bytes(self.data)
        files = inventory(self.source, candidate)
        self.assertEqual(len(files), 53)
        self.assertNotIn("_headers", files)
        self.assertNotIn("review.json", files)
        self.assertNotIn("assets.json", files)

    def test_reject_modified_source(self):
        forged = self.root / "modified.zip"
        forged.write_bytes(self.source.read_bytes() + b"extra")
        with self.assertRaises(ValueError):
            pages.build(forged)

    def test_reject_modified_control(self):
        candidate = self.root / "header.zip"
        self.assertIn(b"nosniff", self.data)
        candidate.write_bytes(self.data.replace(b"nosniff", b"removed", 1))
        with self.assertRaises(ValueError):
            pages.check(self.source, candidate)

    def test_reject_unlisted(self):
        candidate = self.root / "extra.zip"
        candidate.write_bytes(self.data)
        with ZipFile(candidate, "a") as archive:
            archive.writestr("lesson.html", b"outside this review")
        with self.assertRaises(ValueError):
            pages.check(self.source, candidate)

    def test_reject_unpinned_review(self):
        changed = self.root / "other.json"
        changed.write_bytes(self.review + b" ")
        candidate = self.root / "unchanged.zip"
        candidate.write_bytes(self.data)
        with patch.object(pages, "REVIEW", changed), self.assertRaises(ValueError):
            pages.check(self.source, candidate)
