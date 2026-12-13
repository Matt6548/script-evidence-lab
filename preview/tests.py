import subprocess
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth.models import User
from django.test import Client, SimpleTestCase, TestCase, override_settings

from studio.forms import Run
from studio.models import Entry, Record

from . import worker
from .protocol import CASES, canonical, digest, evidence, parse, sample

KEY = "km-r0-c11"
PATH = f"/reproduce/{KEY}/"
FORM = "application/x-www-form-urlencoded"


class Contracts(SimpleTestCase):
    def test_strict_decoder(self):
        for raw in (
            b'{"v":1,"v":1}',
            b'{"k":{"a":0,"a":2}}',
            b'{"v":1e399}',
            b'{"v":NaN}',
            b"\xff",
            b"[]" + b" " * 16384,
        ):
            with self.assertRaises(ValueError):
                parse(raw)

    def test_response_is_request_specific(self):
        body = canonical(sample(KEY)[1])
        result = CASES[KEY]["result"]
        expected = {"ticket": "run-a", "digest": digest(body), "result": result}
        for changes in (
            {"ticket": "run-b"},
            {"digest": "0" * 64},
            {"result": CASES["km-r0-c29"]["result"]},
            {"unexpected": 1},
        ):
            with self.assertRaises(ValueError):
                worker.accept(KEY, "run-a", body, canonical({**expected, **changes}))
        with self.assertRaises(ValueError):
            worker.accept(
                KEY, "run-a", canonical(sample("km-r0-c22")[1]), canonical(expected)
            )
        for changes in (
            {"training": True},
            {"scope": "public"},
            {"publish": 0},
            {"score_is_probability": True},
            {"index_sha256": ""},
            {"method": "other"},
            {"hypotheses": []},
            {"version": "veritas.v0"},
        ):
            with self.assertRaises(ValueError):
                evidence(KEY, {**result, **changes})
        changed = deepcopy(result)
        changed["hypotheses"][0]["score"] += 0.00001
        with self.assertRaises(ValueError):
            evidence(KEY, changed)

    def test_pinned_contract_and_private_import(self):
        for key, row in CASES.items():
            run = evidence(key, row["result"])
            data = canonical(run).decode()
            self.assertTrue(Run({"payload": data}).is_valid())
            self.assertFalse(Run({"payload": '{"seed":0,' + data[1:]}).is_valid())
            self.assertEqual(run["input_sha256"], digest(sample(key)[0]))
            self.assertEqual(bool(run["hypotheses"]), key != "ISic000545")

    def test_unavailable_without_valid_runtime(self):
        with (
            TemporaryDirectory() as folder,
            patch.object(worker, "RUNTIME", Path(folder)),
        ):
            (Path(folder) / "core.py").write_bytes(b"unverified")
            with self.assertRaises(worker.Unavailable):
                worker.execute(KEY)

    def test_full_queue(self):
        with (
            patch.object(worker.SLOTS, "acquire", return_value=False),
            self.assertRaises(worker.Unavailable),
        ):
            worker.execute(KEY)


@override_settings(
    ROOT_URLCONF="preview.guest",
    MIDDLEWARE=settings.GUEST_MIDDLEWARE,
    TEMPLATES=[{**settings.TEMPLATES[0], "OPTIONS": {"context_processors": []}}],
)
class Guest(SimpleTestCase):
    def test_no_private_endpoints(self):
        for url in (
            "/workspace/",
            "/login/",
            "/register/",
            "/upload/",
            "/account/",
            "/record/",
            "/language/",
            PATH,
            "/visit/en/unknown/",
            "/visit/fr/",
        ):
            self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post("/visit/en/").status_code, 405)

    def test_read_only_no_process(self):
        with patch.object(worker, "execute", side_effect=AssertionError):
            for key in CASES:
                for lang in ("en", "ru", "uz"):
                    r = self.client.get(f"/visit/{lang}/{key}/")
                    self.assertContains(r, key)
                    self.assertNotContains(r, "<form")
                    self.assertNotContains(r, "/login/")
                    self.assertContains(
                        self.client.get(f"/visit/{lang}/{key}/sources/"),
                        CASES[key]["source"],
                    )


class Local(TestCase):
    def setUp(self):
        self.a = User.objects.create_user("ownerfixture")
        self.b = User.objects.create_user("reviewfixture")
        self.client.force_login(self.a)

    def test_auth_and_fixed_inputs(self):
        self.assertEqual(Client().post(PATH).status_code, 302)
        self.assertEqual(self.client.get(PATH).status_code, 405)
        secure = Client(enforce_csrf_checks=True)
        secure.force_login(self.a)
        self.assertEqual(
            secure.post(
                PATH, "csrfmiddlewaretoken=fixture", content_type=FORM
            ).status_code,
            403,
        )
        with patch("preview.local.execute", side_effect=AssertionError):
            self.assertEqual(
                self.client.post(
                    PATH, "text=TenantCanary", content_type=FORM
                ).status_code,
                404,
            )
            self.assertEqual(
                self.client.post(PATH, {"file": "anything"}).status_code, 404
            )
            self.assertEqual(
                self.client.post(
                    "/reproduce/random/", "", content_type=FORM
                ).status_code,
                404,
            )

    def test_fail_closed(self):
        with patch("preview.local.execute", side_effect=worker.Unavailable):
            self.assertEqual(
                self.client.post(
                    PATH, "csrfmiddlewaretoken=fixture", content_type=FORM
                ).status_code,
                503,
            )
        self.assertFalse(Record.objects.exists() or Entry.objects.exists())


class LiveWorker(TestCase):
    """These tests require the staged pinned sources and Linux libseccomp."""

    def test_actual_outputs(self):
        for key in CASES:
            original, run = worker.execute(key)
            self.assertEqual(run["input_sha256"], digest(original))
            self.assertEqual(run["version"], worker.WORKER_PIN)
            self.assertEqual(run["parameters"]["index_revision"], worker.PIN)
            self.assertEqual(
                run["parameters"]["core_sha256"], worker.RUNTIME_FILES["core.py"]
            )
            self.assertEqual(
                run["parameters"]["response_sha256"],
                digest(canonical(CASES[key]["result"])),
            )
            self.assertTrue(Run({"payload": canonical(run).decode()}).is_valid())

    def test_timeout(self):
        with (
            patch.object(
                subprocess, "run", side_effect=subprocess.TimeoutExpired("test", 4)
            ),
            self.assertRaises(worker.Unavailable),
        ):
            worker.execute(KEY)

    def test_same_input_different_owners(self):
        clients = []
        for name in ("alpha_fixture", "beta_fixture"):
            c = Client()
            c.force_login(User.objects.create_user(name))
            with self.assertLogs("studio.audit", level="INFO") as logs:
                r = c.post(PATH, "csrfmiddlewaretoken=fixture", content_type=FORM)
            self.assertEqual(r.status_code, 302)
            for secret in (name, KEY, "km-r3-c01", "gradient_topology"):
                self.assertNotIn(secret, " ".join(logs.output))
            clients.append((c, r.url))
        self.assertNotEqual(clients[0][1], clients[1][1])
        for i, (c, url) in enumerate(clients):
            self.assertContains(c.get(url), "gradient_topology")
            self.assertEqual(
                c.get(url + "export/").json()["entries"][0]["data"]["parameters"][
                    "case"
                ],
                KEY,
            )
            for suffix in ("", "original/", "image/", "export/"):
                self.assertEqual(clients[1 - i][0].get(url + suffix).status_code, 404)


class SubprocessBoundary(SimpleTestCase):
    def test_only_five_canonical_payloads(self):
        from .child import decode

        ticket = "a" * 64
        for key in CASES:
            query = canonical(sample(key)[1]).decode()
            self.assertEqual(decode(canonical([ticket, query])), (ticket, query))
        for invalid in [
            '{"lang":1}',
            '{"text":[]}',
            '{"n":NaN}',
            '{"x":1,"x":1}',
            '{"task":"restore"}',
            "{}",
            None,
            8,
            True,
            ["abc"],
        ]:
            with self.assertRaises(ValueError):
                decode(canonical([ticket, invalid]))
        for invalid in (
            b"{}",
            b"\xff",
            b" " * 16385,
            canonical(["stale", query]),
            canonical([ticket, query]) + b"\n",
        ):
            with self.assertRaises(ValueError):
                decode(invalid)
