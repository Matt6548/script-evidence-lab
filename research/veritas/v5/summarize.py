"""Recount all recorded rows with explicit denominators. No fit or selection."""
from collections import Counter
from pathlib import Path
import json
import sys

from collect import INPUT, V1PHOTO, V2PHOTO, GROUPS, PORTRAITS, rows, save
from evaluate import wilson, ratio
from latin import calibrate, decision

TEXT = ('majority', 'unigram', 'nearest', 'mean3', 'singleton', 'selective')
METHODS = ('pixel', 'matches', 'registered')
POS = ('affine', 'illumination', 'both', 'other', 'series')
NEG = ('portrait', 'tiles')


def rate(k, n):
    return dict(count=k, n=n, fraction=ratio(k, n), wilson95=wilson(k, n))


def text_metrics(records, method):
    table, actual, predicted = {}, {}, {}
    answers = sum(r['source'][method] is not None for r in records)
    for g in GROUPS:
        subset = [r for r in records if r['actual'] == g]
        counts = Counter(r['source'][method] for r in subset)
        table[g] = {k: counts[k] for k in GROUPS}
        table[g]['abstained'] = counts[None]
        n = len(subset)
        a = n-counts[None]
        actual[g] = dict(coverage=rate(a, n), error=rate(a-counts[g], a),
                         null=rate(sum(r['null'][method] is not None for r in subset), n))
        p = sum(r['source'][method] == g for r in records)
        predicted[g] = dict(share=rate(p, answers), error=rate(p-counts[g], p))
    correct = sum(table[g][g] for g in GROUPS)
    return dict(matrix=table, by_actual=actual, by_prediction=predicted, n=len(records),
                answers=answers, correct=correct, wrong=answers-correct,
                shuffle=sum(actual[g]['null']['count'] for g in GROUPS))


def text_report(data, dev, cal):
    if cal != calibrate(dev):
        raise ValueError('calibration changed')
    for row, source in zip(data, rows(INPUT/'test.jsonl'), strict=True):
        if (row['id'], row['actual'], row['split']) != (source['id'], source['group'], 'test'):
            raise ValueError('unlinked trial')
        for part in ('source', 'null'):
            score = row[part]
            if any(score[key] != value for key, value in decision(score, cal).items()):
                raise ValueError('invalid selective decision')
            if any(score[m] not in GROUPS for m in TEXT[:4]):
                raise ValueError('invalid raw label')
    report = {m: text_metrics(data, m) for m in TEXT}
    failures = []
    if report['mean3']['correct'] <= max(report[m]['correct'] for m in ('unigram', 'majority')):
        failures.append('raw_baselines')
    for g in GROUPS:
        a = report['selective']['by_actual'][g]
        p = report['selective']['by_prediction'][g]
        if a['coverage']['n'] < 20 or len(cal['distribution'][g]) < 10:
            failures.append(g+'.size')
        for name, value, factor, upper in [('coverage', a['coverage'], 2, False),
                                            ('actual_error', a['error'], 5, True),
                                            ('predicted_error', p['error'], 5, True),
                                            ('predicted_share', p['share'], 5, False),
                                            ('shuffle', a['null'], 10, True)]:
            lhs = value['count']*factor
            if not value['n'] or (lhs > value['n'] if upper else lhs < value['n']):
                failures.append(g+'.'+name)
    report.update(screen='HOLD' if failures else 'PASS', failed=failures)
    return report


def choose(scores, method):
    i = METHODS.index(method)
    rank = sorted(scores, key=lambda k: (-scores[k][i], k))
    first, second = (scores[k][i] for k in rank[:2])
    minimum, margin = ((.8, .04) if i == 0 else (6, 3))
    return rank[0], first >= minimum and first-second >= margin


def check_matrix(data):
    objs = set(json.loads((INPUT/'photos.json').read_bytes()))-{V2PHOTO}
    keys = {(obj, j, k) for obj in objs for j in range(4) for k in POS+NEG
            if (k != 'portrait' or obj in PORTRAITS) and (k != 'series' or obj == V1PHOTO)}
    for row in data:
        obj = row['object']
        key = (obj, row['fold'], row['kind'])
        if key not in keys:
            raise ValueError('extra trial')
        keys.remove(key)
        expected = set(PORTRAITS)-{obj} if row['kind'] == 'portrait' else objs
        if set(row['scores']) != expected:
            raise ValueError('wrong gallery')
        for pix, raw, reg in row['scores'].values():
            if not (-1.000001 <= pix <= 1.000001 and type(raw) == type(reg) == int and 0 <= reg <= raw <= 300):
                raise ValueError('invalid scores')
    if keys:
        raise ValueError('missing trial')


def visual_counts(data, method, negative):
    out = dict(n=len(data), answered=0, tied_leads=0)
    if not negative:
        out.update(raw_hits=0, unique_hits=0, wrong=0)
    for r in data:
        best, yes = choose(r['scores'], method)
        vals = sorted(row[METHODS.index(method)] for row in r['scores'].values())
        tied = vals[-1] == vals[-2]
        out['tied_leads'] += int(tied)
        out['answered'] += int(yes)
        if not negative:
            out['unique_hits'] += int(not tied and r['object'] == best)
            out['raw_hits'] += int(r['object'] == best)
            out['wrong'] += int(yes and r['object'] != best)
    return out


def visual_report(data):
    check_matrix(data)
    report, failures = {}, []
    for k in POS+NEG:
        subset = [r for r in data if r['kind'] == k]
        objects = sorted({r['object'] for r in subset})
        def stats(items):
            return {m: visual_counts(items, m, k in NEG) for m in METHODS}
        report[k] = stats(subset)
        report[k]['objects'] = {obj: stats([r for r in subset if r['object'] == obj]) for obj in objects}
        v = report[k]['registered']
        if len(objects) < {'series': 3, 'portrait': 4}.get(k, 5):
            failures.append(k+'.groups')
        if k in POS:
            if v['answered']*2 < v['n']:
                failures.append(k+'.coverage')
            if not v['answered'] or v['wrong']*10 > v['answered']:
                failures.append(k+'.error')
        elif 20*v['answered'] > v['n']:
            failures.append(k+'.false_admissions')
    report.update(screen='HOLD' if failures else 'PASS', failed=failures)
    return report


def summarize(folder):
    t = text_report(rows(folder/'test.jsonl'), rows(folder/'development.jsonl'),
                    json.loads((folder/'calibration.json').read_bytes()))
    v = visual_report(rows(folder/'visual.jsonl'))
    return dict(text=t, visual=v, restoration='HOLD', release='HOLD', training=False)


if __name__ == '__main__':
    folder = Path(sys.argv[1])
    s = summarize(folder)
    save(folder/'summary.json', s)
    for m in TEXT:
        r = s['text'][m]
        print(m, r['correct'], r['answers'], r['matrix'], 'negative', r['shuffle'])
    for k in POS+NEG:
        print(k, [s['visual'][k][m] for m in METHODS])
    for k in ('text', 'visual'):
        print(k, s[k]['screen'], s[k]['failed'])
