import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

import external as t
import met
import orientation as o
import preview7 as p
from common7 import ROOT, output, rate


class Latin(unittest.TestCase):
    def test_archive_pin(self):
        with self.assertRaises(ValueError):
            t.cohort(ROOT / "PLAN.md")

    def test_controls(self):
        s = "ABCDEFGHIJKLMNOPQRST"
        for k in t.NULLS:
            z = t.scramble(s, k, 42)
            self.assertEqual(Counter(s), Counter(z))
            self.assertNotEqual(s, z)
            self.assertEqual(z, t.scramble(s, k, 42))
            if k in ("prefix", "both"):
                self.assertEqual(z[:4], s[:4])
            if k in ("suffix", "both"):
                self.assertEqual(z[-4:], s[-4:])

    def test_markup(self):
        fixture = b"""<TEI><titleStmt><rs type="textType">Dedication</rs></titleStmt>
        <ref>http://creativecommons.org/licenses/by/2.0/uk/</ref>
        <div type="edition" xml:lang="la"><head>NOT INPUT</head><ab>abcdefgh<ex>zz</ex>ijklmnop</ab></div></TEI>"""
        self.assertEqual(t.parse(fixture, "fixture.xml")["text"], "ABCDEFGHIJKLMNOP")
        for tag in (b"gap", b"unclear", b"supplied", b"choice"):
            self.assertEqual(
                t.parse(fixture.replace(b"ex>", tag + b">"), "x"), "complex"
            )
        self.assertEqual(t.parse(fixture.replace(b"/by/", b"/none/"), "x"), "rights")

    def test_partitions(self):
        ref, dev = t.references()
        self.assertEqual(Counter(x["group"] for x in ref), {t.D: 150, t.F: 150})
        self.assertEqual(len({x["id"] for x in ref + dev}), 417)
        self.assertFalse(any(x["country"] == "Libyen" for x in ref + dev))

    def test_rank_ties(self):
        idx = t.Index(t.references()[0])
        ans = idx.score("ABCD" + "E" * 14 + "FGHI", "constant", 0)
        self.assertEqual(ans["rank"], 40)
        self.assertIsNone(ans["pred"]["guard"])

    def test_exact_location(self):
        data = [
            {"actual": g, "place": p, "text": "ABCDEF"}
            for p in ("A", "?", "B")
            for g in (t.D, t.F)
        ]
        pairs = t.matched(data)
        self.assertEqual(len(pairs), 2)
        self.assertTrue(all(a["place"] == b["place"] != "?" for a, b in pairs))

    def test_undefined(self):
        self.assertIsNone(rate(0, 0)[2])
        self.assertEqual(t.report([])["screen"], "HOLD")


class Photo(unittest.TestCase):
    def test_missing(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(
                met.pair(Path(folder), 544220, True), ("metadata unavailable", None)
            )

    def test_rights(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "544220").write_text(
                json.dumps({"objectID": 544220, "isPublicDomain": False})
            )
            self.assertEqual(met.pair(Path(folder), 544220, True), ("rights", None))

    def test_tie_and_margin(self):
        for a, b, want in [
            (0, 0, (None, False)),
            (6, 6, (None, False)),
            (6, 4, (1, False)),
            (6, 3, (1, True)),
            (5, 0, (1, False)),
        ]:
            self.assertEqual(o.decision({1: a, 2: b}), want)

    def test_deduplicate(self):
        points = np.tile(np.array([[0, 0], [10, 0], [0, 10]]), (2, 1))
        item = (points, np.eye(6))
        self.assertEqual(o.compare(item, item, "test"), 3)

    def test_sift_blank(self):
        for m in ("oriented", "reset"):
            pts, d = o.features(Image.new("L", (320, 320)), m)
            self.assertEqual((pts.shape, d.shape), ((0, 2), (0, 128)))

    def test_no_publish(self):
        with self.assertRaises(ValueError):
            output(ROOT / "private")

    def test_control(self):
        out = o.summarize([{"id": 1, "kind": "tiles", "scores": {1: 17, 2: 0}}])
        self.assertEqual(out["error"][:2], [1, 1])


class Preview(unittest.TestCase):
    def test_denominators(self):
        f, paired, lesson = p.expected()
        self.assertEqual((len(f), paired), (40, [(18, 27), (4, 2)]))
        self.assertEqual(lesson["d"]["answered"], 52)
        self.assertEqual(lesson["all"]["wrong"], 42)

    def test_changed_count(self):
        p.check("<b>31/52</b>", [(31, 52)], [])
        with self.assertRaises(ValueError):
            p.check("<b>31/60</b>", [(31, 52)], [])

    def test_pin(self):
        with self.assertRaises(ValueError):
            p.audit(ROOT / "PLAN.md", None)
