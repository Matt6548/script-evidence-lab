"""Independent synthetic oracle checks; no historical validation implied."""
import unittest
from functools import lru_cache
from itertools import combinations, product
from metrics import edit_distance, retrieval_metrics, selective_metrics, character_error_rate


@lru_cache(None)
def oracle(a, b):
    if not a or not b:
        return len(a) + len(b)
    return min(1 + oracle(a[1:], b), 1 + oracle(a, b[1:]),
               (a[0] != b[0]) + oracle(a[1:], b[1:]))


class IndependentTests(unittest.TestCase):
    def test_distance_oracle(self):
        strings = [''.join(p) for n in range(5) for p in product('α𐀀', repeat=n)]
        for a, b in product(strings, repeat=2):
            self.assertEqual(edit_distance(a, b), oracle(a, b), (a, b))

    def test_retrieval_oracle(self):
        for n in range(5):
            for ranked in product('abc', repeat=n):
                unique = []
                for x in ranked:
                    if x not in unique:
                        unique.append(x)
                for j in range(1, 4):
                    for truth in combinations('abc', j):
                        for k in range(1, 5):
                            ranks = [i + 1 for i, x in enumerate(unique) if x in truth]
                            expected = {'recall_at_k': sum(i <= k for i in ranks) / len(truth),
                                        'reciprocal_rank': 1 / min(ranks) if ranks else 0}
                            self.assertEqual(retrieval_metrics(ranked, truth, k), expected)

    def test_selective_oracle(self):
        for n in range(1, 7):
            for r in product([True, False, None], repeat=n):
                answered = r.count(True) + r.count(False)
                expected = {'coverage': answered / n,
                            'error_on_answered': r.count(False) / answered if answered else None}
                self.assertEqual(selective_metrics(r), expected)

    def test_documented_raw_codepoint_semantics(self):
        self.assertEqual(character_error_rate('ά', 'α\u0301'), 2.0)

    def test_documented_unique_rank_semantics(self):
        self.assertEqual(retrieval_metrics(['x', 'x', 'a'], ['a'], 2),
                         {'recall_at_k': 1.0, 'reciprocal_rank': 0.5})
        self.assertEqual(retrieval_metrics(['x', 'a'], ['a'], 1),
                         {'recall_at_k': 0.0, 'reciprocal_rank': 0.5})


if __name__ == '__main__':
    unittest.main(verbosity=2)
