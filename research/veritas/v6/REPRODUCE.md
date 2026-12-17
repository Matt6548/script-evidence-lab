# Reproduce V6

Use a full checkout with LF endings and Bash on Linux x86-64. Recorded runtime was CPython 3.12.16, libjpeg-turbo 3.2.0 and the versions below. Keep caches and any owner files outside the Git checkout. No API key, browser, accelerator, network inference or database. Use an isolated environment. Only dependency and source acquisition require network access.

~~~bash
python3.12 -m venv /tmp/sel-science-v6
source /tmp/sel-science-v6/bin/activate
python -m pip install numpy==2.3.5 scipy==1.17.0 Pillow==13.0.0 scikit-learn==1.8.0
~~~

## Offline verification

Start at the repository root. The checks replay the recorded visual matrix and recompute all text predictions. The older tests include a Git blob check.

~~~bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
D=$(mktemp -d)
export D
cd research/veritas/v6
sha256sum -c SHA256SUMS
python -B -m unittest -q
python -B -W error transfer.py "$D/run"
cmp results/text.json "$D/run/text.json"
cmp results/text.jsonl "$D/run/text.jsonl"
for v in ../preview ../v4 ../v5; do
  (cd "$v" && sha256sum --quiet -c SHA256SUMS && python -B -m unittest -q)
done
~~~

15 V6 tests, 13 V3, 12 V4 and 18 V5 passed. Check the two screen fields and failure arrays before interpreting any scores. Tests validate implementation and recording, including the expected negative result.

## Full photographic run

Use the same shell. Read [rights](RIGHTS.md) first. Fetch no working trees. Allow at least 20 GB of free space if retaining the repositories together. Pinned public objects can become unavailable. Never silently substitute a newer revision. The original run streamed shallow no-checkout repositories individually and assembled their inventories in sorted project order. This command uses the same preparation function with all pins available.

~~~bash
mkdir "$D/bm"
python -B - <<'PY'
import json, os, subprocess
from pathlib import Path
from sources6 import POOL
pins = json.loads(Path('pins.json').read_bytes())
for name in POOL:
    path = Path(os.environ['D'])/'bm'/name
    subprocess.run(['git','init','-q',path],check=True)
    subprocess.run(['git','-C',path,'fetch','--no-tags','--depth=1',
                    'https://github.com/BritishMuseumDH/'+name+'.git',pins[name]],check=True)
PY
python -B sources6.py "$D/bm" "$D/cache" "$D/photos.json"
cmp photos.json "$D/photos.json"
python -B vision6.py "$D/cache" "$D/run" 4
diff -rq results "$D/run"
~~~

Optional slower distance implementation using the original V5 SciPy matcher. This reproduced all 120 score rows byte for byte. Pixel and float digests may differ across library builds. Investigate discrepancies before using regenerated records.

~~~bash
python -B - <<'PY'
import json, os
from pathlib import Path
import vision6 as v
import vision
d = Path(os.environ['D'])
images = v.load(d/'cache', json.loads(Path('photos.json').read_bytes()))
v.pairs = vision.mutual
with v.Pool(5, initializer=v.init, initargs=(images,)) as workers:
    v.lines(d/'slow.jsonl', workers.imap(v.measure, v.probes(images)))
PY
cmp results/vision.jsonl "$D/slow.jsonl"
~~~

## Private evidence check

Use separate checkouts of [#19, #20, #23 and #24](PREVIEW.md) at the exact listed revisions. Provide their absolute paths in Q19, A20, Q23 and A24. Z and T refer to the original private ZIP and TAR. Use a separate Python environment with #20 requirements installed, plus Node for the #23 navigation check. Keep the same D and V6 working directory. No visitor site runs here.

~~~bash
(cd "$Q19" && python -BS -m checks.qalqon_v5_zip --self-test && python -BS -m checks.qalqon_v5_zip "$Z")
(cd "$A20" && python -BS -m checks.v5.package "$Z" "$T" --check && python -B -m unittest -q checks.v5.test_package && python -B -m preview.export "$D/rebuilt.zip")
cmp "$D/rebuilt.zip" "$Z"
(cd "$Q23" && python -BS -m checks.qalqon_v6 "$T" "$Z")
(cd "$A24" && python -BS -m checks.v6.pages "$Z" "$D/host.zip" && python -BS -m checks.v6.academy "$D/lesson.html")
python -BS evidence6.py "$Z" "$D/host.zip" "$D/lesson.html"
~~~

These checks do not confer independent acceptance. No private artifacts committed. The public-source scientific tests above do not depend on them.
