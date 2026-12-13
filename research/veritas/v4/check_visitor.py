"""Optional offline comparison with ASTRA's V4 Django visitor templates."""
import os
from pathlib import Path
import sys

os.environ.update(DJANGO_SETTINGS_MODULE='platformlab.settings', LAB_MODE='visitor')
sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import django  # noqa: E402
django.setup()
from django.test import Client  # noqa: E402
from django.conf import settings  # noqa: E402
from preview.views import RECORD  # noqa: E402

assert not settings.DATABASES['default'].get('NAME')
assert RECORD['pin'] == '6d942c2bd601cb127089aed2379b3b4fc54e8d56'
client = Client(HTTP_HOST='localhost')
for lang in ('ru', 'en', 'uz'):
    for page in ('museum', 'methods'):
        path = f'/visit/{lang}/{page}/'
        r = client.get(path)
        assert r.status_code == 200 and r['Content-Language'] == lang
        assert 'noindex' in r['X-Robots-Tag'] and not r.cookies
        assert b'<form' not in r.content and b'HD046382' not in r.content
        assert (b'544320' if page == 'museum' else b'120') in r.content
        assert client.post(path, {}).status_code == 405
        print(path, 'GET 200, POST 405')
