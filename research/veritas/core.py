"""VERITAS v1. Stateless local analysis. No network, writes, or user training."""
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import product
import json
import math
import sys
import unicodedata

from build import ROOT, ALPHABETS, sha

API = 'veritas.v1'
SEED = 'veritas-1'


def read(folder, split='index'):
    path = ROOT / 'data' / folder / (split + '.jsonl')
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def index_hash(folder):
    return sha((ROOT / 'data' / folder / 'index.jsonl').read_bytes())


def counts(s, n):
    return Counter(s[i:i+n] for i in range(len(s)-n+1))


def unit(v):
    norm = math.sqrt(sum(x*x for x in v)) or 1
    return [x/norm for x in v]


def cosine(a, b):
    return sum(x*y for x, y in zip(a, b, strict=True))


def features(s, orders):
    return Counter({g: n for k in orders for g, n in counts(s, k).items()})


class Corpus:
    def __init__(self, lang):
        self.rows = {x['id']: x for x in read('sicily') if x['lang'] == lang}
        self.alphabet = ALPHABETS[lang]
        self.tables = []
        self.df = Counter()
        for x in self.rows.values():
            self.df.update(features(x['text'], (1, 2, 3, 4)).keys())
        for direction in (1, -1):
            table = defaultdict(Counter)
            for x in self.rows.values():
                s = x['text'][::direction]
                for i, c in enumerate(s):
                    for k in range(min(i, 3)+1):
                        table[s[i-k:i]][c] += 1
            self.tables.append(dict(table))

    def rank(self, s, orders=(2, 3, 4)):
        def vector(t):
            v = {g: (1+math.log(n))*(1+math.log((1+len(self.rows))/(1+self.df[g])))
                 for g, n in features(t, orders).items()}
            norm = math.sqrt(sum(x*x for x in v.values())) or 1
            return {g: x/norm for g, x in v.items()}
        q = vector(s)
        scores = []
        for i, x in self.rows.items():
            v = vector(x['text'])
            scores.append((sum(w*v.get(g, 0) for g, w in q.items()), i))
        return sorted(scores, key=lambda z: (-z[0], z[1]))

    def supported(self, s):
        pairs = [s[i:i+2] for i in range(len(s)-1) if '?' not in s[i:i+2]]
        return (len(set(s.replace('?', ''))) >= 3 and len(pairs) >= 4 and
                sum(self.df[p] > 0 for p in pairs) >= .5*len(pairs))

    def logp(self, direction, context, c):
        table = self.tables[direction]
        p = 1/len(self.alphabet)
        for n in range(len(context)+1):
            row = table.get(context[len(context)-n:])
            if row:
                p = (row[c] + 4*p)/(row.total()+4)
        return math.log(p)

    def fill(self, s, order=3, both=True):
        start, width = s.index('?'), s.count('?')
        left, right = s[:start], s[start+width:]

        def score(word):
            total = 0
            for d in range(2 if both else 1):
                a, w, b = (left, word, right) if d == 0 else (right[::-1], word[::-1], left[::-1])
                t = a + w + b[:order]
                for i in range(len(a), len(t)):
                    total += self.logp(d, t[max(0, i-order):i], t[i])
            return total/(2 if both else 1)
        candidates = (''.join(w) for w in product(self.alphabet, repeat=width))
        return sorted(((score(w), w) for w in candidates), key=lambda x: (-x[0], x[1]))


@lru_cache(maxsize=2)
def corpus(lang):
    return Corpus(lang)


def unpack(bits):
    return [int(x) for x in f'{int(bits, 16):0784b}']


def topology(mask):
    # 8-connected ink, 4-connected background. Exterior is never a hole.
    def regions(value):
        remain = {divmod(i, 28) for i, p in enumerate(mask) if p == value}
        sizes = []
        while remain:
            stack = [remain.pop()]
            border, size = False, 0
            while stack:
                y, x = stack.pop()
                size += 1
                border |= y in (0, 27) or x in (0, 27)
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)) + (((1, 1), (-1, 1), (1, -1), (-1, -1)) if value else ()):
                    pair = y+dy, x+dx
                    if pair in remain:
                        remain.remove(pair)
                        stack.append(pair)
            if size >= 3 and (value or not border):
                sizes.append(size)
        return sizes
    return len(regions(1)), len(regions(0))


def gradients(mask):
    # Four by four spatial cells, soft spatial voting and unsigned orientations.
    hist = [[0.0]*8 for _ in range(16)]
    for y in range(1, 27):
        for x in range(1, 27):
            i = y*28+x
            dx, dy = mask[i+1]-mask[i-1], mask[i+28]-mask[i-28]
            if dx or dy:
                k = round(math.atan2(dy, dx)*8/math.pi) % 8
                cx, cy = (x+.5)/7-.5, (y+.5)/7-.5
                for a in (math.floor(cx), math.floor(cx)+1):
                    for b in (math.floor(cy), math.floor(cy)+1):
                        if 0 <= a < 4 and 0 <= b < 4:
                            hist[4*b+a][k] += math.hypot(dx, dy)*(1-abs(cx-a))*(1-abs(cy-b))
    return unit([x for h in hist for x in unit(h)])


def describe(mask):
    return unit(mask), gradients(mask), topology(mask)


@lru_cache(maxsize=1)
def gallery():
    return {x['id']: describe(unpack(x['bits'])) for x in read('kmnist')}


def visual(mask):
    pixels, hog, (parts, holes) = describe(mask)
    rankings = defaultdict(list)
    for i, (p, h, (a, b)) in gallery().items():
        base, g = cosine(pixels, p), cosine(hog, h)
        t = 1/(1+abs(parts-a)+abs(holes-b))
        for name, score in [('pixel', base), ('gradient', g), ('shape', .9*g+.1*t)]:
            rankings[name].append((score, i))
    return {k: sorted(v, key=lambda u: (-u[0], u[1])) for k, v in rankings.items()}


def normalize(s, lang):
    if type(s) is not str or len(s) > 512:
        raise ValueError('invalid_text')
    raw = unicodedata.normalize('NFD', s)
    out = ''
    for c in raw:
        if c.isspace() or c in '·.,' or unicodedata.combining(c):
            continue
        if c != '?' and (c not in ALPHABETS[lang] + ALPHABETS[lang].lower() + ('ς' if lang == 'grc' else '')):
            raise ValueError('unsupported_character')
        out += c.upper()
    if not 8 <= len(out) <= 200:
        raise ValueError('length')
    return out


def structure(mask):
    # Horizontal + vertical ink edges per ink pixel, large components, border fraction.
    edges = sum(mask[i]*(mask[i+1] if i % 28 < 27 else 0) +
                mask[i]*(mask[i+28] if i < 756 else 0) for i in range(784))
    border = sum(p for i, p in enumerate(mask) if i % 28 in (0, 27) or i//28 in (0, 27))
    return edges/sum(mask), topology(mask)[0], border/sum(mask)


@lru_cache(maxsize=1)
def envelope():
    stats = [structure(unpack(x['bits'])) for x in read('kmnist')]
    return [(min(column), max(column)) for column in zip(*stats)]


def in_domain(mask):
    return all(lo <= value <= hi for value, (lo, hi) in zip(structure(mask), envelope(), strict=True))


def analyze(request, *, initial_gate=False):
    if not isinstance(request, dict) or request.get('version') != API:
        raise ValueError('version')
    op = request.get('task')
    result = dict(version=API, task=op, status='insufficient_evidence', hypotheses=[],
                  review='required', training=False, publish=False, scope='private',
                  interpretation='comparison_only_no_identity_translation_or_dating')
    if op == 'shape':
        if set(request) != {'version', 'task', 'mask'}:
            raise ValueError('fields')
        mask = request['mask']
        if not isinstance(mask, list) or len(mask) != 784 or any(type(x) != int or x not in (0, 1) for x in mask):
            raise ValueError('binary_28x28_required')
        if not 20 <= sum(mask) <= 500:
            return dict(result, reason='ink_density')
        result['observed'] = dict(ink=sum(mask), components_holes=topology(mask))
        if not initial_gate and not in_domain(mask):
            return dict(result, reason='outside_index_structure')
        ranking = visual(mask)['shape']
        result['index_sha256'] = index_hash('kmnist')
        result['method'] = 'gradient_topology'
        result['limitation'] = 'closed_gallery_similarity_only'
        if ranking[0][0] < .60:
            return dict(result, reason='low_similarity')
    elif op in ('parallel', 'restore'):
        if set(request) != {'version', 'task', 'text', 'lang'}:
            raise ValueError('fields')
        lang = request['lang']
        if lang not in ('la', 'grc'):
            return dict(result, reason='unsupported_language')
        try:
            s = normalize(request['text'], lang)
        except ValueError as exc:
            return dict(result, reason=str(exc))
        model = corpus(lang)
        result['index_sha256'] = index_hash('sicily')
        result['observed'] = dict(normalized=s, lang=lang)
        if not model.supported(s):
            return dict(result, reason='weak_bigram_support')
        if op == 'restore':
            if s.count('?') not in (1, 2) or '?'*s.count('?') not in s or min(len(s.split('?')[i]) for i in (0, -1)) < 3:
                return dict(result, reason='one_internal_span_required')
            result['method'] = 'bidirectional_order3'
            ranking = model.fill(s)
            result['limitation'] = 'known_width_assumed_editor_review_required'
            if ranking[0][0]-ranking[1][0] < .25:
                return dict(result, reason='small_log_score_margin')
        else:
            if '?' in s:
                return dict(result, reason='incomplete_query')
            ranking = model.rank(s)
            result['method'] = 'tfidf_2_4'
            result['limitation'] = 'formula_or_length_may_explain_overlap'
            if ranking[0][0] < .08:
                return dict(result, reason='low_similarity')
    else:
        raise ValueError('task')
    field = 'proposed_span' if op == 'restore' else 'reference_id'
    return dict(result, status='candidates', score_is_probability=False,
                hypotheses=[{field: i, 'score': round(v, 8)} for v, i in ranking[:5]])


MAX_LINE = 16384


def _unique(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError('duplicate')
    return fields


def _reject_number(_):
    # No v1 field accepts floating-point values or non-finite literals.
    raise ValueError('number')


def parse_request(line):
    if type(line) not in (bytes, str) or len(line) > MAX_LINE:
        raise ValueError('input')
    raw = line.encode('utf-8') if type(line) is str else line
    if len(raw) > MAX_LINE:
        raise ValueError('size')
    try:
        data = json.loads(raw.decode('utf-8'), object_pairs_hook=_unique,
                          parse_constant=_reject_number, parse_float=_reject_number)
        if isinstance(data, dict) and data.get('task') in ('parallel', 'restore'):
            for field in ('lang', 'text'):
                if type(data.get(field)) is not str:
                    raise ValueError('text_fields')
                data[field].encode('utf-8')
        return data
    except RecursionError:
        raise ValueError('depth') from None


def handle(line):
    try:
        return analyze(parse_request(line))
    except (ValueError, TypeError, RecursionError):
        return dict(version=API, status='invalid_request', hypotheses=[])


def serve(stream, output):
    # Bound allocation even when a caller omits LF. Drain oversized records
    # in chunks so the tail cannot be interpreted as a second request.
    while line := stream.readline(MAX_LINE + 1):
        if len(line) > MAX_LINE:
            while line and not line.endswith(b'\n'):
                line = stream.readline(MAX_LINE + 1)
            line = b''
        print(json.dumps(handle(line), ensure_ascii=True, allow_nan=False),
              file=output, flush=True)


if __name__ == '__main__':
    serve(sys.stdin.buffer, sys.stdout)
