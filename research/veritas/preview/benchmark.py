"""Execute the frozen V3 plan. No threshold fitting, network or mutable indices."""
from collections import Counter
import json
import random
from statistics import mean
from sources import ASSETS, HERE, sha, save, lines
from core import corpus
from evaluate import ratio, wilson, query
from geometry import REGIONS, ANGLES, neighbors, rank, registrations

OUT = HERE/'results'


def ranking(ids, truth):
    if not truth or not truth.issubset(ids) or len(ids) != len(set(ids)):
        raise ValueError('invalid judgment')
    pos = next(i for i, x in enumerate(ids, 1) if x in truth)
    return dict(best=ids[0], correct=pos == 1, rank=pos, hit5=pos <= 5)


def transfer(rows):
    model = corpus('la')
    labels = {i: x['group'] for i, x in model.rows.items()}
    majority = Counter(labels.values()).most_common(1)[0][0]
    for x in rows:
        s = x['text']
        gid = x['id']
        target = x['group']
        pos = 3+int(sha(('hole3:'+gid).encode()), 16) % (len(s)-6)
        mask = s[:pos]+'?'+s[pos+1:]
        shuffled = ''.join(random.Random('v3:'+gid).sample(s, len(s)))
        if shuffled == s:
            raise ValueError('unchanged shuffle')
        record = dict(id=gid, group=target, offset=pos, letter=s[pos],
                      shuffle_accepted=query('parallel', shuffled, 'la')['status'] == 'candidates',
                      majority=dict(correct=majority == target, best=majority))
        for name, orders in [('tfidf', (2, 3, 4)), ('unigram', (1,))]:
            ids = [i for _, i in model.rank(s, orders)]
            record[name] = ranking(ids, {i for i, g in labels.items() if g == target})
        for name, k, both in [('frequency', 0, False), ('forward', 3, False), ('combined', 3, True)]:
            ids = [i for _, i in model.fill(mask, k, both)]
            record[name] = ranking(ids, {s[pos]})
        for name, op, text in [('tfidf', 'parallel', s), ('combined', 'restore', mask)]:
            response = query(op, text, 'la')
            record[name]['accepted'] = response['status'] == 'candidates'
            record[name]['reason'] = response.get('reason')
        yield record


def performance(rows, independent=False):
    n = len(rows)
    hits = sum(r['correct'] for r in rows)
    result = dict(n=n, hits=hits, top1=ratio(hits, n))
    if independent:
        result['wilson95'] = wilson(hits, n)
    if 'rank' in rows[0]:
        result.update(hit5=ratio(sum(x['hit5'] for x in rows), n),
                      mrr=ratio(sum(1/x['rank'] for x in rows), n))
    if rows[0].get('accepted') is not None:
        answered = [x for x in rows if x['accepted']]
        wrong = sum(not x['correct'] for x in answered)
        result.update(answered=len(answered), coverage=ratio(len(answered), n), wrong=wrong,
                      conditional_error=ratio(wrong, len(answered)))
    return result


def text_report(trials):
    out = {}
    for group in ('all', 'funerary', 'dedication'):
        rows = [x for x in trials if group in ('all', x['group'])]
        if not rows:
            raise ValueError('absent stratum')
        summary = {}
        for method in ('majority', 'unigram', 'tfidf', 'frequency', 'forward', 'combined'):
            r = performance([x[method] for x in rows], True)
            if method in ('frequency', 'forward', 'combined'):
                r['cer_micro'] = r['cer_macro'] = ratio(r['n']-r['hits'], r['n'])
            summary[method] = r
        k = sum(x['shuffle_accepted'] for x in rows)
        summary['shuffle'] = dict(accepted=k, n=len(rows), rate=ratio(
            k, len(rows)), wilson95=wilson(k, len(rows)))
        out[group] = summary
    a = out['all']
    enough = all(out[k]['tfidf']['n'] >= 30 for k in ('funerary', 'dedication'))
    retrieval = enough and a['shuffle']['rate'] <= .1 and a['tfidf']['hits'] > max(
        a[m]['hits'] for m in ('unigram', 'majority'))
    c = a['combined']
    restoration = enough and c['coverage'] >= .5 and c['conditional_error'] <= .25 and c['hits'] > max(
        a[m]['hits'] for m in ('frequency', 'forward'))
    out.update(function_screen='PASS' if retrieval else 'HOLD',
               restoration_screen='PASS' if restoration else 'HOLD')
    return out


def stela_trials():
    for key, label, *_ in REGIONS:
        relevant = {i for i, l, *_ in REGIONS if l == label and i != key}
        for angle in ANGLES:
            for policy in ('fixed', 'search'):
                pool = neighbors(key, angle, policy == 'search')
                for method in ('pixel', 'gradient', 'context'):
                    ordered = list(rank(pool, method))
                    yield dict(query=key, angle=angle, policy=policy, method=method,
                               turn=ordered[0]['turn'], **ranking([z['id'] for z in ordered], relevant))


def stela_report(rows):
    return {f'{subset}.{policy}.{method}': performance([
        x for x in rows if x['policy'] == policy and x['method'] == method and
        ((x['angle'] == 0) == (subset == 'original'))])
        for subset in ('original', 'rotated') for policy in ('fixed', 'search')
        for method in ('pixel', 'gradient', 'context')}


def geometry_report(rows):
    def summarize(items):
        r = {m: performance([x for x in items if x['kind'] == 'paired' and x['method'] == m])
             for m in ('fixed', 'pixels', 'gradient')}
        false = [x['accepted'] for x in items if x['kind']
                 == 'permuted' and x['method'] == 'gradient']
        r['negative'] = dict(accepted=sum(false), n=len(false), rate=ratio(sum(false), len(false)))
        return r
    report = summarize(rows)
    keys = sorted({x['object'] for x in rows})
    per = [summarize([x for x in rows if x['object'] == key]) for key in keys]
    report['by_object'] = dict(zip(keys, per))
    rng = random.Random(903)
    values = sorted(mean(x['gradient']['top1']
                    for x in rng.choices(per, k=len(keys))) for _ in range(2000))
    report['cluster_interval'] = [values[49], values[1949]]
    g = report['gradient']
    ok = (g['top1'] >= .75 and g['coverage'] >= .50 and g['conditional_error']
          <= .10 and report['negative']['rate'] <= .05)
    report['screen'] = 'PASS' if ok else 'HOLD'
    return report


def run():
    OUT.mkdir(exist_ok=True)
    text = list(transfer([json.loads(l) for l in (ASSETS/'edh.jsonl').read_bytes().splitlines()]))
    stela = list(stela_trials())
    geo = list(registrations())
    for k, v in [('text', text), ('stela', stela), ('geometry', geo)]:
        lines(OUT/(k+'.jsonl'), v)
    report = dict(plan_sha256=sha((HERE/'PLAN.md').read_bytes()),
                  external=text_report(text), development=stela_report(stela),
                  geometry=geometry_report(geo), release='HOLD', review='pending')
    save(OUT/'summary.json', report)
    print(report['external']['all'])
    print(report['development'])
    print(report['geometry'])


if __name__ == '__main__':
    run()
