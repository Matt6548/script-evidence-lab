"""Reapply the protocol to recorded measurements without external repositories."""
from collections import Counter
import json
import math
from pathlib import Path
import random
import sys

from cohort import BM, ROOT, GROUPS, rows, save
from evaluate import ratio, wilson

POS = ('clean', 'degraded', 'same')
NEG = ('absent_clean', 'absent_degraded', 'tiles_clean', 'tiles_degraded', 'sign')
SINGLE = ('pixel', 'gradient')


def tally(outcomes, intervals=False):
    n = len(outcomes)
    a = [x for x in outcomes if x is not None]
    wrong = a.count(False)
    out = dict(n=n, answered=len(a), correct=len(a)-wrong, wrong=wrong,
               coverage=ratio(len(a), n), error=ratio(wrong, len(a)))
    if intervals:
        out.update(error95=wilson(wrong, len(a)), coverage95=wilson(len(a), n))
    return out


def sufficient(m, max_error):
    return bool(m['answered'] and m['answered']*2 >= m['n']
                and m['wrong']*100 <= max_error*m['answered'])


def paired(a, b):
    pairs = Counter(zip(a, b, strict=True))
    return dict(first_only=pairs[True, False], second_only=pairs[False, True],
                both=pairs[True, True], neither=pairs[False, False])


def admits(x):
    return x['score'] >= .8 and x['margin'] >= .04


def vote(x, method):
    p, g = x['pixel'], x['gradient']
    if method == 'dual':
        if not admits(p) or (p['best'], p['turn']) != (g['best'], g['turn']):
            return None
        method = 'gradient'
    return x[method]['best'] if admits(x[method]) else None


def bootstrap(items, method):
    rates = [sum(x[method]['best'] == k for x in items if x['object'] == k)/4 for k in BM]
    rng = random.Random(904)
    dist = sorted(sum(rng.choices(rates, k=len(BM)))/len(BM) for _ in range(2000))
    return [round(dist[i], 5) for i in (49, 1949)]


def check_visual(data):
    keys = {(k, j, obj) for k in POS+NEG[:-1] for j in range(4) for obj in BM}
    keys.update(('sign', i % 4, i) for i in range(145))
    if len(data) != len(keys) or {(x['kind'], x['fold'], x['object']) for x in data} != keys:
        raise ValueError('incomplete visual matrix')
    for x in data:
        for method in SINGLE:
            m = x[method]
            if (m['best'] not in BM or m['turn'] not in (0, 90, 180, 270)
                    or not -1.000001 <= m['score'] <= 1.000001 or not 0 <= m['margin'] <= 2.000001
                    or x['kind'].startswith('absent') and m['best'] == x['object']):
                raise ValueError('invalid measurement')


def image_stats(items, kind, full):
    stats = {}
    for method in SINGLE+('dual',):
        votes = [vote(x, method) for x in items]
        if kind in NEG:
            count = sum(v is not None for v in votes)
            stats[method] = dict(n=len(items), false=count, rate=ratio(count, len(items)))
            continue
        out = tally([v == x['object'] if v is not None else None for x, v in zip(items, votes)])
        if method in SINGLE:
            out['raw_hits'] = sum(x[method]['best'] == x['object'] for x in items)
            if full:
                out['raw_top1_cluster95'] = bootstrap(items, method)
            if kind == 'same':
                out['raw_joint_hits'] = sum(x[method]['best'] == x['object']
                                            and x[method]['turn'] == 90*x['fold'] for x in items)
        stats[method] = out
    if kind in POS:
        stats['pixel_vs_gradient'] = paired(*[[x[m]['best'] == x['object'] for x in items] for m in SINGLE])
    return stats


def visual_report(data):
    check_visual(data)
    result = {}
    for kind in POS+NEG:
        items = [x for x in data if x['kind'] == kind]
        result[kind] = image_stats(items, kind, True)
        if kind != 'sign':
            result[kind]['objects'] = {
                k: image_stats([x for x in items if x['object'] == k], kind, False) for k in BM}
    ok = (len(BM) >= 5 and all(sufficient(result[k]['dual'], 10) for k in POS[:2])
          and all(20*result[k]['dual']['false'] <= result[k]['dual']['n'] for k in NEG))
    result['screen'] = 'PASS' if ok else 'HOLD'
    return result


def supported(x):
    return x['votes'] >= 4 and 4*x['known'] >= x['total']


def agreement(x):
    return x['combined'] == x['forward'] and x['gap'] >= 1


def text_report(data):
    items = rows(ROOT/'inputs/edh.jsonl')
    for x, source in zip(data, items, strict=True):
        if (x['id'] != source['id'] or x['group'] != source['group']
                or source['text'][x['offset']] != x['letter'] or not math.isfinite(x['gap'])):
            raise ValueError('unlinked measurement')
    out = {}
    for group in ('all',)+GROUPS:
        subset = [x for x in data if group in ('all', x['group'])]
        hits = {m: [x[m] == x['group' if m in ('majority', 'unigram', 'tfidf', 'fusion')
                                else 'letter'] for x in subset]
                for m in ('majority', 'unigram', 'tfidf', 'fusion', 'frequency', 'forward', 'combined')}
        summary = {m: tally(v, True) for m, v in hits.items()}
        for name, method, gate in [('selective', 'fusion', supported), ('agreement', 'combined', agreement)]:
            summary[name] = tally([ok if gate(x) else None for x, ok in zip(subset, hits[method])], True)
        summary['shuffled'] = tally([False if supported(x['shuffle']) else None for x in subset], True)
        for a, b in [('tfidf', 'unigram'), ('fusion', 'unigram'), ('fusion', 'tfidf'), ('combined', 'forward')]:
            summary[a+'_vs_'+b] = paired(hits[a], hits[b])
        out[group] = summary
    for screen, method, raw, baselines in [('function', 'selective', 'fusion', ('unigram', 'tfidf')),
                                           ('restoration', 'agreement', 'combined', ('forward', 'frequency'))]:
        ok = all(out['all'][raw]['correct'] > out['all'][b]['correct'] for b in baselines)
        for group in GROUPS:
            m = out[group][method]
            ok &= m['n'] >= 40 and sufficient(m, 20)
            if screen == 'function':
                ok &= 10*out[group]['shuffled']['answered'] <= m['n']
        out[screen] = 'PASS' if ok else 'HOLD'
    return out


def aggregate(folder):
    return dict(visual=visual_report(rows(folder/'visual.jsonl')),
                text=text_report(rows(folder/'text.jsonl')), release='HOLD', training=False)


if __name__ == '__main__':
    folder = Path(sys.argv[1])
    summary = aggregate(folder)
    save(folder/'summary.json', summary)
    for kind in POS+NEG:
        print(kind, {k: v for k, v in summary['visual'][kind].items() if k != 'objects'})
    for g in ('all',)+GROUPS:
        print(g, {k: (v['correct'], v['answered'], v['wrong']) for k, v in summary['text'][g].items()
                  if 'correct' in v})
    print(summary['visual']['screen'], summary['text']['function'], summary['text']['restoration'])
