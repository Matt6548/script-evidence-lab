"""Fixed aggregate handoff for ASTRA review. Never pass through arbitrary fields."""
import json
from cohort import ROOT, sha, save, GROUPS
from report import SINGLE, POS, NEG

PIN = '77fb1353aa18879412132b611e4ab3f6546dba410b57e9c4e7b6595bc1ea2f31'


def project(raw):
    if sha(raw) != PIN:
        raise ValueError('unreviewed revision')
    s = json.loads(raw)
    t, v = s['text'], s['visual']
    out = dict(schema='veritas.v4.aggregate.1', release='HOLD', training=False,
               scope='internal review only', visual={}, text={}, summary_sha256=PIN,
               screens=[v['screen'], t['function'], t['restoration']])
    for k in POS+NEG:
        out['visual'][k] = {}
        for method in SINGLE+('dual',):
            m = v[k][method]
            fields = ('n', 'false') if k in NEG else ('n', 'answered', 'correct', 'wrong', 'raw_hits')
            out['visual'][k][method] = {f: m[f] for f in fields if f in m}
    for g in ('all',)+GROUPS:
        out['text'][g] = {
            name: {f: t[g][name][f] for f in ('n', 'correct', 'wrong', 'answered')}
            for name in ('majority', 'unigram', 'tfidf', 'fusion', 'selective', 'shuffled',
                         'frequency', 'forward', 'combined', 'agreement')}
    return out


if __name__ == '__main__':
    save(ROOT/'aggregate.json', project((ROOT/'results/summary.json').read_bytes()))
