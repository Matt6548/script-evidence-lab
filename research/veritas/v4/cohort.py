"""Build and verify source inventories offline. No scoring in this module."""
from collections import Counter
import io
import json
from pathlib import Path
import re
import subprocess
import sys
from xml.etree.ElementTree import ParseError

from PIL import Image

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent/'preview'))
from sources import EDH, ASSETS, collision, git, grams, read, sha, xml_record, save, lines  # noqa: E402

KM = 'eb78dc13345cb00a9ced461e9be277f845534dff'
SHEET = 'images/kkanji_examples.png'
BM = json.loads((ROOT/'revisions.json').read_bytes())
GROUPS = ('dedication', 'funerary')


def rows(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


class Guard:
    def __init__(self):
        self.hd, self.tm, self.places, self.prior = set(), set(), set(), []
        for split in ('index', 'test', 'gap'):
            for x in read('sicily', split):
                self.add(dict(id='HD'+x['ids'].get('EDH', '').replace('HD', '').zfill(6),
                              tm=x['ids'].get('TM'), text=x['text']))
        for x in rows(ASSETS/'edh.jsonl'):
            self.add(x)

    def add(self, x):
        self.hd.add(x['id'])
        self.tm.add(x['tm'])
        if 'place' in x:
            self.places.add(x['place'])
        self.prior.append((x['text'], grams(x['text'], 3)))

    def reason(self, x):
        if x['id'] in self.hd or x['tm'] in self.tm:
            return 'identifier'
        if x['place'] in self.places:
            return 'place'
        if collision(x['text'], self.prior):
            return 'similarity'


def select(repo):
    paths = []
    for line in git(repo, 'ls-tree', '-r', EDH, 'inscriptions').decode().splitlines():
        meta, path = line.split('\t')
        hd = Path(path).stem
        if re.fullmatch('HD[0-9]{6}', hd) and int(hd[2:]) > 40000:
            paths.append((sha(('veritas4:'+hd).encode()), path, meta.split()[-1]))
    guard, selected, counts = Guard(), [], Counter()
    malformed = []
    audit = Counter(pool=len(paths))
    with subprocess.Popen(['git', '-C', str(repo), 'cat-file', '--batch'],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        for _, path, oid in sorted(paths):
            proc.stdin.write((oid+'\n').encode())
            proc.stdin.flush()
            blob, kind, size = proc.stdout.readline().decode().split()
            raw = proc.stdout.read(int(size))
            if blob != oid or kind != 'blob' or proc.stdout.read(1) != b'\n':
                raise ValueError(path)
            audit['reviewed'] += 1
            try:
                x = xml_record(path, raw)
            except ParseError:
                malformed.append(dict(path=path, size=len(raw), sha256=sha(raw)))
                continue
            if x is None:
                continue
            audit['eligible'] += 1
            reason = 'quota' if counts[x['group']] >= 100 else guard.reason(x)
            if reason:
                audit[reason] += 1
                continue
            counts[x['group']] += 1
            guard.add(x)
            selected.append(x)
            if len(selected) == 200:
                break
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError('git cat-file')
    return selected, dict(audit, counts=counts, revision=EDH, malformed=malformed)


def exposures(n):
    if n < 8:
        raise ValueError('insufficient exposures')
    for j in range(4):
        i = 2*((2*j+1)*(n//2)//8)
        yield i
        yield i+1


def inventory(base):
    records, seen = {}, set()
    for obj, pin in BM.items():
        repo = base/'bm'/obj
        license_text = git(repo, 'show', pin+':LICENSE.md')
        if b'Attribution-NonCommercial-ShareAlike 4.0 International' not in license_text:
            raise ValueError(obj)
        files = git(repo, 'ls-tree', '-r', '--name-only', pin, 'images').decode().splitlines()
        files = sorted(p for p in files if p.lower().endswith(('.jpg', '.jpeg')))
        photos = []
        for i in exposures(len(files)):
            raw = git(repo, 'show', pin+':'+files[i])
            digest = sha(raw)
            if digest in seen:
                raise ValueError('duplicate '+files[i])
            seen.add(digest)
            with Image.open(io.BytesIO(raw), formats=['JPEG']) as im:
                photos.append(dict(path=files[i], index=i, sha256=digest, size=im.size))
        records[obj] = dict(source=f'https://github.com/BritishMuseumDH/{obj}/tree/{pin}',
                            license='CC-BY-NC-SA-4.0', license_sha256=sha(license_text),
                            n=len(files), photos=photos)
    sheet = git(base/'km', 'show', KM+':'+SHEET)
    if Image.open(io.BytesIO(sheet), formats=['PNG']).size != (1872, 336):
        raise ValueError('sheet dimensions')
    return dict(museum=records, signs=dict(source=f'https://github.com/rois-codh/kmnist/blob/{KM}/{SHEET}',
                sha256=sha(sheet), license='CC-BY-SA-4.0'), review='pending', training=False)


if __name__ == '__main__':
    base = Path(sys.argv[1])
    out = Path(sys.argv[2])
    out.mkdir(exist_ok=True)
    selected, audit = select(base/'edh')
    lines(out/'edh.jsonl', selected)
    save(out/'selection.json', audit)
    print(audit, flush=True)
    save(out/'photos.json', inventory(base))
