"""Dependency-free evaluation helpers; self-tests use synthetic data only."""

import unittest


def retrieval_metrics(ranked, relevant, k):
    """Single-query recall@k and reciprocal rank, using unique object IDs."""
    if not isinstance(k, int) or isinstance(k, bool) or k < 1:
        raise ValueError('k must be a positive integer')
    truth = set(relevant)
    if not truth:
        raise ValueError('at least one relevant object is required')
    ranked = list(dict.fromkeys(ranked))
    hits = len(set(ranked[:k]) & truth)
    rr = next((1 / i for i, item in enumerate(ranked, 1) if item in truth), 0.0)
    return {'recall_at_k': hits / len(truth), 'reciprocal_rank': rr}


def edit_distance(reference, prediction):
    """Levenshtein distance over Unicode code points (no implicit normalization)."""
    prev = list(range(len(prediction) + 1))
    for i, a in enumerate(reference, 1):
        curr = [i]
        for j, b in enumerate(prediction, 1):
            curr.append(min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + (a != b)))
        prev = curr
    return prev[-1]


def character_error_rate(reference, prediction):
    """Character error rate; insertions may make it greater than one."""
    if not reference:
        raise ValueError('reference must be nonempty')
    return edit_distance(reference, prediction) / len(reference)


def selective_metrics(results):
    """True/False: correct/incorrect answer; None: abstention."""
    results = list(results)
    if not results or any(x is not True and x is not False and x is not None for x in results):
        raise ValueError('expected nonempty sequence of True, False or None')
    answered = sum(x is not None for x in results)
    wrong = sum(x is False for x in results)
    return {'coverage': answered / len(results),
            'error_on_answered': wrong / answered if answered else None}


class SyntheticTests(unittest.TestCase):
    def test_retrieval(self):
        self.assertEqual(retrieval_metrics(['b', 'a', 'c'], ['a', 'c'], 2),
                         {'recall_at_k': 0.5, 'reciprocal_rank': 0.5})

    def test_duplicates(self):
        self.assertEqual(retrieval_metrics(['a', 'a', 'b'], ['a', 'b'], 2)['recall_at_k'], 1)

    def test_retrieval_no_hit(self):
        self.assertEqual(retrieval_metrics(['x'], ['a'], 3),
                         {'recall_at_k': 0, 'reciprocal_rank': 0})

    def test_invalid_retrieval(self):
        with self.assertRaises(ValueError):
            retrieval_metrics(['a'], [], 1)
        with self.assertRaises(ValueError):
            retrieval_metrics(['a'], ['a'], 0)

    def test_character_error(self):
        self.assertEqual(character_error_rate('ABC', 'AXC'), 1 / 3)
        self.assertEqual(character_error_rate('ABC', ''), 1)
        self.assertEqual(character_error_rate('A', 'AAAA'), 3)

    def test_unicode(self):
        self.assertEqual(edit_distance('αβγ', 'αδγ'), 1)

    def test_invalid_reference(self):
        with self.assertRaises(ValueError):
            character_error_rate('', 'X')

    def test_selective(self):
        self.assertEqual(selective_metrics([True, None, False, None]),
                         {'coverage': 0.5, 'error_on_answered': 0.5})

    def test_all_abstain(self):
        self.assertEqual(selective_metrics([None, None]),
                         {'coverage': 0, 'error_on_answered': None})

    def test_invalid_selective(self):
        with self.assertRaises(ValueError):
            selective_metrics([])
        with self.assertRaises(ValueError):
            selective_metrics([1])


if __name__ == '__main__':
    unittest.main(verbosity=2)
