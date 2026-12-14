"""Use only pinned public Git blobs. Never process user XML or images."""
from collections import Counter
from io import BytesIO
from pathlib import Path
import json
import re
import subprocess
import sys
from xml.etree.ElementTree import ParseError

from PIL import Image

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent/'v4'))
from cohort import (EDH, GROUPS, Guard, git, lines, rows, save, sha, xml_record)  # noqa: E402

INPUT = ROOT/'inputs'
V4 = ROOT.parent/'v4'
V1PHOTO = 'ainSakhriLoversV1'
V2PHOTO = 'ainSakhriLoversV2'
PORTRAITS = ('alexanderTheGreat', 'hadrian', 'livia', 'caracalla', 'germanicus')


def guard():
    g = Guard()
    for x in rows(V4/'inputs/edh.jsonl'):
        g.add(x)
    return g


def key(tag, name):
    return sha(f'{tag}:{name}'.encode())


def inventory(repo):
    pool = []
    for line in git(repo, 'ls-tree', '-r', EDH, 'inscriptions').decode().splitlines():
        meta, path = line.split('\t')
        hd = Path(path).stem
        if re.fullmatch('HD[0-9]{6}', hd) and 1 <= int(hd[2:]) <= 40000:
            pool.append((key('veritas3', hd), path, meta.split()[-1]))
    if len(pool) != 39702:
        raise ValueError('EDH inventory drift')
    return sorted(pool)[8940:]


def select(repo, out):
    pool = inventory(repo)
    counts = Counter(pool=len(pool))
    eligible = []
    with subprocess.Popen(['git', '-C', str(repo), 'cat-file', '--batch'],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        for _, path, oid in pool:
            proc.stdin.write((oid+'\n').encode())
            proc.stdin.flush()
            blob, kind, size = proc.stdout.readline().decode().split()
            raw = proc.stdout.read(int(size))
            if blob != oid or kind != 'blob' or proc.stdout.read(1) != b'\n':
                raise ValueError(path)
            try:
                x = xml_record(path, raw)
            except ParseError:
                counts['malformed'] += 1
                continue
            if x:
                eligible.append(x)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError('EDH read failed')
    g = guard()
    grouped = {k: [] for k in GROUPS}
    for x in sorted(eligible, key=lambda x: (x['group'], key('v5-select', x['id']))):
        batch = grouped[x['group']]
        counts['eligible_'+x['group']] += 1
        reason = 'quota' if len(batch) >= 180 else g.reason(x)
        if reason:
            counts[reason] += 1
            continue
        g.add(x)
        batch.append(x)
    m = min(map(len, grouped.values()))
    counts['trimmed'] = sum(map(len, grouped.values()))-2*m
    cuts = (0, 2*m//5, 2*m//5+m//5, m)
    ordered = {k: sorted(grouped[k][:m], key=lambda x: key('v5-split', x['id'])) for k in GROUPS}
    for name, lo, hi in zip(('reference', 'development', 'test'), cuts[:-1], cuts[1:]):
        batch = [dict(x, split=name) for k in GROUPS for x in ordered[k][lo:hi]]
        lines(out/(name+'.jsonl'), batch)
        counts[name] = len(batch)
    print(counts, flush=True)
    save(out/'selection.json', dict(counts, revision=EDH))


def photos(base, out):
    records, seen = {}, set()
    for name, pin in json.loads((ROOT/'pins.json').read_bytes()).items():
        repo = base/name
        terms = git(repo, 'show', pin+':LICENSE.md')
        if b'Attribution-NonCommercial-ShareAlike 4.0 International' not in terms:
            raise ValueError('unreviewed license '+name)
        paths = git(repo, 'ls-tree', '-r', '--name-only', pin, 'images').decode().splitlines()
        pics = sorted(p for p in paths if p.lower().endswith(('.jpg', '.jpeg')))
        n = len(pics)
        if n < 16:
            raise ValueError('insufficient images')
        selected = []
        for j in range(4):
            a = (4*j+1)*n//16
            for i in ([a] if name == V2PHOTO else [a, a+max(2, n//25)]):
                raw = git(repo, 'show', pin+':'+pics[i])
                digest = sha(raw)
                if digest in seen:
                    raise ValueError('duplicate image')
                seen.add(digest)
                with Image.open(BytesIO(raw), formats=['JPEG']) as im:
                    ex = im.getexif()
                    selected.append(dict(index=i, path=pics[i], sha256=digest, size=im.size,
                                         camera=ex.get(272), time=ex.get_ifd(34665).get(36867)))
        records[name] = dict(count=n, selected=selected, license='CC-BY-NC-SA-4.0',
                             revision=pin, terms_sha256=sha(terms),
                             source=f'https://github.com/BritishMuseumDH/{name}/tree/{pin}')
    save(out/'photos.json', records)


if __name__ == '__main__':
    base, out = map(Path, sys.argv[1:])
    out.mkdir(exist_ok=True)
    select(base/'edh', out)
    photos(base/'bm', out)
