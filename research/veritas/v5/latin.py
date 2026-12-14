"""Score reference-only retrieval. The development command does not load test rows."""
from collections import Counter
from fractions import Fraction
import json
import random
import sys
from pathlib import Path

from collect import INPUT, GROUPS, rows, sha, save, lines
from core import Corpus, features


class Reference:
    rank = Corpus.rank

    def __init__(self, data):
        self.rows = {x['id']: x for x in data}
        counts = Counter(x['group'] for x in data)
        if (len(data) != len(self.rows) or any(x['split'] != 'reference' for x in data)
                or set(counts) != set(GROUPS) or len(set(counts.values())) != 1 or min(counts.values()) < 3):
            raise ValueError('invalid reference')
        self.df = Counter()
        for x in data:
            self.df.update(features(x['text'], (1, 2, 3, 4)).keys())

    def score(self, s):
        uni = self.rank(s, (1,))[0][1]
        nearest = self.rank(s)
        def label(i):
            return self.rows[i]['group']
        means = {g: sum([w for w, i in nearest if label(i) == g][:3])/3 for g in GROUPS}
        n = len(s)-2
        return dict(majority='funerary', unigram=label(uni), nearest=label(nearest[0][1]),
                    mean3='dedication' if means['dedication'] > means['funerary'] else 'funerary',
                    top=[i for _, i in nearest[:3]], means=means, total=n,
                    known=sum(self.df[s[i:i+3]] > 0 for i in range(n)))


def measurements(split):
    ref = Reference(rows(INPUT/'reference.jsonl'))
    for x in rows(INPUT/(split+'.jsonl')):
        s = x['text']
        shuffled = ''.join(random.Random('v5-null:'+x['id']).sample(s, len(s)))
        if x['split'] != split or x['id'] in ref.rows or shuffled == s:
            raise ValueError('invalid group or control')
        yield dict(id=x['id'], split=split, actual=x['group'], source=ref.score(s), null=ref.score(shuffled))


def nonconformity(x, g):
    m = x['means']
    return m[GROUPS[1-GROUPS.index(g)]]-m[g]


def calibrate(dev):
    if not dev or any(x['split'] != 'development' for x in dev):
        raise ValueError('development only')
    if len({x['id'] for x in dev}) != len(dev):
        raise ValueError('duplicate calibration')
    dist = {g: sorted(nonconformity(x['source'], g) for x in dev if x['actual'] == g) for g in GROUPS}
    if any(len(d) < 10 for d in dist.values()):
        raise ValueError('insufficient calibration data')
    fractions = sorted(Fraction(x['null']['known'], x['null']['total']) for x in dev)
    limit = fractions[(9*len(dev)-1)//10]
    return dict(reference_sha256=sha((INPUT/'reference.jsonl').read_bytes()),
                development_sha256=sha((INPUT/'development.jsonl').read_bytes()),
                distribution=dist, support=[limit.numerator, limit.denominator])


def decision(x, cal):
    included = []
    counts = {}
    for g in GROUPS:
        dist = cal['distribution'][g]
        count = 1+sum(a >= nonconformity(x, g) for a in dist)
        counts[g] = [count, len(dist)+1]
        if 10*count > len(dist)+1:
            included.append(g)
    singleton = included[0] if len(included) == 1 else None
    support = Fraction(x['known'], x['total']) > Fraction(*cal['support'])
    return dict(included=included, p_fractions=counts, support=support, singleton=singleton,
                selective=singleton if support else None)


def evaluate(cal):
    for x in measurements('test'):
        for k in ('source', 'null'):
            x[k].update(decision(x[k], cal))
        yield x


if __name__ == '__main__':
    mode, dest = sys.argv[1:]
    out = Path(dest)
    out.mkdir(exist_ok=True)
    if mode == 'development':
        data = list(measurements(mode))
        lines(out/'development.jsonl', data)
        save(out/'calibration.json', calibrate(data))
    elif mode == 'test':
        cal = json.loads((out/'calibration.json').read_bytes())
        if cal != calibrate(list(measurements('development'))):
            raise ValueError('unreproducible development calibration')
        lines(out/'test.jsonl', evaluate(cal))
    else:
        raise ValueError(mode)
