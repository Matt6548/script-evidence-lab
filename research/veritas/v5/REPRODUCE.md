# Reproduction checklist

Full Git checkout with LF line endings, Bash, CPython 3.12.16 Linux x86-64, Git, NumPy 2.3.5, SciPy 1.17.0 and Pillow 13.0.0 (libjpeg-turbo 3.2.0). The image measurements are sensitive to JPEG decoding and floating-point kernels. A byte match is expected for the recorded environment. Investigate differences before attributing them to scientific changes. No GPU, database, HTTP service or keys. The 18 local V5 tests include a V4 Git blob check, so keep the Git metadata.

## Fast offline check

From the V5 repository root with dependencies available, leave the shell in research/veritas/v5 for subsequent commands.

```bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
root=$PWD
D=$(mktemp -d)
export D
cd research/veritas/v5
sha256sum -c SHA256SUMS
python -B -m unittest -q
python -B latin.py development "$D/run"
cmp results/calibration.json "$D/run/calibration.json"
python -B latin.py test "$D/run"
cp results/visual.jsonl "$D/run/"
python -B summarize.py "$D/run"
for f in development.jsonl calibration.json test.jsonl summary.json; do
  cmp "results/$f" "$D/run/$f"
done
```

This recomputes text and replays visual scores. Do not evaluate test until the fixed development calibration has matched the recorded file in an independent replication. No score is fitted on test. The following complete rebuild uses a new directory and checks all inputs first.

## Full public source reconstruction and measurement

Allow at least 8 GB free outside the repository. Fetch only pinned public data. In the original run the source snapshots were shallow no-checkout clones at these commits. Exact SHA fetch below avoids relying on the future state of the default branches.

```bash
python -B - <<'PY'
import json, os, subprocess
from pathlib import Path
from collect import EDH
base = Path(os.environ['D'])
sources = [('edh', 'epigraphic-database-heidelberg/data', EDH)]
sources.extend(('bm/'+k, 'BritishMuseumDH/'+k, v) for k,v in json.load(open('pins.json')).items())
for dest, name, pin in sources:
    target = base/dest
    target.mkdir(parents=True)
    subprocess.run(['git','init','-q',target],check=True)
    subprocess.run(['git','-C',target,'fetch','--depth=1','https://github.com/'+name+'.git',pin],check=True)
PY
python -B collect.py "$D" "$D/inputs"
diff -r inputs "$D/inputs"
python -B latin.py development "$D/full"
cmp results/development.jsonl "$D/full/development.jsonl"
cmp results/calibration.json "$D/full/calibration.json"
python -B latin.py test "$D/full"
python -B vision.py "$D" "$D/full"
python -B summarize.py "$D/full"
for f in test.jsonl visual.jsonl summary.json; do cmp "results/$f" "$D/full/$f"; done
```

Observed full input reconstruction matched. Two measurements from distinct checkouts agreed on development, calibration, 44 test pairs and 164 visual trials. First local run took 0.85 s for the text test including calibration validation and 46.19 s for image processing and matching. These are single-run wall times on this environment.

## Review frozen software and reproduce #18

Requires full upstream history including #13 and the referenced remote branches. Use detached worktrees. Follow ASTRA's pinned requirements for the software check. In this run the visitor-only imports used Django 5.2.20, WhiteNoise 6.12.0, asgiref 3.13.0, sqlparse 0.6.1 and zlib 1.3.2. No local account service, hosting or exposure to user requests.

```bash
git fetch origin work/astra-readonly-preview-v4 qa/qalqon-v3-worker-boundary qa/qalqon-v4-fixed-boundary qa/qalqon-v5-static-artifact
git -C "$root" worktree add --detach "$D/astra" 93f510cb353f2b9f587fcd5c2fa31d16bbb98e3a
git -C "$root" worktree add --detach "$D/qa" 0de7d6433ec22092dbaceb6f7e8681883945f6e8
git -C "$root" worktree add --detach "$D/qa5" 3e7dbbf0d4093944ec14414a91d8ede5d69ab36b
(cd "$D/astra" && python -B -m preview.export "$D/a.zip" && python -B -m preview.export "$D/b.zip" && python -S checks/verify_export.py "$D/a.zip")
cmp "$D/a.zip" "$D/b.zip"
(cd "$D/qa5" && python -B -m checks.qalqon_v5_zip --self-test && python -B -m checks.qalqon_v5_zip "$D/a.zip")
python -B audit.py "$D/a.zip" "$D/astra" "$D/audit.json"
cmp results/audit.json "$D/audit.json"
(cd "$D/astra" && LAB_MODE=visitor python -B manage.py check && python -B -m preview.audit)
python -B ../preview/check_astra.py "$D/astra"
python -B ../v4/check_visitor.py "$D/astra"
(cd "$D/qa" && QALQON_CORE="$root/research/veritas/core.py" python -B -m unittest -q checks.qalqon_v4_boundary checks.qalqon_v4_jsonl)
mkdir "$D/regression"
git -C "$root" show bcc24e777cb5dfa3ce9aedb0fec368d8224667db:research/veritas/test_qalqon_v3_boundary.py > "$D/regression/test_qa.py"
cp ../build.py ../core.py "$D/regression/"
(cd "$D/regression" && python -B -m unittest -q)
(cd .. && python -B -m unittest -q)
(cd ../preview && python -B -m unittest -q && sha256sum -c SHA256SUMS)
(cd ../v4 && python -B -m unittest -q && sha256sum -c SHA256SUMS)
```

To compare a private handoff locally use cmp against a.zip and the same #19 checker. Never commit the archive or its private location. Developer executions passed 18 V5, 12 V4, 13 preview, 16 core, 13 unchanged #11, 17 #15 and 11 #19 synthetic methods, 100 total. These include regression overlap. The #19 actual ZIP run is separate. Six visitor routes (museum and methods in EN, RU and UZ) produced GET 200 and POST 405. Five canonical fixtures, one fixed form and three negative controls passed. No claim of a new full browser, local account or accessibility acceptance.

Optional private briefing uses ReportLab 4.4.9 and system DejaVu fonts. Both the #17 image and the summary must match the embedded digests.

```bash
python -B brief.py "$D/astra" /usr/share/fonts/truetype/dejavu "$D/VERITAS-V5.pdf"
```
