"""Regenerate deterministic, offline pilot evidence. Do not tune on these results."""
from collections import Counter
from itertools import groupby
import json
import math
import random
import sys

from core import (ROOT, SEED, API, sha, counts, read, index_hash, analyze,
                  corpus, unpack, visual)
from build import SIC, KM


def ratio(k, n):
    return round(k/n, 5) if n else None


def wilson(k, n):
    if not n:
        return None
    p, z = k/n, 1.95996398454
    half = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))
    return [max(0.0, round((p+z*z/(2*n)+sign*half)/(1+z*z/n), 5)) for sign in (-1, 1)]


def gate_records():
    """Pending review only. Hash one JSONL line without its newline."""
    for path in sorted((ROOT/'data').glob('*/*.jsonl')):
        for line in path.read_bytes().splitlines():
            x = json.loads(line)
            glyph = 'row' in x
            yield dict(schema_version=1, record_id=x['id'], source_ref=x['source'],
                       catalog_revision=KM if glyph else SIC, asset_sha256=sha(line),
                       scope='public', lineage_scope='public', rights_ref='SOURCES.md#'+path.parent.name,
                       evidence_class='historical' if glyph else 'scholarly',
                       provenance_status='source_pinned', rights_status='license_recorded',
                       review_status='pending', review_ref='pending', training_authorization=False,
                       reference_status='pending', permissions=dict(public_display=False,
                       shared_index=False, model_training=False, historical_benchmark=False))


def entropy(strings):
    pairs = sum((counts(s, 2) for s in strings), Counter())
    first = Counter()
    for pair, n in pairs.items():
        first[pair[0]] += n
    return -sum(n*math.log2(n/first[g[0]]) for g, n in sorted(pairs.items()))/pairs.total()


def order_test(rows, lang):
    strings = [x['text'] for x in rows if x['lang'] == lang]
    rng = random.Random(SEED+lang)
    h = entropy(strings)
    null = [entropy([''.join(rng.sample(s, len(s))) for s in strings]) for _ in range(199)]
    return dict(n=len(strings), bits=round(h, 5), shuffle_mean=round(sum(null)/199, 5),
                p_lower=ratio(1+sum(v <= h for v in null), 200), permutations=199)


def query(task, text, lang):
    return analyze(dict(version=API, task=task, text=text, lang=lang))


def shape_query(mask, initial=False):
    return analyze(dict(version=API, task='shape', mask=mask), initial_gate=initial)


def observation(x, task, method, ranking, labels, target, answer=None):
    relevant = [i for i, (_, k) in enumerate(ranking, 1) if labels.get(k) == target]
    best = ranking[0][1]
    return dict(id=x['id'], task=task, method=method, stratum=x.get('lang', 'kmnist'),
                target=target, top_label=labels.get(best), rank=min(relevant, default=None),
                relevant_count=len(relevant), relevant_at5=sum(i <= 5 for i in relevant),
                candidates=[[i, round(v, 8)] for v, i in ranking[:5]],
                accepted=answer['status'] == 'candidates' if answer else None,
                reason=answer.get('reason') if answer else None)


def text_trials(test):
    for x in test:
        lang, s = x['lang'], x['text']
        model = corpus(lang)
        groups = {i: y['group'] for i, y in model.rows.items()}
        majority = Counter(groups.values()).most_common(1)[0][0]
        for method, ranking in [('majority', [(1, majority)]), ('unigram', model.rank(s, (1,))),
                                ('tfidf', model.rank(s))]:
            labels = {majority: majority} if method == 'majority' else groups
            yield observation(x, 'parallel', method, ranking, labels, x['group'],
                              query('parallel', s, lang) if method == 'tfidf' else None)
        for width in (1, 2):
            start = 3 + int(sha(f"{SEED}:{x['id']}:{width}".encode()), 16) % (len(s)-width-5)
            gold = s[start:start+width]
            masked = s[:start]+'?'*width+s[start+width:]
            for method, k, both in [('frequency', 0, False), ('forward', 3, False), ('both', 3, True)]:
                ranking = model.fill(masked, k, both)
                result = observation(x, f'mask{width}', method, ranking, {i: i for _, i in ranking},
                                     gold, query('restore', masked, lang) if method == 'both' else None)
                result.update(offset=start, masked=masked, query_class='synthetic_mask',
                              char_errors=sum(a != b for a, b in zip(gold, result['top_label'], strict=True)))
                yield result


def glyph_trials():
    labels = {x['id']: x['row'] for x in read('kmnist')}
    for x in read('kmnist', 'test'):
        mask = unpack(x['bits'])
        for method, ranking in visual(mask).items():
            yield observation(x, 'shape', method, ranking, labels, x['row'],
                              shape_query(mask) if method == 'shape' else None)


def controls(test):
    rng = random.Random(SEED)
    for x in test:
        s = x['text']
        shuffled = ''.join(rng.sample(s, len(s)))
        yield ('shuffle', x['id'], query('parallel', shuffled, x['lang']))
    for lang, s in [('la', 'ABCDEFGHIKLMNOP'), ('la', 'QQQQQQQQQQ'), ('la', 'ZXQZVJXQZJ'),
                    ('la', '𒀀𒁀𒄀𒊩𒈨𒀀𒁀𒄀'), ('la', 'ПРИМЕРТЕКСТА'), ('grc', 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'),
                    ('la', 'THISISANENGLISHSENTENCE'), ('grc', 'ΑΒΓΔΕΖΗΘΙΚΛΜΝ')]:
        yield ('out_text', s, query('parallel', s, lang))
    for name, mask in [('blank', [0]*784), ('full', [1]*784),
                       ('bars', [int(i % 4 == 1) for i in range(784)]),
                       ('diagonal', [int(i % 29 == 0) for i in range(784)]),
                       ('box', [int(i % 28 in (0, 27) or i//28 in (0, 27)) for i in range(784)])]:
        yield ('initial_image', name, shape_query(mask, True))
        yield ('out_image', name, shape_query(mask))
    for i in range(20):
        mask = [int(rng.random() < .22) for _ in range(784)]
        yield ('initial_noise', i, shape_query(mask, True))
        yield ('noise', i, shape_query(mask))
    fresh = random.Random('independent-noise-batch-2')
    for i in range(100):
        density = fresh.uniform(.08, .45)
        yield ('fresh_noise', i, shape_query([int(fresh.random() < density) for _ in range(784)]))
    for r in range(4, 13):
        ring = [int(abs(math.hypot(i//28-13.5, i % 28-13.5)-r) < 1) for i in range(784)]
        yield ('fresh_ring', r, shape_query(ring))
    for folder in ('sicily', 'kmnist'):
        for x in read(folder)[:5]:
            a = shape_query(unpack(x['bits'])) if folder == 'kmnist' else query(
                'parallel', x['text'], x['lang'])
            yield ('self_'+folder, x['id'], a)


def summary(rows):
    n = len(rows)
    hits = sum(r['rank'] == 1 for r in rows)
    out = dict(n=n, hits=hits, top1=ratio(hits, n), wilson95=wilson(hits, n))
    if rows[0]['method'] != 'majority':
        out.update(mrr=ratio(sum(1/r['rank'] for r in rows if r['rank']), n),
                   hit5=ratio(sum(bool(r['relevant_at5']) for r in rows), n),
                   recall5=ratio(sum(r['relevant_at5']/r['relevant_count'] for r in rows), n))
    if 'char_errors' in rows[0]:
        out['cer'] = ratio(sum(r['char_errors'] for r in rows),
                           sum(len(r['target']) for r in rows))
    if rows[0]['accepted'] is not None:
        a = [r for r in rows if r['accepted']]
        errors = [r['id'] for r in a if r['rank'] != 1]
        out.update(answered=len(a), coverage=ratio(len(a), n), wrong=len(errors),
                   error_answered=ratio(len(errors), len(a)), false_matches=errors)
    return out


def write(name, items):
    data = ''.join(json.dumps(x, ensure_ascii=False, sort_keys=True)+'\n' for x in items)
    (ROOT/'results'/name).write_bytes(data.encode())


def paired_tests(rows):
    """Two-sided exact McNemar tests. Exploratory, without multiplicity adjustment."""
    out = []
    for task, candidate, comparator in [
        ('parallel', 'tfidf', 'unigram'), ('mask1', 'both', 'frequency'),
        ('mask1', 'both', 'forward'), ('mask2', 'both', 'frequency'),
        ('shape', 'shape', 'pixel'), ('shape', 'shape', 'gradient')
    ]:
        def hits(method):
            return {x['id'] for x in rows if x['task'] == task and x['method'] == method and x['rank'] == 1}
        a, b = hits(candidate), hits(comparator)
        wins, losses = len(a-b), len(b-a)
        n = wins+losses
        tail = sum(math.comb(n, i) for i in range(min(wins, losses)+1))
        out.append(dict(task=task, candidate=candidate, comparator=comparator, wins=wins,
                        losses=losses, p_two_sided=min(1, ratio(2*tail, 2**n))))
    return out


def run():
    test = read('sicily', 'test')
    trials = list(text_trials(test)) + list(glyph_trials())
    write('trials.jsonl', trials)
    write('gaps.jsonl', (dict(id=x['id'], evidence_class='scholarly', scored=False,
                              editorial_proposal=x['editorial_proposal'], result=query('restore', x['text'], x['lang']))
                         for x in read('sicily', 'gap')))
    comparisons = {}
    for key in ('all', 'la', 'grc'):
        rows = [r for r in trials if key in ('all', r['stratum'])]

        def label(r):
            return r['task']+'/'+r['method']
        comparisons[key] = {k: summary(list(g))
                            for k, g in groupby(sorted(rows, key=label), label)}
    control_rows = []
    by_type = {}
    for kind, i, result in controls(test):
        returned = result['status'] == 'candidates'
        correct = returned and result['hypotheses'][0]['reference_id'] == i
        by_type.setdefault(kind, Counter(n=0, returned=0, self_hit=0))
        by_type[kind].update(n=1, returned=int(returned), self_hit=int(correct))
        control_rows.append(dict(kind=kind, case=i, result=result))
    write('controls.jsonl', control_rows)
    out = dict(version=API, seed=SEED, paired=paired_tests(trials), comparisons=comparisons, controls=by_type,
               entropy={lang: order_test(test, lang) for lang in ('la', 'grc')},
               index_hashes={k: index_hash(k) for k in ('sicily', 'kmnist')})
    (ROOT/'results'/'summary.json').write_bytes((json.dumps(out, sort_keys=True, indent=2)+'\n').encode())
    for k, v in comparisons['all'].items():
        print(k, {i: j for i, j in v.items() if i != 'false_matches'})
    print(by_type, out['entropy'])


if __name__ == '__main__':
    if sys.argv[1:] == ['--gate']:
        for record in gate_records():
            print(json.dumps(record))
    else:
        run()
