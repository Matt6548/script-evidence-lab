from io import BytesIO, StringIO
import json
import unittest
from sources import HERE, ASSETS, sha, collision
from core import read, handle, serve, index_hash, corpus
from build import grams
from geometry import REGIONS, MUSEUM, tiles, region, shuffle_tiles, neighbors, rank
from benchmark import ranking, text_report, geometry_report
from handoff import adapt, fixed_case, PIN


def rows(file):
    return [json.loads(l) for l in file.read_bytes().splitlines()]


class Inputs(unittest.TestCase):
    def test_external_groups(self):
        dataset = rows(ASSETS/'edh.jsonl')
        for field in ('id', 'tm', 'place', 'xml_sha256'):
            self.assertEqual(len(set(x[field] for x in dataset)), 120)
        self.assertEqual(sum(x['group'] == 'funerary' for x in dataset), 60)
        for x in dataset:
            self.assertEqual(x['license'], 'CC-BY-SA-4.0')
            self.assertTrue(x['source'].endswith('/'+x['id']+'.xml'))
            self.assertFalse(x['training'])
            self.assertRegex(x['text'], r'^[A-Z]{12,200}$')

    def test_no_overlap(self):
        old = sum((read('sicily', s) for s in ('index', 'test', 'gap')), [])
        prior = [(x['text'], grams(x['text'], 3)) for x in old]
        for x in rows(ASSETS/'edh.jsonl'):
            self.assertNotIn(x['tm'], [y['ids'].get('TM') for y in old])
            self.assertFalse(collision(x['text'], prior))
            prior.append((x['text'], grams(x['text'], 3)))
        self.assertEqual(len(corpus('la').rows), 34)

    def test_crops(self):
        self.assertEqual(len(tiles()), 28)
        self.assertEqual({x['objectID'] for x in MUSEUM}, {322006, 322595, 324407, 327384, 544320})
        for x in MUSEUM:
            self.assertTrue(x['isPublicDomain'])
            self.assertEqual(x['license'], 'CC0-1.0')
            self.assertFalse(x['training'])
        for k, _, x, y, w, h in REGIONS:
            self.assertEqual(region(k).size, (w, h))

    def test_control_pairs(self):
        for k, im in tiles().items():
            if im.width == 128:
                output = shuffle_tiles(im, k)
                self.assertEqual(im.histogram(), output.histogram())
                self.assertNotEqual(im.tobytes(), output.tobytes())

    def test_manifest(self):
        for line in (HERE/'SHA256SUMS').read_text().splitlines():
            digest, path = line.split('  ')
            self.assertEqual(sha((HERE/path).read_bytes()), digest, path)


class Methods(unittest.TestCase):
    def test_unique(self):
        for k, *_ in REGIONS:
            result = list(rank(neighbors(k, 0, True), 'context'))
            self.assertEqual(len(set(x['id'] for x in result)), 11)
            self.assertNotIn(k, [x['id'] for x in result])
            self.assertEqual(len(result), 11)

    def test_ties(self):
        a = [dict(id='b', turn=90, context=1), dict(
            id='a', turn=90, context=1), dict(id='a', turn=0, context=1)]
        self.assertEqual(list(rank(a, 'context')), [a[2], a[0]])

    def test_judgments(self):
        for ids, truth in [(['x', 'x'], {'x'}), (['x'], set()), (['x'], {'y'})]:
            with self.assertRaises(ValueError):
                ranking(ids, truth)

    def test_counters(self):
        data = json.loads((HERE/'results/summary.json').read_bytes())
        t = rows(HERE/'results/text.jsonl')
        g = rows(HERE/'results/geometry.jsonl')
        self.assertEqual(len(t), 120)
        self.assertEqual(len(g), 384)
        self.assertEqual(len(rows(HERE/'results/stela.jsonl')), 288)
        self.assertEqual(text_report(t), data['external'])
        self.assertEqual(json.loads(json.dumps(geometry_report(g))), data['geometry'])
        self.assertEqual(data['release'], 'HOLD')

    def test_oversize_and_recovery(self):
        q = b'{"version":"veritas.v1","task":"parallel","lang":"xx","text":"ABCDE"}'
        stream = BytesIO(b' '*100000+q+b'\n'+q+b'\n')
        out = StringIO()
        serve(stream, out)
        self.assertEqual([json.loads(x)['status'] for x in out.getvalue().splitlines()],
                         ['invalid_request', 'insufficient_evidence'])

    def test_ambiguous_data(self):
        for wire in [b'{"version":"x","version":"veritas.v1"}', b'{"x":NaN}',
                     b'{"x":1e400}', b'{}\xff', b'['*4000+b']'*4000]:
            self.assertEqual(handle(wire)['status'], 'invalid_request')

    def test_binding(self):
        original = b'VIXITANNIS'
        wire = b'{"version":"veritas.v1","task":"parallel","lang":"la","text":"VIXITANNIS"}'
        ok = adapt(wire, original, sha(original))
        self.assertEqual(ok['parameters']['index_sha256'], index_hash('sicily'))
        self.assertFalse(ok['parameters']['publish'])
        self.assertNotIn('VIXITANNIS', json.dumps(ok))
        for q, b, h in [(wire, b'XX', sha(original)), (wire, b'XX', sha(b'XX')),
                        (wire.replace(b'"la"', b'"la","lang":"la"'), original, sha(original))]:
            with self.assertRaises(ValueError):
                adapt(q, b, h)

    def test_fixed(self):
        x = fixed_case()
        self.assertEqual(x, json.loads((HERE/'results/met-544320.json').read_bytes()))
        self.assertEqual(x['input_sha256'], PIN)
        self.assertLess(len(json.dumps(x)), 24000)
        self.assertFalse(x['parameters']['score_is_probability'])
        self.assertEqual(len(x['parameters']['candidates']), 11)


if __name__ == '__main__':
    unittest.main()
