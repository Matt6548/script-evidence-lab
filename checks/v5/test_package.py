"""Packaging regressions against a fresh, unmodified #17 build."""

import subprocess
import sys
import tarfile
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from .package import ROOT, pack, sha, verified_files, verify_tar


class Packaging(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = TemporaryDirectory()
        cls.addClassCleanup(directory.cleanup)
        cls.tmp = Path(directory.name)
        cls.source = cls.tmp / "frozen.zip"
        subprocess.run(
            [sys.executable, "-m", "preview.export", cls.source],
            cwd=ROOT,
            check=True,
            capture_output=True,
        )
        cls.data = pack(cls.source)

    def test_reproducible_and_complete(self):
        self.assertEqual(pack(self.source), self.data)
        self.assertEqual(
            sha(self.data),
            "765b838b7ab3b828cd769194f85e9d31249a24ebead60e7031468e8696d2b05d",
        )
        path = self.tmp / "copy.tar"
        path.write_bytes(self.data)
        files = verify_tar(path, self.data)
        self.assertEqual(files, verified_files(self.source))
        self.assertEqual(len(files), 52)

    def test_container_gate(self):
        original = self.source.read_bytes()
        path = self.tmp / "other.zip"
        changed = bytearray(original)
        changed[10] ^= 1  # time field, payload unchanged
        for raw in [changed, original + b"trailer", original[:-1]]:
            path.write_bytes(raw)
            with self.assertRaisesRegex(ValueError, "length or SHA-256"):
                pack(path)

    def test_tar_gate(self):
        path = self.tmp / "other.tar"
        for raw in [self.data + b"trailer", self.data[:-1], b"X" + self.data[1:]]:
            path.write_bytes(raw)
            with self.assertRaisesRegex(ValueError, "length or SHA-256"):
                verify_tar(path, self.data)

    def test_reject_extra_members(self):
        path = self.tmp / "extra.tar"
        for name, kind in [
            ("index.html", tarfile.REGTYPE),
            ("private.txt", tarfile.REGTYPE),
            ("alias", tarfile.SYMTYPE),
        ]:
            path.write_bytes(self.data)
            with tarfile.open(path, "a") as out:
                info = tarfile.TarInfo(name)
                info.type = kind
                if info.issym():
                    info.linkname = "index.html"
                out.addfile(info)
            with self.assertRaises(ValueError):
                verify_tar(path, self.data)

    def test_no_overwrite(self):
        path = self.tmp / "existing.tar"
        path.write_bytes(b"preserve")
        result = subprocess.run(
            [sys.executable, "-S", "-m", "checks.v5.package", self.source, path],
            cwd=ROOT,
            capture_output=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"FileExistsError", result.stderr)
        self.assertEqual(path.read_bytes(), b"preserve")
