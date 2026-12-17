import json
import unittest

import numpy as np
from PIL import Image

import transfer as t
import vision6 as v
from sources6 import GROUPS, POOL, ROOT, previous, rows

from vision import mutual, permute, register  # isort: skip


class Geographic(unittest.TestCase):
    def setUp(self):
        self.data = t.pool()

    def test_heldout(self):
        countries = {x["country"] for x in self.data}
        self.assertEqual(len(countries), 30)
        for c in countries:
            ref, dev, test = t.split(self.data, c)
            self.assertEqual({x["country"] for x in test}, {c})
            self.assertFalse({x["country"] for x in ref} & {x["country"] for x in dev})
            self.assertNotIn(c, {x["country"] for x in ref + dev})
            self.assertGreaterEqual(len(dev), 60)
            for g in GROUPS:
                self.assertGreaterEqual(sum(x["group"] == g for x in dev), 15)
                self.assertEqual(2 * sum(x["group"] == g for x in ref), len(ref))

    def test_rights(self):
        for x in self.data:
            self.assertEqual(x["license"], "CC-BY-SA-4.0")
            self.assertIn(x["id"] + ".xml", x["source"])
            self.assertEqual(x["evidence_class"], "scholarly")

    def test_null(self):
        for x in self.data:
            y = t.shuffle(x)
            self.assertCountEqual(x["text"], y["text"])
            self.assertNotEqual(x["text"], y["text"])
            self.assertEqual(t.shuffle(x), y)

    def test_features(self):
        self.assertEqual(
            t.edges("ABCDEFGH")[::2],
            ["^A", "^AB", "^ABC", "^ABCD", "^ABCDE", "^ABCDEF"],
        )
        self.assertEqual(t.edges("ABCDEFGH")[-1], "CDEFGH$")

    def test_recount(self):
        measurements = rows(ROOT / "results/text.jsonl")
        self.assertCountEqual(
            [r["id"] for r in measurements], [x["id"] for x in self.data]
        )
        for r in measurements:
            self.assertEqual(
                r["selective"], r["boundary"] if abs(r["delta"]) > r["cutoff"] else None
            )
        review = t.report(measurements)
        self.assertEqual(review, json.loads((ROOT / "results/text.json").read_bytes()))
        self.assertIn("funerary.null", review["failed"])
        self.assertEqual(review["screen"], "HOLD")


class Registration(unittest.TestCase):
    def test_sources(self):
        data = json.loads((ROOT / "photos.json").read_bytes())
        pins = json.loads((ROOT / "pins.json").read_bytes())
        used = previous()
        self.assertEqual(set(data), set(POOL))
        for name, obj in data.items():
            self.assertEqual(pins[name], obj["revision"])
            self.assertEqual(
                obj["n"],
                sum(g[2] for g in obj["groups"]) + sum(obj["skipped"].values()),
            )
            for x in obj["selected"]:
                self.assertNotIn(x["sha256"], used)
                used.add(x["sha256"])
                g = obj["groups"][int(x["role"] == "series")]
                self.assertEqual([x["time"][:10], x["camera"]], g[:2])
            for b in range(4):
                roles = [x["role"] for x in obj["selected"] if x["fold"] == b]
                self.assertCountEqual(
                    roles,
                    ["refA", "refB", "view"]
                    + (
                        ["series"]
                        if len(obj["groups"]) > 1 and obj["groups"][1][2] >= 4
                        else []
                    ),
                )

    def test_old_matcher(self):
        rng = np.random.default_rng(120)
        a = rng.random((120, 128))
        for b in [a[:1], a * 0.99, rng.random((40, 128)), np.repeat(a, 2, axis=0)]:
            np.testing.assert_array_equal(v.pairs(a, b), mutual(a, b))

    def test_consensus(self):
        a = np.random.default_rng(121).uniform(10, 300, (30, 2))
        b = a + 5
        self.assertEqual(v.consensus(a, b, "a"), (register(a, b, "a"), 30))
        self.assertEqual(v.consensus(a, b * 0.4, "b"), (0, 0))
        for q, r in [(a * 0.5, b * 0.55), (b * 0.55, a * 0.5)]:
            self.assertEqual(v.consensus(q, r, "x"), (30, 0))

    def test_degenerate(self):
        for n in (0, 2, 5):
            a = np.zeros((n, 2))
            self.assertEqual(v.consensus(a, a, "z"), (0, 0))

    def test_gate(self):
        for a, b, want in [
            (0, 0, (None, False)),
            (12, 12, (None, False)),
            (5, 0, ("a", False)),
            (6, 3, ("a", True)),
            (6, 4, ("a", False)),
        ]:
            self.assertEqual(v.decision({"a": [0, a], "b": [0, b]}, 1), want)

    def test_tiles(self):
        im = Image.frombytes("L", (320, 320), np.random.default_rng(7).bytes(320 * 320))
        tile = permute(im, "tile6:test:0")
        self.assertEqual(im.histogram(), tile.histogram())
        self.assertNotEqual(im.tobytes(), tile.tobytes())

    def test_incomplete(self):
        data = rows(ROOT / "results/vision.jsonl")
        for broken in (data[1:], data + [data[0]]):
            with self.assertRaises(ValueError):
                v.report(broken)
        data[0]["scores"].clear()
        with self.assertRaises(ValueError):
            v.report(data)

    def test_matrix(self):
        data = rows(ROOT / "results/vision.jsonl")
        self.assertEqual(
            len(data), len({(x["kind"], x["fold"], x["object"]) for x in data})
        )
        for x in data:
            self.assertEqual(set(x["scores"]), set(POOL))
            for pixel, single, multi, spread in x["scores"].values():
                self.assertTrue(-1.000001 <= pixel <= 1.000001)
                self.assertTrue(0 <= single <= multi <= 300 and 0 <= spread <= multi)
        for x in v.trials(data):
            if x["kind"] in ("absent", "hard"):
                self.assertNotIn(x["object"], x["scores"])
        self.assertEqual(
            v.report(data), json.loads((ROOT / "results/vision.json").read_bytes())
        )


class PreviewEvidence(unittest.TestCase):
    def test_retains_identity(self):
        from evidence6 import original

        self.assertEqual(
            original('<a href="en-ISic000545#abc">Title</a>'),
            '<a href="en-ISic000545.html#abc">Title</a>',
        )
        self.assertEqual(
            original(
                '<a href="https://collectionapi.metmuseum.org/public/collection/v1/objects/544320">Met (JSON)</a>'
            ),
            '<a href="https://www.metmuseum.org/art/collection/search/544320">Met</a>',
        )
        self.assertNotEqual(original("31/52"), original("31/60"))

    def test_wrong_pin(self):
        from evidence6 import audit

        with self.assertRaises(ValueError):
            audit(ROOT / "pins.json", None, None)
