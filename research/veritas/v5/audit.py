"""Cross-check BOSH #18 raw counts and the exact ASTRA archive, no extraction."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from collect import V4, INPUT, GROUPS, rows, save, git

ARCHIVE = '0555e699f9c9a117c51774ec74773de95841bb0b1bc4f40f1c4ebd14fbc0e0bb'
ASTRA = '93f510cb353f2b9f587fcd5c2fa31d16bbb98e3a'
PARENT = '4d6c5acc0b2eb74957dc32f83139112df241a963'


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def recount():
    raw = V4/'results'
    for f, oid in [('text', '25268cd19e2a12f53f23e8d9971fa1e280c861da'),
                   ('visual', 'c7cc7081dd210f42fb0df2a04919b46cb7e37a02')]:
        require(git(raw, 'hash-object', f+'.jsonl').decode().strip() == oid, f)
    t, v = rows(raw/'text.jsonl'), rows(raw/'visual.jsonl')
    require(len(t) == len(set(x['id'] for x in t)) == 195 and len(v) == 341, 'inventory')
    def accepted(x):
        return x['votes'] >= 4 and x['total'] > 0 and 4*x['known'] >= x['total']
    def single(x):
        return x['score'] >= .8 and x['margin'] >= .04
    def dual(x):
        p, g = x['pixel'], x['gradient']
        return single(p) and single(g) and (p['best'], p['turn']) == (g['best'], g['turn'])
    out = {}
    for g in GROUPS:
        src = [x for x in t if x['group'] == g]
        actual = [x for x in src if accepted(x)]
        pred = [x for x in t if accepted(x) and x['fusion'] == g]
        rest = [x for x in src if x['combined'] == x['forward'] and x['gap'] >= 1]
        out[g] = dict(n=len(src), actual=[len(actual), sum(x['fusion'] != g for x in actual)],
                      predicted=[len(pred), sum(x['group'] != g for x in pred)],
                      shuffles=sum(accepted(x['shuffle']) for x in src),
                      restoration=[len(rest), sum(x['letter'] != x['combined'] for x in rest)])
    out['hits'] = [sum(x[m] == x[y] for x in t) for y, models in [
        ('group', ('majority', 'unigram', 'tfidf', 'fusion')),
        ('letter', ('frequency', 'forward', 'combined'))] for m in models]
    neg = [x for x in v if x['kind'] not in ('clean', 'degraded', 'same')]
    out['negative'] = [len(neg), sum(dual(x) for x in neg),
                       sum(single(x['pixel']) for x in neg), sum(single(x['gradient']) for x in neg)]
    for k in ('clean', 'degraded', 'same'):
        src = [x for x in v if x['kind'] == k]
        out[k] = [len(src), sum(dual(x) for x in src),
                  sum(dual(x) and x['pixel']['best'] != x['object'] for x in src)]
    return out


def archive_check(path, repo):
    require(path.stat().st_size == 1178970 and sha256(path.read_bytes()).hexdigest() == ARCHIVE, 'ZIP')
    review = git(repo, 'show', ASTRA+':docs/v4/manifest.json')
    require(git(repo, 'rev-parse', ASTRA+':docs/v4/manifest.json').strip() ==
            b'f1af156b3b26ff7590feb4aa510f6be20233b153', 'manifest pin')
    ids = [x['id'].encode() for p in [V4/'inputs/edh.jsonl', *INPUT.glob('*.jsonl')] for x in rows(p)]
    with ZipFile(path) as z:
        require(z.read('manifest.json') == review, 'manifest')
        manifest = json.loads(review)
        require(manifest['review'] == 'HOLD' and manifest['comparison_revision'] ==
                '6d942c2bd601cb127089aed2379b3b4fc54e8d56', 'lineage')
        files = manifest['files']
        require(len(files) == 51 and sorted(z.namelist()) == sorted([*files, 'manifest.json']), 'entries')
        for name, m in files.items():
            data = z.read(name)
            require(len(data) == m['bytes'] and sha256(data).hexdigest() == m['sha256'], name)
            require(not any(i in data for i in ids), 'literal research identifier in '+name)
        return dict(sha256=ARCHIVE, revision=ASTRA, payloads=len(files),
                    bytes=sum(x['bytes'] for x in files.values()), literal_ids_checked=len(ids),
                    html=sum(k.endswith('.html') for k in files), decision='HOLD')


if __name__ == '__main__':
    archive, repo, output = map(Path, sys.argv[1:])
    save(output, dict(archive=archive_check(archive, repo), v4=recount(), v4_revision=PARENT))
