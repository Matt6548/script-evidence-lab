import json
import unittest

from cohort import ROOT, BM, Guard, exposures, rows
from core import corpus
from diagnostics import audit
from measure import latin, INPUT
from projection import project
from report import (aggregate, check_visual, vote, sufficient, supported, agreement,
                    tally, visual_report, text_report)

OUT = ROOT/'results'


class Cohorts(unittest.TestCase):
    def test_separation(self):
        guard = Guard()
        data = rows(INPUT/'edh.jsonl')
        self.assertEqual(len(data), 195)
        for x in data:
            self.assertGreater(int(x['id'][2:]), 40000)
            self.assertIsNone(guard.reason(x))
            self.assertFalse(x['training'])
            self.assertEqual(x['license'], 'CC-BY-SA-4.0')
            guard.add(x)
            self.assertEqual(guard.reason(x), 'identifier')
            self.assertEqual(guard.reason(dict(x, id='new', tm='new')), 'place')
            self.assertEqual(guard.reason(dict(x, id='new', tm='new', place='new')), 'similarity')

    def test_photo_inventory(self):
        items = json.loads((INPUT/'photos.json').read_bytes())['museum']
        self.assertEqual(set(items), set(BM))
        digests = set()
        for k, x in items.items():
            self.assertTrue(x['source'].endswith(BM[k]))
            self.assertEqual(x['license'], 'CC-BY-NC-SA-4.0')
            self.assertEqual([p['index'] for p in x['photos']], list(exposures(x['n'])))
            digests.update(p['sha256'] for p in x['photos'])
        self.assertEqual(len(digests), 56)
        with self.assertRaises(ValueError):
            list(exposures(7))

    def test_matrix(self):
        data = rows(OUT/'visual.jsonl')
        check_visual(data)
        for bad in (data[:-1], data[:-1]+data[:1]):
            with self.assertRaises(ValueError):
                check_visual(bad)
        x = next(r for r in data if r['kind']=='absent_clean')
        x['pixel']['best'] = x['object']
        with self.assertRaises(ValueError):
            check_visual(data)

    def test_reference_votes(self):
        labels = {k: v['group'] for k, v in corpus('la').rows.items()}
        self.assertEqual(len(labels), 34)
        for x in rows(OUT/'text.jsonl'):
            self.assertEqual(len(set(x['top'])), 5)
            self.assertEqual(sum(labels[k]==x['fusion'] for k in x['top']), x['votes'])
            self.assertGreaterEqual(x['votes'], 3)

    def test_text_reproduction(self):
        self.assertEqual(list(latin(rows(INPUT/'edh.jsonl'))), rows(OUT/'text.jsonl'))


class Screens(unittest.TestCase):
    def test_dual_boundary(self):
        p = dict(score=.8, margin=.04, turn=0, best='a')
        for diff in [dict(turn=90), dict(best='b'), dict(score=.799999999), dict(margin=.039999999), {}]:
            q = dict(p, **diff)
            for a, b in ((p, q), (q, p)):
                self.assertEqual(vote(dict(pixel=a, gradient=b), 'dual'), None if diff else 'a')

    def test_text_boundary(self):
        self.assertTrue(supported(dict(known=3, total=12, votes=4)))
        self.assertFalse(supported(dict(known=3, total=13, votes=5)))
        self.assertFalse(supported(dict(known=3, total=12, votes=3)))
        self.assertTrue(agreement(dict(combined='A', forward='A', gap=1)))
        self.assertFalse(agreement(dict(combined='A', forward='B', gap=3)))
        self.assertFalse(agreement(dict(combined='A', forward='A', gap=.999999)))

    def test_abstain(self):
        empty = tally([None]*20)
        self.assertIsNone(empty['error'])
        self.assertFalse(sufficient(empty, 10))
        self.assertTrue(sufficient(tally([True]*9+[False]+[None]*10), 10))
        self.assertFalse(sufficient(tally([True]*9+[False]+[None]*11), 10))
        self.assertFalse(sufficient(tally([True]*8+[False]*2), 10))

    def test_positive_and_negative_switch(self):
        data = rows(OUT/'visual.jsonl')
        for x in data:
            for m in ('pixel','gradient'):
                good = x['kind'] in ('clean','degraded','same')
                x[m].update(score=.9 if good else .5, margin=.1, turn=0)
                if good:
                    x[m]['best'] = x['object']
        self.assertEqual(visual_report(data)['screen'], 'PASS')
        for x in [x for x in data if x['kind']=='tiles_clean'][:2]:
            x['pixel']['score'] = .9
            x['gradient'] = x['pixel'].copy()
        self.assertEqual(visual_report(data)['screen'], 'HOLD')

    def test_text_switch(self):
        data = rows(OUT/'text.jsonl')
        for x in data:
            x.update(fusion=x['group'], votes=5, known=x['total'], combined=x['letter'],
                     forward=x['letter'], gap=2)
            x['shuffle']['votes'] = 3
        data[0]['forward'] = '!'
        self.assertEqual(text_report(data)['function'], 'PASS')
        self.assertEqual(text_report(data)['restoration'], 'PASS')
        for x in data:
            if x['group']=='dedication':
                x.update(gap=0, votes=3)
        self.assertEqual(text_report(data)['function'], 'HOLD')
        self.assertEqual(text_report(data)['restoration'], 'HOLD')
        with self.assertRaises(ValueError):
            text_report(data[1:])

    def test_replay(self):
        summary = aggregate(OUT)
        self.assertEqual(summary, json.loads((OUT/'summary.json').read_bytes()))
        self.assertEqual(json.loads(json.dumps(audit())), json.loads((OUT/'diagnostics.json').read_bytes()))
        self.assertEqual([summary['visual']['screen'], summary['text']['function'],
                          summary['text']['restoration'], summary['release']], ['HOLD']*4)

    def test_projection(self):
        raw = (OUT/'summary.json').read_bytes()
        projected = project(raw)
        self.assertEqual(projected, json.loads((ROOT/'aggregate.json').read_bytes()))
        for fragment in ('HD0', 'ISic', 'https:', 'object', 'letter', 'best', 'ticket', 'xml'):
            self.assertNotIn(fragment, json.dumps(projected))
        with self.assertRaises(ValueError):
            project(raw+b' ')
