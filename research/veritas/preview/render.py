"""Render a closed, offline exhibit using only the verified Met image and real V3 runs."""
import base64
import io
import json
import sys
from pathlib import Path

from PIL import Image
from geometry import REGIONS, region, MUSEUM
from handoff import fixed_case, checked_image, HERE


def encoded(im, kind='PNG'):
    buf = io.BytesIO()
    im.save(buf, format=kind, quality=92)
    return 'data:image/'+kind.lower()+';base64,'+base64.b64encode(buf.getvalue()).decode()


def render(path):
    im = Image.open(io.BytesIO(checked_image())).convert('RGB')
    runs = fixed_case()
    if runs != json.loads((HERE/'results/met-544320.json').read_bytes()):
        raise ValueError('fixed run drift')
    crops = {}
    for key, _, x, y, w, h in REGIONS:
        raw = im.crop((x, y, x+w, y+h))
        if raw.convert('L').tobytes() != region(key).tobytes():
            raise ValueError('crop mismatch')
        crops[key] = dict(photo=encoded(raw), gray=encoded(region(key)), xywh=[x, y, w, h])
    im.thumbnail((600, 1150), Image.Resampling.LANCZOS)
    html = (HERE/'exhibit.template.html').read_text(encoding='utf-8')
    data = dict(crops=crops, run=runs, credit=MUSEUM[0]['creditLine'])
    html = html.replace('__IMAGE__', encoded(im, 'JPEG')).replace(
        '__DATA__', json.dumps(data).replace('<', '\\u003c'))
    path.write_bytes(html.encode())


if __name__ == '__main__':
    render(Path(sys.argv[1]))
