import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from audit import archive_check, recount
from collect import INPUT, ROOT, GROUPS, PORTRAITS, V2PHOTO, guard, rows, key
from latin import Reference, calibrate, decision, evaluate, measurements
from summarize import choose, summarize, visual_report, text_metrics
from vision import mutual, permute, register

OUT = ROOT/'results'


def read(name):
    return json.loads((OUT/name).read_bytes())


class Evidence(unittest.TestCase):
    def test_disjoint(self):
        gate = guard()
        for split, n in [('reference', 20), ('development', 10), ('test', 22)]:
            data = rows(INPUT/(split+'.jsonl'))
            self.assertEqual(len(data), 2*n)
            for g in GROUPS:
                self.assertEqual(sum(x['group'] == g for x in data), n)
            for x in data:
                self.assertEqual(x['split'], split)
                self.assertLessEqual(int(x['id'][2:]), 40000)
                self.assertEqual(x['license'], 'CC-BY-SA-4.0')
                self.assertFalse(x['training'])
                self.assertEqual(x['review'], 'pending')
                self.assertIsNone(gate.reason(x))
                gate.add(x)

    def test_split_order(self):
        seq = [x for s in ('reference', 'development', 'test') for x in rows(INPUT/(s+'.jsonl'))]
        for g in GROUPS:
            hashes = [key('v5-split', x['id']) for x in seq if x['group'] == g]
            self.assertEqual(hashes, sorted(hashes))

    def test_reference_rejects_contamination(self):
        ref = rows(INPUT/'reference.jsonl')
        for other in [ref[1:], ref+[ref[0]], rows(INPUT/'test.jsonl')]:
            with self.assertRaises(ValueError):
                Reference(other)

    def test_photo_sources(self):
        data = json.loads((INPUT/'photos.json').read_bytes())
        tags = set()
        self.assertTrue(set(PORTRAITS).issubset(data))
        for k, source in data.items():
            self.assertEqual(source['license'], 'CC-BY-NC-SA-4.0')
            n = source['count']
            indices = []
            for j in range(4):
                a = (4*j+1)*n//16
                indices.extend([a] if k == V2PHOTO else [a, a+max(2, n//25)])
            self.assertEqual(indices, [x['index'] for x in source['selected']])
            tags.update(x['sha256'] for x in source['selected'])
        self.assertEqual(len(tags), 60)

    def test_bosh_recount(self):
        r = recount()
        self.assertEqual(r, read('audit.json')['v4'])
        self.assertEqual(r['dedication']['predicted'], [2, 1])
        self.assertEqual(r['funerary']['predicted'], [116, 33])

    def test_unpinned_zip_rejected(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/'bad.zip'
            path.write_bytes(bytes(1178970))
            with self.assertRaisesRegex(ValueError, 'ZIP'):
                archive_check(path, tmp)


class Calibration(unittest.TestCase):
    def test_heldout_replay(self):
        dev = list(measurements('development'))
        self.assertEqual(dev, rows(OUT/'development.jsonl'))
        cal = calibrate(dev)
        self.assertEqual(cal, read('calibration.json'))
        self.assertEqual(list(evaluate(cal)), rows(OUT/'test.jsonl'))

    def test_reject_calibration_leakage(self):
        dev = rows(OUT/'development.jsonl')
        for batch in [dev[:-1], dev+[dev[0]], dev+rows(OUT/'test.jsonl')]:
            with self.assertRaises(ValueError):
                calibrate(batch)

    def test_tie_and_strict_boundaries(self):
        cal = dict(distribution={k: [0]*10 for k in GROUPS}, support=[1, 2])
        x = dict(means=dict(dedication=.75, funerary=.25), known=2, total=4)
        d = decision(x, cal)
        self.assertEqual(d['singleton'], 'dedication')
        self.assertIsNone(d['selective'])
        self.assertEqual(decision(dict(x, known=3), cal)['selective'], 'dedication')
        x['means']['funerary'] = .75
        self.assertEqual(decision(x, cal)['included'], list(GROUPS))
        self.assertIsNone(decision(x, cal)['singleton'])

    def test_confusion_denominators(self):
        out = text_metrics(rows(OUT/'test.jsonl'), 'selective')
        self.assertEqual(out['by_actual']['dedication']['error']['n'], 11)
        self.assertEqual(out['by_prediction']['dedication']['error']['n'], 10)
        self.assertEqual(out['by_prediction']['funerary']['error']['count'], 1)
        self.assertEqual(out['by_actual']['funerary']['error']['count'], 0)
        self.assertEqual(sum(sum(r.values()) for r in out['matrix'].values()), 44)

    def test_undefined_error(self):
        m = text_metrics(rows(OUT/'test.jsonl'), 'majority')
        self.assertIsNone(m['by_prediction']['dedication']['error']['fraction'])
        self.assertIsNone(m['by_prediction']['dedication']['error']['wilson95'])


class Registration(unittest.TestCase):
    def test_robust_outliers(self):
        a = np.array([(x, y) for x in range(0, 200, 40) for y in range(0, 200, 40)], float)
        b = a @ np.array([[1, .08], [-.02, .95]]) + [3, 9]
        b[-2:] += 500
        self.assertEqual(register(a, b, 'control'), 23)
        self.assertEqual(register(a, a*[-1, 1], 'reflection'), 0)

    def test_degenerate_pairs(self):
        a = np.ones((5, 2))
        self.assertEqual(register(a, a, 'zero'), 0)
        self.assertEqual(register(a[:2], a[:2], 'short'), 0)
        self.assertEqual(len(mutual(a, a)[0]), 0)
        self.assertEqual(len(mutual(a, a[:1])[0]), 0)

    def test_tiles(self):
        im = Image.fromarray(np.arange(320*320).reshape(320, 320).astype('uint8'))
        other = permute(im, 'demo')
        self.assertEqual(im.histogram(), other.histogram())
        self.assertNotEqual(im.tobytes(), other.tobytes())

    def test_gate_ignores_tied_winner(self):
        scores = {'b': [.9, 8, 3], 'a': [.9, 8, 6]}
        self.assertEqual(choose(scores, 'registered'), ('a', True))
        self.assertEqual(choose(scores, 'pixel'), ('a', False))
        self.assertEqual(choose(scores, 'matches'), ('a', False))

    def test_missing_trials(self):
        seq = rows(OUT/'visual.jsonl')
        for bad in (seq[1:], seq+[seq[0]]):
            with self.assertRaises(ValueError):
                visual_report(bad)

    def test_hard_gallery(self):
        seq = rows(OUT/'visual.jsonl')
        x = next(r for r in seq if r['kind'] == 'portrait')
        x['scores'][x['object']] = [1, 10, 10]
        with self.assertRaises(ValueError):
            visual_report(seq)

    def test_summary_and_tie_diagnostic(self):
        r = summarize(OUT)
        self.assertEqual(r, read('summary.json'))
        self.assertEqual(r['text']['failed'], ['funerary.coverage'])
        self.assertEqual(r['visual']['series']['registered']['unique_hits'], 0)
        self.assertEqual(r['visual']['series']['registered']['tied_leads'], 4)
        self.assertEqual([r['visual']['screen'], r['text']['screen'], r['restoration'],
                          r['release']], ['HOLD']*4)
