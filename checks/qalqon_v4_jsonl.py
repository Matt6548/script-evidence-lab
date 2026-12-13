"""Independent transport tests for the pinned corrected VERITAS producer.
From ASTRA root after staging: python -B -m checks.qalqon_v4_jsonl
QALQON_CORE may point to a separately obtained, exact pinned core.py.
Uses only abstention or malformed fixtures, no historical corpus or inference.
"""
import hashlib
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

CORE = Path(os.environ.get('QALQON_CORE', '.veritas/core.py')).resolve()
PIN = '79621622a2fe0eac7ea7fae413f40ca653ea41632f2b35b84fcda1671757d1f6'
VALID = b'{"version":"veritas.v1","task":"parallel","lang":"xx","text":"SYNTHETIC"}'
LIMIT = 16384


class Transport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if hashlib.sha256(CORE.read_bytes()).hexdigest() != PIN:
            raise AssertionError('wrong producer pin')

    def statuses(self, payload):
        p = subprocess.run([sys.executable, '-B', str(CORE)], input=payload,
                           capture_output=True, timeout=5, check=True)
        self.assertEqual(p.stderr, b'')
        rows = [json.loads(line) for line in p.stdout.splitlines()]
        for row in rows:
            self.assertEqual(row['hypotheses'], [])
        return [row['status'] for row in rows]

    def test_exact_limit_includes_linefeed(self):
        line = VALID + b' ' * (LIMIT - len(VALID) - 1) + b'\n'
        self.assertEqual(len(line), LIMIT)
        self.assertEqual(self.statuses(line), ['insufficient_evidence'])

    def test_one_byte_over_limit(self):
        line = VALID + b' ' * (LIMIT - len(VALID)) + b'\n'
        self.assertEqual(len(line), LIMIT + 1)
        self.assertEqual(self.statuses(line), ['invalid_request'])

    def test_oversized_tail_cannot_become_request(self):
        payload = b' ' * (LIMIT + 1) * 3 + VALID + b'\n' + VALID + b'\n'
        self.assertEqual(self.statuses(payload), ['invalid_request', 'insufficient_evidence'])

    def test_oversized_unterminated_eof(self):
        self.assertEqual(self.statuses(b' ' * (LIMIT + 1) * 3), ['invalid_request'])

    def test_utf16_and_surrogate_rejected(self):
        surrogate = VALID.replace(b'SYNTHETIC', b'\\ud800')
        for raw in (VALID.decode('ascii').encode('utf-16'), surrogate, b'\xff'):
            with self.subTest(raw=raw[:16]):
                self.assertEqual(self.statuses(raw + b'\n'), ['invalid_request'])

    def test_deep_json_then_valid(self):
        bad = b'[' * 2000 + b'0' + b']' * 2000
        self.assertEqual(self.statuses(bad + b'\n' + VALID + b'\n'),
                         ['invalid_request', 'insufficient_evidence'])

    def test_no_trailing_linefeed_required(self):
        self.assertEqual(self.statuses(VALID), ['insufficient_evidence'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
