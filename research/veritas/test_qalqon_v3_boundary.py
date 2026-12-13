"""QALQON V3: synthetic, corpus-free tests of the worker's JSON boundary."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

from core import handle

BASE = Path(__file__).resolve().parent


class WorkerBoundary(unittest.TestCase):
    def assertInvalid(self, payload):
        result = handle(payload)
        self.assertEqual(result.get('status'), 'invalid_request')
        self.assertEqual(result.get('hypotheses'), [])

    def assertAbstains(self, payload):
        result = handle(payload)
        self.assertEqual(result.get('status'), 'insufficient_evidence')
        self.assertEqual(result.get('hypotheses'), [])
        self.assertIs(result.get('publish'), False)
        self.assertIs(result.get('training'), False)
        self.assertEqual(result.get('scope'), 'private')

    def test_invalid_json(self):
        for payload in (b'', b'{', b'[]', b'null', b'1', b'\xff'):
            with self.subTest(payload=payload):
                self.assertInvalid(payload)

    def test_bad_version_and_fields(self):
        for obj in ({'version': 'veritas.v2', 'task': 'shape'},
                    {'version': 'veritas.v1', 'task': 'unknown'},
                    {'version': 'veritas.v1', 'task': 'shape', 'mask': [], 'publish': True},
                    {'version': 'veritas.v1', 'task': 'shape'}):
            with self.subTest(obj=obj):
                self.assertInvalid(json.dumps(obj))

    def test_bad_masks(self):
        for mask in ([], [0] * 783, [0] * 785, [True] * 784, [0.0] * 784, [2] * 784, '0' * 784):
            with self.subTest(type=type(mask).__name__, length=len(mask)):
                self.assertInvalid(json.dumps(dict(version='veritas.v1', task='shape', mask=mask)))

    def test_empty_and_full_ink_abstain(self):
        for value in (0, 1):
            self.assertAbstains(json.dumps(dict(version='veritas.v1', task='shape', mask=[value] * 784)))

    def test_unsupported_language_abstains(self):
        self.assertAbstains(b'{"version":"veritas.v1","task":"parallel","lang":"xx","text":"SYNTHETIC"}')

    def test_line_size(self):
        self.assertInvalid(b' ' * 16385)

    def test_worker_process_recovers_after_invalid_line(self):
        valid = b'{"version":"veritas.v1","task":"parallel","lang":"xx","text":"SYNTHETIC"}'
        p = subprocess.run([sys.executable, '-B', str(BASE / 'core.py')],
                           input=b'{\n' + valid + b'\n', capture_output=True,
                           timeout=5, check=True)
        lines = p.stdout.splitlines()
        self.assertEqual(len(lines), 2)
        self.assertEqual(json.loads(lines[0])['status'], 'invalid_request')
        self.assertEqual(json.loads(lines[1])['status'], 'insufficient_evidence')
        self.assertEqual(p.stderr, b'')

    # These requirements are explicit in BOSH #8/#9. Do not relax the assertions.
    def test_duplicate_version_rejected(self):
        self.assertInvalid(b'{"version":"invalid","version":"veritas.v1","task":"parallel","lang":"xx","text":"SYNTHETIC"}')

    def test_duplicate_task_rejected(self):
        self.assertInvalid(b'{"version":"veritas.v1","task":"shape","task":"parallel","lang":"xx","text":"SYNTHETIC"}')

    def test_duplicate_lang_rejected(self):
        self.assertInvalid(b'{"version":"veritas.v1","task":"parallel","lang":"la","lang":"xx","text":"SYNTHETIC"}')

    def test_nonfinite_json_rejected(self):
        for token in (b'NaN', b'Infinity', b'-Infinity'):
            with self.subTest(token=token):
                self.assertInvalid(b'{"version":"veritas.v1","task":"parallel","lang":"xx","text":' + token + b'}')

    def test_language_type_rejected(self):
        for lang in (None, False, [], {}, 5):
            with self.subTest(lang=lang):
                self.assertInvalid(json.dumps(dict(version='veritas.v1', task='parallel', lang=lang, text='SYNTHETIC')))

    def test_text_type_rejected_even_if_language_unsupported(self):
        for text in (None, False, [], {}, 5):
            with self.subTest(text=text):
                self.assertInvalid(json.dumps(dict(version='veritas.v1', task='parallel', lang='xx', text=text)))


if __name__ == '__main__':
    unittest.main(verbosity=2)
