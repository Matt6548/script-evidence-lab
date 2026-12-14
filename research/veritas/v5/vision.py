"""Local CPU matching on fixed licensed images. No exported photos or features."""
from io import BytesIO
from itertools import combinations
import json
import math
from pathlib import Path
import random
import sys

import numpy as np
from PIL import Image, ImageOps
from scipy.ndimage import gaussian_filter, maximum_filter
from scipy.spatial.distance import cdist

from collect import INPUT, PORTRAITS, V1PHOTO, V2PHOTO, git, sha, lines
from geometry import vector
from core import cosine


def photo(base, name, source, index):
    record = source['selected'][index]
    raw = git(base/name, 'show', source['revision']+':'+record['path'])
    if sha(raw) != record['sha256']:
        raise ValueError('image checksum')
    with Image.open(BytesIO(raw), formats=['JPEG']) as im:
        return ImageOps.fit(ImageOps.exif_transpose(im).convert('L'), (320, 320), Image.Resampling.LANCZOS)


def describe(im):
    # Harris response, followed by local 4 x 4 x 8 unsigned gradient histograms.
    a = np.asarray(im, dtype=np.float64)
    dy, dx = np.gradient(gaussian_filter(a, 1))
    xx, yy, xy = (gaussian_filter(t, 1.6) for t in (dx*dx, dy*dy, dx*dy))
    h = xx*yy-xy*xy-.04*(xx+yy)**2
    peaks = (h == maximum_filter(h, 9)) & (h > 0)
    y, x = np.where(peaks[16:-16, 16:-16])
    y, x = y+16, x+16
    i = np.argsort(-h[y, x], kind='stable')[:300]
    y, x = y[i], x[i]
    r, c = np.indices((32, 32)).reshape(2, -1)
    u, v = y[:, None]+r-16, x[:, None]+c-16
    gx, gy = dx[u, v], dy[u, v]
    phase = np.arctan2(gy, gx)*8/np.pi
    base = np.floor(phase).astype(int)
    alpha = phase-base
    cell = 16*np.arange(len(i))[:, None]+4*(r//8)+c//8
    magnitude = np.hypot(gx, gy)
    hist = np.zeros((len(i)*16, 8))
    for shift, w in [(0, 1-alpha), (1, alpha)]:
        np.add.at(hist, (cell, (base+shift) % 8), magnitude*w)
    desc = np.sqrt(hist/(hist.sum(axis=1, keepdims=True)+1e-12)).reshape(len(i), 128)
    desc /= np.linalg.norm(desc, axis=1, keepdims=True)+1e-12
    return vector(im)[0], np.column_stack((x, y)).astype(float), desc


def mutual(a, b):
    if len(a) == 0 or len(b) < 2:
        return np.empty(0, int), np.empty(0, int)
    d = cdist(a, b)
    best = d.argmin(axis=1)
    second = np.partition(d, 1, axis=1)[:, 1]
    indices = np.arange(len(a))
    keep = (d[indices, best] < .8*second) & (d.argmin(axis=0)[best] == indices)
    return indices[keep], best[keep]


def register(a, b, seed):
    n = len(a)
    if n < 3:
        return 0
    if math.comb(n, 3) <= 512:
        triples = list(combinations(range(n), 3))
    else:
        rng = random.Random(seed)
        unique = set()
        while len(unique) < 512:
            unique.add(tuple(sorted(rng.sample(range(n), 3))))
        triples = sorted(unique)
    idx = np.array(triples)
    design = np.column_stack([a, np.ones(n)])
    idx = idx[np.abs(np.linalg.det(design[idx])) > 1e-7]
    if not len(idx):
        return 0
    models = np.linalg.solve(design[idx], b[idx])
    det = np.linalg.det(models[:, :2, :])
    valid = models[(det >= .4) & (det <= 2.5)]
    if not len(valid):
        return 0
    error = ((design @ valid-b)**2).sum(axis=2)
    return int((error <= 25).sum(axis=1).max())


def compare(q, gallery, seed):
    result = {}
    for name, ref in gallery.items():
        i, j = mutual(q[2], ref[2])
        result[name] = [cosine(q[0], ref[0]), len(i), register(q[1][i], ref[1][j], seed+':'+name)]
    return result


def permute(im, seed):
    order = list(range(16))
    random.Random(seed).shuffle(order)
    def xy(i):
        return (i % 4)*80, (i//4)*80
    out = Image.new('L', im.size)
    for i, j in enumerate(order):
        x, y = xy(j)
        out.paste(im.crop((x, y, x+80, y+80)), xy(i))
    if out.histogram() != im.histogram() or out.tobytes() == im.tobytes():
        raise ValueError('bad control')
    return out


def variants(ref, other, seed):
    affine = ref.transform(ref.size, Image.Transform.AFFINE, (1, .08, -15, -.05, .97, 12),
                           resample=Image.Resampling.BICUBIC)
    def light(im):
        return im.point(lambda v: .65*v+38)
    return {'affine': affine, 'illumination': light(ref), 'both': light(affine),
            'other': other, 'tiles': permute(other, seed)}


def visual(base):
    data = json.loads((INPUT/'photos.json').read_bytes())
    for j in range(4):
        ref = {k: photo(base, k, v, 2*j) for k, v in data.items() if k != V2PHOTO}
        gallery = {k: describe(im) for k, im in ref.items()}
        for name, im in ref.items():
            other = photo(base, name, data[name], 2*j+1)
            seed = f'v5:{name}:{j}'
            probes = variants(im, other, seed)
            if name == V1PHOTO:
                probes['series'] = photo(base, V2PHOTO, data[V2PHOTO], j)
            for kind, query in probes.items():
                scores = compare(describe(query), gallery, seed+':'+kind)
                yield dict(object=name, fold=j, kind=kind, scores=scores)
                if kind == 'other' and name in PORTRAITS:
                    hard = {k: scores[k] for k in PORTRAITS if k != name}
                    yield dict(object=name, fold=j, kind='portrait', scores=hard)


if __name__ == '__main__':
    dest = Path(sys.argv[2])
    dest.mkdir(exist_ok=True)
    lines(dest/'visual.jsonl', visual(Path(sys.argv[1])/'bm'))
