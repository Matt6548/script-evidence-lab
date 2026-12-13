from itertools import combinations
import json
import unittest

from build import ALPHABETS, conflicts, sha
from core import (ROOT, read, handle, topology, unpack, corpus, gallery,
                  normalize, index_hash)
from evaluate import gate_records, wilson, query, shape_query
from graph import edges


class Evidence(unittest.TestCase):
    def test_texts(self):
        rows = read('sicily')+read('sicily', 'test')+read('sicily', 'gap')
        self.assertEqual(len(rows), 122)
        self.assertEqual(len({x['id'] for x in rows}), 122)
        for x in rows:
            self.assertEqual(x['license'], 'CC-BY-4.0')
            self.assertRegex(x['xml_sha256'], r'^[0-9a-f]{64}$')
            self.assertTrue(x['source'].endswith('/'+x['id']+'.xml'))
            self.assertFalse(set(x['text'])-set(ALPHABETS[x['lang']]+'?'))
            self.assertEqual('?' in x['text'], x['split'] == 'gap')
            self.assertEqual(len(x['editorial_proposal'] or ''), x['text'].count('?'))
        for a, b in combinations(rows, 2):
            self.assertFalse(conflicts(a, b), (a['id'], b['id']))

    def test_editorial_cases(self):
        # Hand-checked against primary EpiDoc, including expansion and supplied letter.
        self.assertEqual(next(x['text'] for x in read('sicily', 'test') if x['id'] == 'ISic000023'),
                         'DIVOCLAUDIORESPPANHORMIT')
        x = next(x for x in read('sicily', 'gap') if x['id'] == 'ISic001047')
        self.assertEqual(x['text'], 'ΚΟΥΕΙΝΤΕΧ?ΗΣΤΕΚΑΙΑΜΕΜΠΤΕΧΑΙΡΕ')
        self.assertEqual(x['editorial_proposal'], 'Ρ')

    def test_masks(self):
        rows = read('kmnist')+read('kmnist', 'test')
        self.assertEqual(len(rows), 290)
        for x in rows:
            self.assertEqual(x['license'], 'CC-BY-SA-4.0')
            self.assertEqual(len(x['bits']), 196)
            self.assertEqual(sha(''.join(map(str, unpack(x['bits']))).encode()), x['mask_sha256'])
        for a, b in combinations([int(x['bits'], 16) for x in rows], 2):
            self.assertGreaterEqual((a ^ b).bit_count()/(a | b).bit_count(), .18)

    def test_disjoint(self):
        self.assertEqual(len(gallery()), 190)
        self.assertFalse(gallery().keys() & {x['id'] for x in read('kmnist', 'test')})
        refs = corpus('la').rows.keys() | corpus('grc').rows.keys()
        self.assertEqual(len(refs), 73)
        self.assertFalse(refs & {x['id'] for s in ('test', 'gap') for x in read('sicily', s)})
        self.assertLessEqual({e['subject'] for e in edges()}, refs | gallery().keys())

    def test_gate(self):
        rows = list(gate_records())
        self.assertEqual(len({x['asset_sha256'] for x in rows}), 412)
        for x in rows:
            self.assertFalse(any(x['permissions'].values()))
            self.assertFalse(x['training_authorization'])
            self.assertEqual(x['review_status'], 'pending')

    def test_pins(self):
        for line in (ROOT/'SHA256SUMS').read_text().splitlines():
            digest, path = line.split('  ')
            self.assertEqual(sha((ROOT/path).read_bytes()), digest, path)


class Methods(unittest.TestCase):
    def test_bad_payloads(self):
        for line in (b'null', b'{', b'x'*17000, b'[]', b'{"version":"veritas.v1","task":"shape","mask":[0]}',
                     b'{"version":"veritas.v1","task":"parallel","lang":"la","text":"TEST","publish":true}'):
            self.assertEqual(handle(line)['status'], 'invalid_request')

    def test_mixed_scripts(self):
        for s in ('TESTΩTEST', 'ББББББББ', 'Z'*600, 'ABC<D>EFGH', 'ABC123DEFGHI'):
            self.assertEqual(query('parallel', s, 'la')['status'], 'insufficient_evidence')
        self.assertEqual(normalize('χρηστὲ χαῖρε', 'grc'), 'ΧΡΗΣΤΕΧΑΙΡΕ')

    def test_masks_rejected(self):
        for text in ('?IXITANNIS', 'VIX?TAN?IS', 'VIX???ANNIS', 'VIXITANNIS', 'VIXITANNI?'):
            self.assertFalse(query('restore', text, 'la')['hypotheses'])

    def test_closed_scope(self):
        for s in ('foo', 'en', None):
            self.assertEqual(query('parallel', 'VIXITANNIS', s)['status'], 'insufficient_evidence')
        self.assertFalse(shape_query([0]*784)['hypotheses'])
        self.assertFalse(shape_query([1]*784)['hypotheses'])

    def test_topology(self):
        ring = [int(i % 28 in (0, 27) or i//28 in (0, 27)) for i in range(784)]
        self.assertEqual(topology(ring), (1, 1))
        self.assertEqual(topology([0]*784), (0, 0))

    def test_positive_control(self):
        for folder in ('sicily', 'kmnist'):
            x = read(folder)[0]
            response = (query('parallel', x['text'], x['lang']) if folder == 'sicily'
                        else shape_query(unpack(x['bits'])))
            self.assertEqual(response['hypotheses'][0]['reference_id'], x['id'])
            self.assertEqual(response['index_sha256'], index_hash(folder))
            self.assertFalse(response['score_is_probability'])
            self.assertFalse(response['training'] or response['publish'])

    def test_exhaustive(self):
        for width in (1, 2):
            candidates = corpus('la').fill('VIXIT'+'?'*width+'NNIS')
            self.assertEqual(len(candidates), 26**width)
            self.assertTrue(all(len(c) == width for _, c in candidates))

    def test_deterministic(self):
        a = query('restore', 'VIXITANN?SHIC', 'la')
        self.assertEqual(len(a['hypotheses']), 5)
        self.assertEqual(a, query('restore', 'VIXITANN?SHIC', 'la'))

    def test_intervals(self):
        self.assertIsNone(wilson(0, 0))
        self.assertEqual(wilson(0, 38), [0., .09181])
        self.assertEqual(wilson(50, 100), [.40383, .59617])

    def test_trials(self):
        rows = [json.loads(l) for l in (ROOT/'results/trials.jsonl').read_bytes().splitlines()]
        self.assertEqual(len(rows), 642)
        for r in rows:
            self.assertEqual(r['rank'] == 1, r['target'] == r['top_label'])
        for line in (ROOT/'results/gaps.jsonl').read_bytes().splitlines():
            self.assertFalse(json.loads(line)['scored'])


if __name__ == '__main__':
    unittest.main()
