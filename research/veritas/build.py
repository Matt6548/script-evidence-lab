"""Offline rebuild from the two public source checkouts specified in SOURCES.md."""
import hashlib
import json
from collections import defaultdict
from pathlib import Path
import subprocess
import sys
import unicodedata as ud
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
SIC = '5eb03dc9f7e712853b8539ad0f0b37c4fd37f788'
KM = 'eb78dc13345cb00a9ced461e9be277f845534dff'
PNG = '6b5bee58fa1272f2647f4b24534eae993d38fef531deb3fa5203cafceb139f1e'
LANG = '{http://www.w3.org/XML/1998/namespace}lang'
ALPHABETS = {'grc': 'ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ', 'la': 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'}
SAFE = set('div ab lb w name persName abbr ex expan g orig num hi roleName space milestone placeName seg am cb orgName handShift measure l lg c rs'.split())


def sha(data):
    return hashlib.sha256(data).hexdigest()


def letters(value):
    return ''.join(c.upper() for c in ud.normalize('NFD', value) if c.isalpha())


def write(folder, rows):
    for split in sorted({x['split'] for x in rows}):
        data = ''.join(json.dumps(x, ensure_ascii=False, sort_keys=True) + '\n'
                       for x in rows if x['split'] == split)
        (ROOT / 'data' / folder / (split + '.jsonl')).write_bytes(data.encode())


def key(x):
    return sha(('veritas-1:' + x['id']).encode())


def grams(s, n):
    return {s[i:i+n] for i in range(len(s)-n+1)}


def conflicts(a, b):
    for field in ('TM', 'EDCS', 'EDH', 'EDR', 'PHI', 'inventory'):
        if a['ids'].get(field) and a['ids'][field] == b['ids'].get(field):
            return True
    x, y = a['text'], b['text']
    if x in y or y in x:
        return True
    u, v = grams(x, 3), grams(y, 3)
    return len(u & v) >= 0.5 * len(u | v)


def extract(path):
    raw = path.read_bytes()
    root = ET.fromstring(raw)
    pub = root.find('.//{*}publicationStmt')
    license_tag = pub.find('.//{*}licence')
    if license_tag is None or license_tag.get('target', '').replace('http:', 'https:') != 'https://creativecommons.org/licenses/by/4.0/':
        return
    editions = root.findall(".//{*}div[@type='edition'][@subtype='primary']")
    terms = root.findall('.//{*}textClass//{*}term')
    if len(editions) != 1 or len(terms) != 1:
        return
    e = editions[0]
    lang = e.get(LANG)
    function = terms[0].get('ana', '').removeprefix('#function.')
    if lang not in ALPHABETS or function not in ('funerary', 'dedication', 'dedication.votive'):
        return
    gaps = []
    proposal = None
    for tag in list(e.iter()):
        kind = tag.tag.split('}')[-1]
        if kind == 'supplied' and tag.get('reason') == 'lost' and not len(tag) and 1 <= len(letters(tag.text or '')) <= 2:
            gaps.append(tag)
            proposal = letters(tag.text)
            tag.text = '?' * len(proposal)
        elif kind == 'gap' and tag.get('reason') == 'lost' and tag.get('unit') == 'character' and tag.get('quantity') in ('1', '2'):
            gaps.append(tag)
            tag.text = '?' * int(tag.get('quantity'))
        elif kind not in SAFE or tag.get(LANG, lang) != lang or tag.get('cert'):
            return
    for tag in e.iter():
        if tag.tag.split('}')[-1] in ('ex', 'g', 'am'):
            tag[:] = []
            tag.text = ''
    if len(gaps) > 1:
        return
    normalized = '?'.join(letters(s) for s in ''.join(e.itertext()).split('?'))
    if not 12 <= len(normalized) <= 200 or set(normalized) - set(ALPHABETS[lang] + '?'):
        return
    if gaps and (normalized.count("?") not in (1, 2) or min(len(normalized.split('?')[i]) for i in (0, -1)) < 3):
        return
    ids = {x.get('type'): x.text.strip()
           for x in pub.findall('{*}idno') if x.text and x.text.strip()}
    if ids.get('filename') != path.stem:
        return
    repo = root.find('.//{*}msIdentifier/{*}repository')
    inv = root.findtext(".//{*}msIdentifier/{*}idno[@type='inventory']")
    if repo is not None and repo.get('ref') and inv and inv.strip():
        ids['inventory'] = repo.get('ref') + '/' + inv.strip()
    return dict(editorial_proposal=proposal, id=path.stem, ids=ids, text=normalized, lang=lang,
                function=function, group=function.split('.')[0],
                editor=[x.text for x in root.findall('.//{*}titleStmt/{*}editor') if x.text],
                edition_resp=e.get('resp'), xml_sha256=sha(raw), license='CC-BY-4.0',
                kind='scholarly_edition', split='gap' if gaps else 'unassigned',
                source=f'https://github.com/ISicily/ISicily/blob/{SIC}/inscriptions/{path.name}')


def sicily(folder):
    pools = defaultdict(list)
    for f in sorted((folder / 'inscriptions').glob('ISic*.xml')):
        x = extract(f)
        if x:
            pools[x['lang'], x['group'], x['split']].append(x)
    selected = []
    for group in sorted(pools, key=lambda k: (k[2] == 'gap', len(pools[k]), k)):
        n = 0
        for x in sorted(pools[group], key=key):
            if any(conflicts(x, y) for y in selected):
                continue
            if group[2] != 'gap':
                x['split'] = 'test' if n % 3 == 0 else 'index'
            selected.append(x)
            n += 1
            if n == (3 if group[2] == 'gap' else 36):
                break
        print(group, len(pools[group]), n)
    write('sicily', selected)


def kmnist(folder):
    from PIL import Image
    path = folder / 'images/kmnist_examples.png'
    if sha(path.read_bytes()) != PNG:
        raise ValueError('unexpected example plate')
    image = Image.open(path).convert('L')
    rows = []
    seen = []
    for row in range(10):
        pool = []
        for col in range(30):
            x, y = 34 + 28 * col, 4 + 28 * row
            crop = image.crop((x, y, x+28, y+28))
            mask = ''.join('1' if p >= 128 else '0' for p in crop.tobytes())
            pool.append(dict(id=f'km-r{row}-c{col:02d}', row=row, xy=[x, y],
                             bits=f'{int(mask, 2):0196x}', kind='historical_glyph_sample',
                             license='CC-BY-SA-4.0', mask_sha256=sha(mask.encode()),
                             source=f'https://github.com/rois-codh/kmnist/blob/{KM}/images/kmnist_examples.png'))
        n = 0
        for item in sorted(pool, key=key):
            bits = int(item['bits'], 16)
            if any((bits ^ a).bit_count() / (bits | a).bit_count() < .18 for a in seen):
                continue
            seen.append(bits)
            item['split'] = 'test' if n % 3 == 0 else 'index'
            rows.append(item)
            n += 1
        print(row, n)
    write('kmnist', rows)


if __name__ == '__main__':
    for folder, version, fn in zip(sys.argv[1:], (SIC, KM), (sicily, kmnist), strict=True):
        def git(*args):
            return subprocess.check_output(['git', '-C', folder, *args]).decode().strip()
        if git('rev-parse', 'HEAD') != version or git('status', '--porcelain'):
            raise ValueError('expected clean, pinned source checkout')
        fn(Path(folder))
