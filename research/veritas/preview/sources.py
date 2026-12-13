"""Rebuild from read-only, pinned public Git objects, never from uploaded XML."""
import base64
import io
import json
import re
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from core import read  # noqa: E402
from build import LANG, letters, sha, grams  # noqa: E402

EDH = '45f166654ab4551a1954617a0df8e56fa7724ccb'
ASTRA = '48b07dabc3784753f317d85aa958953be3beff4d'
MET = (544320, 322006, 322595, 324407, 327384)
ASSETS = HERE/'assets'
EDH_URL = f'https://github.com/epigraphic-database-heidelberg/data/blob/{EDH}/'
TAGS = {'ab', 'lb', 'expan', 'abbr', 'ex', 'hi', 'name',
        'num', 'w', 'persName', 'placeName', 'roleName', 'space'}
GROUPS = {'Grabinschrift': 'funerary', 'Weihinschrift': 'dedication'}


def save(path, obj):
    path.write_bytes((json.dumps(obj, sort_keys=True, ensure_ascii=False, indent=2)+'\n').encode())


def lines(path, rows):
    path.write_bytes(
        b''.join((json.dumps(x, sort_keys=True, ensure_ascii=False)+'\n').encode() for x in rows))


def git(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), *args])


def xml_record(path, raw):
    root = ET.fromstring(raw)
    pub = root.find('.//{*}publicationStmt')
    license_node = pub.find('.//{*}licence')
    if license_node is None or license_node.get('target', '').replace('http:', 'https:') != 'https://creativecommons.org/licenses/by-sa/4.0/':
        return
    hd = pub.findtext("{*}idno[@type='localID']")
    tm = pub.findtext("{*}idno[@type='TM']") or ''
    if hd != Path(path).stem or not re.fullmatch(r'[1-9][0-9]+', tm):
        return
    country = root.findtext(".//{*}placeName[@type='modernCountry']")
    place = root.findall('.//{*}origPlace/{*}placeName')
    if not country or country.strip().lower() in ('italien', 'italy', 'italia') or len(place) != 2:
        return
    loc = re.fullmatch(r'https?://www.trismegistos.org/place/(\d+)', place[1].get('ref', ''))
    if not loc or not int(loc[1]):
        return
    terms = root.findall('.//{*}textClass//{*}term')
    eds = root.findall(".//{*}div[@type='edition']")
    if len(terms) != 1 or terms[0].text not in GROUPS or len(eds) != 1 or eds[0].get(LANG) != 'la':
        return
    blocks = eds[0].findall('{*}ab')
    if len(blocks) != 1 or any(t.tag.split('}')[-1] not in ('head', 'ab') for t in eds[0]):
        return
    ab = blocks[0]
    for tag in list(ab.iter()):
        kind = tag.tag.split('}')[-1]
        if kind not in TAGS or tag.get(LANG, 'la') != 'la' or tag.get('cert'):
            return
        if kind == 'ex':
            tag.text = ''
            tag[:] = []
    text = letters(''.join(ab.itertext()))
    if not re.fullmatch('[A-Z]{12,200}', text):
        return
    return dict(id=hd, tm=tm, place=str(int(loc[1])), country=country, lang='la', text=text,
                group=GROUPS[terms[0].text], term=terms[0].text, source=EDH_URL+path,
                xml_sha256=sha(raw), license='CC-BY-SA-4.0', split='external_test',
                evidence_class='scholarly', review='pending', training=False)


def collision(text, prior):
    g = grams(text, 3)
    return any(text in s or s in text or 2*len(g & t) >= len(g | t) for s, t in prior)


def edh(repo):
    # Stream committed blobs only. No checkout or provenance trust in local paths.
    listing = git(repo, 'ls-tree', '-r', EDH, 'inscriptions').decode().splitlines()
    paths = []
    for line in listing:
        meta, path = line.split('\t')
        hd = Path(path).stem
        if re.fullmatch('HD[0-9]{6}', hd) and 1 <= int(hd[2:]) <= 40000:
            paths.append((sha(('veritas3:'+hd).encode()), path, meta.split()[-1]))
    prior = []
    ids, tm, places = set(), set(), set()
    for split in ('index', 'test', 'gap'):
        for x in read('sicily', split):
            ids.add(x['ids'].get('EDH', '').replace('HD', '').zfill(6))
            tm.add(x['ids'].get('TM'))
            prior.append((x['text'], grams(x['text'], 3)))
    rows = []
    counts = dict(funerary=0, dedication=0)
    audit = dict(pool=len(paths), reviewed=0, eligible=0,
                 quota=0, identifier=0, place=0, similarity=0)
    proc = subprocess.Popen(['git', '-C', str(repo), 'cat-file', '--batch'],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        for _, path, oid in sorted(paths):
            proc.stdin.write((oid+'\n').encode())
            proc.stdin.flush()
            size = int(proc.stdout.readline().split()[-1])
            raw = proc.stdout.read(size)
            if proc.stdout.read(1) != b'\n':
                raise ValueError('invalid blob')
            audit['reviewed'] += 1
            x = xml_record(path, raw)
            if x is None:
                continue
            audit['eligible'] += 1
            if counts[x['group']] >= 60:
                audit['quota'] += 1
            elif x['id'][2:] in ids or x['tm'] in tm:
                audit['identifier'] += 1
            elif x['place'] in places:
                audit['place'] += 1
            elif collision(x['text'], prior):
                audit['similarity'] += 1
            else:
                rows.append(x)
                counts[x['group']] += 1
                places.add(x['place'])
                tm.add(x['tm'])
                ids.add(x['id'][2:])
                prior.append((x['text'], grams(x['text'], 3)))
            if len(rows) == 120:
                break
    finally:
        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError('Git failed')
    lines(ASSETS/'edh.jsonl', rows)
    save(ASSETS/'selection.json', dict(audit, counts=counts, revision=EDH))
    print(audit, counts)


def museum(repo):
    base = ASTRA+':studio/'
    catalog = json.loads(git(repo, 'show', base+'catalog.json'))
    rows = []
    pixels = {}
    for number in MET:
        x = next(y for y in catalog if y['objectID'] == number)
        raw = git(repo, 'show', base+f'static/collection/{number}.webp')
        if x['isPublicDomain'] is not True or sha(raw) != x['sha256'] or not x['rights'].endswith('CC0'):
            raise ValueError('image provenance')
        im = Image.open(io.BytesIO(raw)).convert('RGB')
        x['dimensions'] = list(im.size)
        x['revision'] = ASTRA
        x['review'] = 'pending'
        x['training'] = False
        x['license'] = 'CC0-1.0'
        x['patches'] = []
        if number == 544320:
            # Lossless scientific region, no redrawing or simulated characters.
            targets = []
        else:
            targets = [(int(im.width*u)-64, int(im.height*v)-64, 128, 128)
                       for u in (.4, .6) for v in (.4, .6)]
        for j, (a, b, w, h) in enumerate(targets):
            crop = im.crop((a, b, a+w, b+h)).convert('L')
            name = f'{number}-{j}'
            pixels[name] = base64.b64encode(crop.tobytes()).decode()
            x['patches'].append(dict(xywh=[a, b, w, h], sha256=sha(crop.tobytes()), key=name))
        if number == 544320:
            for ident, _, a, b, w, h in json.loads((HERE/'regions.json').read_bytes()):
                pad = round(max(w, h)*.3)
                tile = im.crop((a-pad, b-pad, a+w+pad, b+h+pad)).convert('L')
                name = ident
                pixels[name] = base64.b64encode(tile.tobytes()).decode()
                x['patches'].append(dict(xywh=[a-pad, b-pad, *tile.size],
                                    key=name, sha256=sha(tile.tobytes())))
        rows.append(x)
    save(ASSETS/'museum.json', rows)
    save(ASSETS/'grayscale.json', pixels)


if __name__ == '__main__':
    ASSETS.mkdir(exist_ok=True)
    edh(Path(sys.argv[1]))
    museum(HERE)
