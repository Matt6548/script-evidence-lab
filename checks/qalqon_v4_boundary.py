"""Independent V4 checks of ASTRA's fixed-case boundary; no Django or corpus needed.
Run from repository root: python -B -m checks.qalqon_v4_boundary
Requires Pillow for the imported protocol; Linux libseccomp for the process probe.
Only existing public text fixtures are used. No new historical material is copied.
"""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from preview import child, protocol, worker

KEYS = ('ISic000503', 'ISic000545')
TICKET = 'a' * 64


def fixture(key):
    original, query = protocol.sample(key)
    body = protocol.canonical(query)
    reply = dict(ticket=TICKET, digest=protocol.digest(body),
                 result=copy.deepcopy(protocol.CASES[key]['result']))
    return original, body, reply


class FixedBoundary(unittest.TestCase):
    def test_both_text_cases_bind_exact_result(self):
        for key in KEYS:
            with self.subTest(key=key):
                original, body, reply = fixture(key)
                run = worker.accept(key, TICKET, body, protocol.canonical(reply))
                p = run['parameters']
                self.assertEqual(run['input_sha256'], protocol.digest(original))
                self.assertEqual(p['request_sha256'], protocol.digest(body))
                self.assertEqual(p['response_sha256'], protocol.digest(protocol.canonical(reply['result'])))
                self.assertEqual(p['index_revision'], worker.PIN)
                self.assertEqual(run['version'], worker.WORKER_PIN)
                self.assertEqual(p['core_sha256'], worker.RUNTIME_FILES['core.py'])
                self.assertEqual(p['review'], 'required')
                self.assertIs(p['score_is_probability'], False)

    def test_ticket_digest_binding(self):
        _, body, reply = fixture(KEYS[0])
        for changes in ({'ticket': 'b' * 64}, {'digest': '0' * 64}, {'extra': True}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                worker.accept(KEYS[0], TICKET, body, protocol.canonical({**reply, **changes}))

    def test_cross_case_request_and_response(self):
        _, a, reply = fixture(KEYS[0])
        _, b, other = fixture(KEYS[1])
        with self.assertRaises(ValueError):
            worker.accept(KEYS[0], TICKET, b, protocol.canonical(reply))
        with self.assertRaises(ValueError):
            worker.accept(KEYS[0], TICKET, a, protocol.canonical({**reply, 'result': other['result']}))

    def test_forged_science_and_policy(self):
        _, body, reply = fixture(KEYS[0])
        for changes in ({'publish': True}, {'training': True}, {'scope': 'public'},
                        {'review': 'accepted'}, {'score_is_probability': True},
                        {'index_sha256': '0' * 64}, {'method': 'fake'},
                        {'status': 'insufficient_evidence'}, {'hypotheses': []}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                result = {**reply['result'], **changes}
                worker.accept(KEYS[0], TICKET, body, protocol.canonical({**reply, 'result': result}))
        changed = copy.deepcopy(reply)
        changed['result']['hypotheses'][0]['score'] += 0.00001
        with self.assertRaises(ValueError):
            worker.accept(KEYS[0], TICKET, body, protocol.canonical(changed))

    def test_strict_response_parser(self):
        _, body, reply = fixture(KEYS[0])
        good = protocol.canonical(reply)
        for raw in (b'{"ticket":"wrong",' + good[1:], b'{"nested":{"x":1,"x":2}}',
                    b'{"v":NaN}', b'{"v":1e999}', b'\xff', good + b'{}', b' ' * 16385):
            with self.subTest(raw=raw[:48]), self.assertRaises(ValueError):
                worker.accept(KEYS[0], TICKET, body, raw)

    def test_pin_rejects_modified_bytes(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'synthetic.txt'
            path.write_bytes(b'original')
            pin = protocol.digest(b'original')
            self.assertEqual(protocol.verified(path, pin), b'original')
            path.write_bytes(b'modified')
            with self.assertRaises(ValueError):
                protocol.verified(path, pin)

    def test_child_approved_text_and_reencoded_query(self):
        for key in KEYS:
            _, body, _ = fixture(key)
            query = body.decode('ascii')
            self.assertEqual(child.decode(protocol.canonical([TICKET, query])), (TICKET, query))
            for altered in (query + ' ', json.dumps(json.loads(query)), '{}'):
                with self.subTest(key=key, altered=altered[-12:]), self.assertRaises(ValueError):
                    child.decode(protocol.canonical([TICKET, altered]))

    def test_child_rejects_malformed_envelope(self):
        _, body, _ = fixture(KEYS[0])
        query = body.decode('ascii')
        for raw in (protocol.canonical(['b', query]), protocol.canonical([TICKET, None]),
                    protocol.canonical([TICKET, query]) + b'\n', b'{}', b'\xff', b' ' * 16385):
            with self.subTest(raw=raw[:48]), self.assertRaises(ValueError):
                child.decode(raw)

    def test_real_child_resource_and_syscall_boundary(self):
        if sys.platform != 'linux':
            self.skipTest('Linux libseccomp required')
        code = r'''
import errno, json, os, resource, socket, sys
sys.path.insert(0, sys.argv[1])
import child
child.bound()
limits = {name: list(resource.getrlimit(getattr(resource, 'RLIMIT_' + name)))
          for name in ('CPU','AS','FSIZE','CORE','NOFILE')}
blocked = {}
for name, fn in [('socket', lambda: socket.socket()), ('socketpair', socket.socketpair),
                 ('exec', lambda: os.execve('/nonexistent-qalqon-v4', ['nonexistent-qalqon-v4'], {}))]:
    try:
        value = fn()
    except OSError as exc:
        blocked[name] = exc.errno
    else:
        blocked[name] = 0
        if isinstance(value, tuple):
            for item in value: item.close()
        else: value.close()
print(json.dumps({'limits': limits, 'blocked': blocked}))
'''
        p = subprocess.run([sys.executable, '-I', '-S', '-B', '-c', code,
                            str(Path(child.__file__).resolve().parent)],
                           env={}, capture_output=True, check=True, timeout=5)
        result = json.loads(p.stdout)
        self.assertEqual(result['limits'], {'CPU': [2, 2], 'AS': [201326592, 201326592],
                                           'FSIZE': [16384, 16384], 'CORE': [0, 0], 'NOFILE': [24, 24]})
        import errno
        self.assertEqual(result['blocked'], dict.fromkeys(('socket', 'socketpair', 'exec'), errno.EPERM))
        self.assertEqual(p.stderr, b'')

    def test_rejects_missing_runtime_and_releases_slot(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as folder, patch.object(worker, 'RUNTIME', Path(folder)):
            for _ in range(3):
                with self.assertRaises(worker.Unavailable):
                    worker.execute(KEYS[0])
            acquired = []
            try:
                for _ in range(2):
                    acquired.append(worker.SLOTS.acquire(blocking=False))
                self.assertEqual(acquired, [True, True])
            finally:
                for slot in acquired:
                    if slot:
                        worker.SLOTS.release()


if __name__ == '__main__':
    unittest.main(verbosity=2)
