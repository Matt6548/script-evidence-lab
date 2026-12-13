"""Offline measurements only. Read pinned Git blobs and the immutable reference."""
from collections import Counter
import io
import json
from pathlib import Path
import random
import sys

from PIL import Image, ImageFilter, ImageOps

from cohort import ROOT, BM, KM, SHEET, git, sha, rows, lines
from core import corpus, cosine
from geometry import vector, shuffle_tiles, ANGLES

INPUT = ROOT/'inputs'
LZ = Image.Resampling.LANCZOS


def function(model, text):
    ranks = [[k for _, k in model.rank(text, orders)] for orders in ((1,), (2, 3, 4))]
    points = Counter()
    for ranking in ranks:
        for n, key in enumerate(ranking, 1):
            points[key] += 1/(60+n)
    top = sorted(points, key=lambda k: (-points[k], k))[:5]
    labels = {k: x['group'] for k, x in model.rows.items()}
    best, votes = Counter(labels[k] for k in top).most_common(1)[0]
    total = len(text)-2
    known = sum(model.df[text[i:i+3]] > 0 for i in range(total))
    return dict(unigram=labels[ranks[0][0]], tfidf=labels[ranks[1][0]], fusion=best,
                top=top, votes=votes, known=known, total=total)


def latin(items):
    model = corpus('la')
    majority = Counter(x['group'] for x in model.rows.values()).most_common(1)[0][0]
    for x in items:
        key, s = x['id'], x['text']
        pos = 3+int(sha(('hole4:'+key).encode()), 16) % (len(s)-6)
        mask = s[:pos]+'?'+s[pos+1:]
        control = ''.join(random.Random('v4:'+key).sample(s, len(s)))
        if control == s:
            raise ValueError(key)
        combined = model.fill(mask)
        neg = function(model, control)
        yield dict(id=key, group=x['group'], majority=majority, offset=pos, letter=s[pos],
                   frequency=model.fill(mask, 0, False)[0][1], forward=model.fill(mask, 3, False)[0][1],
                   combined=combined[0][1], gap=combined[0][0]-combined[1][0],
                   shuffle={k: neg[k] for k in ('votes', 'known', 'total')}, **function(model, s))


def photo(base, obj, x):
    raw = git(base/'bm'/obj, 'show', BM[obj]+':'+x['path'])
    if sha(raw) != x['sha256']:
        raise ValueError(obj)
    with Image.open(io.BytesIO(raw), formats=['JPEG']) as im:
        return ImageOps.fit(ImageOps.exif_transpose(im).convert('L'), (128, 128), LZ)


def degrade(im):
    small = im.crop((2, 5, 122, 125)).resize((80, 80), LZ).filter(ImageFilter.GaussianBlur(1.2))
    buf = io.BytesIO()
    small.save(buf, 'JPEG', quality=35)
    buf.seek(0)
    with Image.open(buf, formats=['JPEG']) as jpg:
        return jpg.resize((128, 128), LZ)


def measure(im, gallery, obj, fold, kind):
    query = vector(im)
    out = dict(object=obj, fold=fold, kind=kind)
    for i, method in enumerate(('pixel', 'gradient')):
        scores = [(cosine(query[i], v[i]), name, turn) for (name, turn), v in gallery.items()
                  if not (kind.startswith('absent') and name == obj)]
        scores.sort(key=lambda x: (-x[0], x[1], x[2]))
        score, name, turn = scores[0]
        out[method] = dict(best=name, turn=turn, score=score, margin=score-scores[1][0])
    return out


def visual(base):
    manifest = json.loads((INPUT/'photos.json').read_bytes())
    raw = git(base/'km', 'show', KM+':'+SHEET)
    if sha(raw) != manifest['signs']['sha256']:
        raise ValueError('wrong sheet')
    sheet = Image.open(io.BytesIO(raw), formats=['PNG']).convert('L')
    for j, turn in enumerate(ANGLES):
        photos = {name: [photo(base, name, x) for x in data['photos'][2*j:2*j+2]]
                  for name, data in manifest['museum'].items()}
        gallery = {(k, t): vector(ref.rotate(t)) for k, (ref, _) in photos.items() for t in ANGLES}
        for name, (ref, other) in photos.items():
            yield measure(degrade(ref.rotate(turn)), gallery, name, j, 'same')
            query = other.rotate(turn)
            for kind, im in [('clean', query), ('degraded', degrade(query))]:
                yield measure(im, gallery, name, j, kind)
                yield measure(im, gallery, name, j, 'absent_'+kind)
                negative = shuffle_tiles(im, f'{name}.{j}.{kind}')
                if negative.histogram() != im.histogram() or negative.tobytes() == im.tobytes():
                    raise ValueError('invalid permutation')
                yield measure(negative, gallery, name, j, 'tiles_'+kind)
        for i in range(j, 145, 4):
            x, y = 8+64*(i % 29), 8+64*(i//29)
            sign = sheet.crop((x, y, x+64, y+64))
            if not sign.getbbox():
                raise ValueError('empty cell')
            yield measure(sign, gallery, i, j, 'sign')


if __name__ == '__main__':
    out = Path(sys.argv[2])
    out.mkdir(exist_ok=True)
    lines(out/'text.jsonl', latin(rows(INPUT/'edh.jsonl')))
    lines(out/'visual.jsonl', visual(Path(sys.argv[1])))
