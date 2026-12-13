"""Compatibility probes for the real Django form and five fixed V3 fixtures."""
import json
import sys
from pathlib import Path
import django
from django.conf import settings
from handoff import fixed_case, adapt, sha
from core import handle

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
settings.configure(INSTALLED_APPS=['django.contrib.auth', 'django.contrib.contenttypes', 'studio'],
                   DATABASES={'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': ':memory:'}},
                   SECRET_KEY='synthetic-form-check', USE_I18N=False)
django.setup()
from studio.forms import Run  # noqa: E402


def accepted(obj):
    payload = json.dumps(obj, allow_nan=False)
    form = Run({'payload': payload})
    assert form.is_valid() and form.cleaned_data['payload'] == obj


case = fixed_case()
accepted(case)
assert not Run({'payload': json.dumps(dict(case, extra=True))}).is_valid()
assert not Run({'payload': json.dumps(dict(case, evidence=[]))}).is_valid()
assert not Run({'payload': json.dumps(dict(case, schema='other'))}).is_valid()
print(django.get_version(), 'fixed case + three negative form controls OK')
if (Path(sys.argv[1])/'preview/protocol.py').exists():
    from preview.protocol import sample, canonical, CASES
    assert len(CASES) == 5
    for k in CASES:
        original, q = sample(k)
        wire = canonical(q)
        assert canonical(handle(wire)) == canonical(CASES[k]['result'])
        # The v1 adapter supports raw mask arrays, never treats plate bytes as a mask.
        source = bytes(q['mask']) if 'mask' in q else original
        record = adapt(wire, source, sha(source))
        assert record['input_sha256'] == sha(source)
        accepted(record)
        print(k, record['parameters']['status'], 'canonical+form OK')
