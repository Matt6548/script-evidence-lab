"""Independent exact-artifact gate for ASTRA #17; no extraction or dependencies."""
import argparse
import hashlib
import json
import tempfile
import unittest
import warnings
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from checks import verify_export as original

ZIP_SHA = '0555e699f9c9a117c51774ec74773de95841bb0b1bc4f40f1c4ebd14fbc0e0bb'
ZIP_BYTES = 1178970
MANIFEST_BLOB = 'f1af156b3b26ff7590feb4aa510f6be20233b153'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def blob(data):
    return hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()


def verify_exact(path, manifest, expected_zip_sha, expected_zip_bytes):
    # Read once: avoid a file replacement between hashing and validation.
    from io import BytesIO
    with path.open('rb') as stream:
        raw = stream.read(expected_zip_bytes + 1)
    if len(raw) != expected_zip_bytes or sha(raw) != expected_zip_sha:
        raise ValueError('whole archive pin mismatch')
    record = json.loads(manifest)
    if record['review'] != 'HOLD':
        raise ValueError('review status mismatch')
    entries = {**record['files'], 'manifest.json': {'bytes': len(manifest), 'sha256': sha(manifest)}}
    with ZipFile(BytesIO(raw)) as z:
        if z.comment or sorted(z.namelist()) != sorted(entries):
            raise ValueError('archive inventory or comment')
        for item in z.infolist():
            name = item.filename
            expected = entries[name]
            if (item.comment or item.extra or item.flag_bits or item.create_system != 3
                    or item.external_attr >> 16 != 0o100644
                    or item.compress_type != ZIP_DEFLATED or item.date_time != (1980, 1, 1, 0, 0, 0)
                    or name.startswith('/') or '\\' in name or '..' in name.split('/')
                    or item.file_size != expected['bytes'] or sha(z.read(item)) != expected['sha256']):
                raise ValueError('unverified member: ' + name)
    return len(record['files'])


class SyntheticArchiveTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.data = b'<p>SYNTHETIC</p>'
        self.manifest = json.dumps({'review': 'HOLD', 'files': {'index.html': {
            'bytes': len(self.data), 'sha256': sha(self.data)}}}).encode()
        self.review = self.root / 'manifest.json'
        self.review.write_bytes(self.manifest)
        old = original.REVIEW
        original.REVIEW = self.review
        self.addCleanup(setattr, original, 'REVIEW', old)
        self.clean = self.make('clean').read_bytes()

    def make(self, kind):
        path = self.root / (kind + '.zip')
        with ZipFile(path, 'w') as z:
            for name, data in [('index.html', self.data), ('manifest.json', self.manifest)]:
                i = ZipInfo(name)
                i.create_system = 3
                i.external_attr = 0o100644 << 16
                if kind == 'entry-comment': i.comment = b'SYNTHETIC_HIDDEN'
                if kind == 'entry-extra': i.extra = b'\xfe\xca\x04\x00TEST'
                if kind == 'changed-payload' and name == 'index.html': data = b'X' + data[1:]
                z.writestr(i, data, compress_type=ZIP_DEFLATED)
            if kind == 'comment': z.comment = b'SYNTHETIC_HIDDEN'
            if kind == 'extra-member': z.writestr('unexpected.txt', b'x')
            if kind == 'traversal': z.writestr('../unexpected.txt', b'x')
            if kind == 'duplicate':
                with warnings.catch_warnings():
                    warnings.simplefilter('ignore', UserWarning)
                    z.writestr('index.html', self.data)
        if kind == 'appended': path.write_bytes(path.read_bytes() + b'SYNTHETIC_HIDDEN')
        if kind == 'prefix': path.write_bytes(b'SYNTHETIC_HIDDEN' + path.read_bytes())
        return path

    def check_kind(self, kind, old_accepts):
        path = self.make(kind)
        if old_accepts:
            self.assertEqual(original.verify(path), 1)
        else:
            with self.assertRaises(ValueError): original.verify(path)
        with self.assertRaises(ValueError):
            verify_exact(path, self.manifest, sha(self.clean), len(self.clean))

    def test_clean(self):
        self.assertEqual(verify_exact(self.make('clean'), self.manifest, sha(self.clean), len(self.clean)), 1)

    def test_archive_comment(self): self.check_kind('comment', True)
    def test_entry_comment(self): self.check_kind('entry-comment', True)
    def test_entry_extra(self): self.check_kind('entry-extra', True)
    def test_appended_bytes(self): self.check_kind('appended', True)
    def test_prefixed_bytes(self): self.check_kind('prefix', True)
    def test_extra_member(self): self.check_kind('extra-member', False)
    def test_traversal(self): self.check_kind('traversal', False)
    def test_duplicate(self): self.check_kind('duplicate', False)
    def test_changed_payload(self): self.check_kind('changed-payload', False)

    def test_metadata_rejected_even_with_new_outer_pin(self):
        for kind in ('comment', 'entry-comment', 'entry-extra', 'changed-payload'):
            with self.subTest(kind=kind):
                path = self.make(kind)
                raw = path.read_bytes()
                with self.assertRaises(ValueError):
                    verify_exact(path, self.manifest, sha(raw), len(raw))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path, nargs='?')
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    if args.self_test and args.archive is None:
        unittest.main(argv=['qalqon_v5_zip'], verbosity=2)
    elif args.archive is not None and not args.self_test:
        manifest = original.REVIEW.read_bytes()
        if blob(manifest) != MANIFEST_BLOB:
            raise SystemExit('Wrong frozen manifest')
        print(verify_exact(args.archive, manifest, ZIP_SHA, ZIP_BYTES), 'payloads; exact ZIP pin PASS; release remains HOLD')
    else:
        parser.error('provide archive OR --self-test')
