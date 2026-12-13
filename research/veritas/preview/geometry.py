"""Fixed, offline descriptors. Never index uploads or infer a reading."""
import base64
import json
import random
from functools import lru_cache
from PIL import Image, ImageChops, ImageFilter, ImageOps
from sources import HERE, ASSETS, sha
from core import gradients, cosine, unit

REGIONS = json.loads((HERE/'regions.json').read_bytes())
MUSEUM = json.loads((ASSETS/'museum.json').read_bytes())
ANGLES = (0, 90, 180, 270)


@lru_cache(maxsize=1)
def tiles():
    pixels = json.loads((ASSETS/'grayscale.json').read_bytes())
    output = {}
    for asset in MUSEUM:
        for p in asset['patches']:
            k = p['key']
            data = base64.b64decode(pixels[k], validate=True)
            w, h = p['xywh'][2:]
            if sha(data) != p['sha256'] or len(data) != w*h or k in output:
                raise ValueError('bad patch')
            output[k] = Image.frombytes('L', (w, h), data)
    return output


def region(k):
    _, _, x, y, w, h = next(r for r in REGIONS if r[0] == k)
    tile = tiles()[k]
    a, b = next(r['xywh'][:2] for r in MUSEUM[0]['patches'] if r['key'] == k)
    return tile.crop((x-a, y-b, x-a+w, y-b+h))


def vector(im):
    im = ImageOps.contain(im, (28, 28), Image.Resampling.LANCZOS)
    vals = list(im.tobytes())
    mean = sum(vals)/len(vals)
    field = Image.new('L', (28, 28), round(mean))
    field.paste(im, ((28-im.width)//2, (28-im.height)//2))
    return unit([v-mean for v in field.tobytes()]), gradients(field.tobytes())


@lru_cache(maxsize=48)
def description(k, angle):
    pixel, grad = vector(region(k).rotate(angle, expand=True))
    return pixel, grad, vector(tiles()[k].rotate(angle, expand=True))[1]


def neighbors(key, angle=0, search=False):
    p, g, c = description(key, angle)
    out = []
    for other, *_ in REGIONS:
        if other == key:
            continue
        for turn in ANGLES if search else (0,):
            pp, gg, cc = description(other, turn)
            sg, sc = cosine(g, gg), cosine(c, cc)
            out.append(dict(id=other, turn=turn, pixel=cosine(p, pp), gradient=sg,
                            surround=sc, context=.8*sg+.2*sc))
    return out


def rank(candidates, method):
    # One result per physical region. Keep its best angle.
    seen = set()
    for x in sorted(candidates, key=lambda r: (-r[method], r['id'], r['turn'])):
        if x['id'] not in seen:
            seen.add(x['id'])
            yield x


def shuffle_tiles(im, seed):
    order = list(range(16))
    random.Random(seed).shuffle(order)
    output = Image.new('L', im.size)
    for i, v in enumerate(order):
        x, y = 32*(v % 4), 32*(v//4)
        output.paste(im.crop((x, y, x+32, y+32)), (32*(i % 4), 32*(i//4)))
    return output


def registrations():
    for asset in MUSEUM[1:]:
        keys = [p['key'] for p in asset['patches']]
        refs = {(k, a): vector(tiles()[k].rotate(a)) for k in keys for a in ANGLES}
        for key in keys:
            for angle in ANGLES:
                positive = ImageChops.offset(tiles()[key].rotate(
                    angle).filter(ImageFilter.GaussianBlur(1)), 2, 0)
                negative = shuffle_tiles(positive, f'{key}.{angle}')
                if negative.histogram() != positive.histogram():
                    raise ValueError('unmatched controls')
                for kind, im in [('paired', positive), ('permuted', negative)]:
                    p, g = vector(im)
                    for method in ('fixed', 'pixels', 'gradient'):
                        scores = []
                        for (ref, a), (pp, gg) in refs.items():
                            if method == 'fixed' and a:
                                continue
                            sim = cosine(p, pp) if method == 'pixels' else cosine(g, gg)
                            scores.append((sim, ref, a))
                        scores.sort(key=lambda x: (-x[0], x[1], x[2]))
                        score, best, turn = scores[0]
                        margin = score-scores[1][0]
                        yield dict(object=asset['objectID'], query=key, angle=angle, kind=kind, method=method,
                                   best=best, turn=turn, score=round(score, 8), margin=round(margin, 8),
                                   correct=(key, angle) == (
                                       best, turn) if kind == 'paired' else None,
                                   accepted=score >= .8 and margin >= .04 if method == 'gradient' else None)
