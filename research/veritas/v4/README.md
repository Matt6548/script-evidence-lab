# VERITAS V4 · When the photograph changes

**Internal Research Preview only. All three scientific screens and public release remain HOLD.** No change to the worker, V3, ASTRA, production or training. No user material. No historical reading, attribution or translation. Pending independent QALQON review, BOSH scope review and owner approval.

[Protocol before scoring](https://github.com/Matt6548/script-evidence-lab/commit/f7aabdd9a25b662e4cec362a94aaf10f1ff2fa83) · [input and measurement lock](https://github.com/Matt6548/script-evidence-lab/commit/718277c4983e2108dea5e3c8f351235c366ee2db) · [source rights](RIGHTS.md) · [summary](results/summary.json) · [post-score diagnostics](results/diagnostics.json) · [BOSH #14](https://github.com/Matt6548/script-evidence-lab/issues/14)

## What the preview can show

The same physical object can look different across photographs. The strict agreement rule answered 27/28 degraded copies of the reference, 9/28 different frames and 7/28 degraded different frames. It missed the 50% coverage requirement twice. No observed wrong answers among those few admissions. None of the 257 negative trials passed the dual gate. These trials share sources, so do not infer zero false-match risk.

| Cross-photo task | Raw pixel hits | Raw gradient hits | Pixel answers | Gradient answers | Dual answers |
| --- | ---: | ---: | ---: | ---: | ---: |
| Other exposure, 28 | 24 | 23 | 10 | 19 | 9 |
| Other exposure degraded, 28 | 24 | 21 | 8 | 18 | 7 |
| Same exposure degraded, 28 | 28 | 28 | 27 | 28 | 27 |

The raw columns force a top choice. Answer counts require the fixed score and margin. The dual rule additionally requires identical chosen object and turn. All admitted positive answers had the correct object. On the technical control both descriptors ranked the correct object and rotation first 28/28. The cross-photo target has no verified physical orientation.

| Negative admissions | Pixel | Gradient | Dual |
| --- | ---: | ---: | ---: |
| True object absent, clean | 0/28 | 0/28 | 0/28 |
| True object absent, degraded | 0/28 | 0/28 | 0/28 |
| Matched tiles, clean | 0/28 | 4/28 | 0/28 |
| Matched tiles, degraded | 0/28 | 1/28 | 0/28 |
| Unrelated Japanese signs | 0/145 | 3/145 | 0/145 |

Seven object clusters, 56 unique JPEG digests, four pairs per object. Gallery and query share a series. A distinct file does not guarantee independent acquisition. Similar backgrounds, silhouettes and scale may dominate. A gallery with varied objects is easier than a collection of closely related signs. Tiles test sensitivity to destroyed spatial structure. A shuffled photograph can retain object information. The sign sheet is a single source. Grid cells are approximate regions. None are linguistic ground truth.

Clean raw pixel vs gradient wins were 3 vs 2, degraded 4 vs 1. The descriptive cluster bootstrap ranges for clean top-1 were 78.6–92.9% and 60.7–96.4%. Only seven resampled query groups and a shared gallery limit interpretation. Dual gave no clean answers for brickstamp, claudiaOlympias or vespasian. Gradient assigned three unrelated cells to vespasian, brickstamp and claudiaOlympias. See [per-trial scores](results/visual.jsonl). Fold j uses entries 2j and 2j+1 in each [photo list](inputs/photos.json). A sign's object field is its zero-based grid offset. The screen has no optimized threshold or significance claim.

## Why pooled accuracy is misleading

The [EDH selection](inputs/selection.json) exhausted 39,504 numbered inputs. Of 3,040 eligible, 1,037 were over class quota and 1,808 repeated an ancient place in the EDH sets. The remaining 195 have distinct HD, TM and EDH place IDs. Five empty XML files were counted as ineligible and logged. The fixed Latin reference is 24 funerary and 10 dedication texts. Its majority baseline always returns funerary. The proxy task is recovery of a broad catalog class. No independent epigrapher labels or inference of historical kinship.

| Correct before abstention | Dedication /95 | Funerary /100 | Total /195 |
| --- | ---: | ---: | ---: |
| Majority | 0 | 100 | 100 |
| Unigram | 38 | 87 | 125 |
| TF-IDF | 29 | 87 | 116 |
| Fused top-five vote | 15 | 99 | 114 |
| Frequency, masked letter | 15 | 14 | 29 |
| Forward, masked letter | 23 | 36 | 59 |
| Combined, masked letter | 20 | 44 | 64 |

- **Function HOLD.** Selective fusion returned 118 answers, 34 wrong. For dedications 33/34 were wrong (Wilson 95% error interval 85.1–99.5%), against 1/84 funerary (0.2–6.4%). It accepted 15/95 and 22/100 shuffles. Unigram alone beat TF-IDF on 35 rows, TF-IDF alone on 26. The between-method difference in net hits comes entirely from dedications, also true on V3 (31 vs 22, 49 vs 49). No pooling across versions.
- **Restoration HOLD.** Combined alone won eight vs three for forward. All eight wins came from funerary texts and all three losses from dedications. Requiring agreement and a log-score gap left 36/50 and 24/52 answers wrong respectively. Overall 60 errors on 102 answers. Artificial one-letter masks leave known context on both sides. The forward baseline also scores letters immediately downstream of the hole with a left-to-right model. These numbers cannot validate actual damaged passages.
- **Exploratory ablation after scoring.** Replacing the fused first neighbor with the five-neighbor vote lost 26 correct dedications and gained five (36 to 15), but gained eight funerary hits without loss (91 to 99). A skewed reference is a plausible contributor, without a causal attribution. A future test should prespecify balanced references and acquisition-session separation on untouched data. Do not optimize or present this diagnostic as a fresh result.

[Text measurements](results/text.jsonl) link to [normalized editions](inputs/edh.jsonl) by HD. The shuffle field holds support counts for the negative only. Intervals are descriptive and do not account for shared formulas, geography or multiple comparisons. Source editions, museum photographs, synthetic perturbations and analytical hypotheses remain distinct. No fictional or scripture corpus was mixed in.

## Reproduce from repository root

Bash, Linux x86-64, Python 3.12.16, Pillow 13.0.0 with libjpeg-turbo 3.2.0. The recorded summaries require no external corpus checkout. Use a clean checkout and the same build for byte comparisons.

```bash
set -eu
cd research/veritas/v4
sha256sum -c SHA256SUMS
python -B -m unittest -q
python -B report.py results
python -B diagnostics.py
python -B projection.py
sha256sum -c SHA256SUMS
```

Full source reconstruction additionally needs Git and approximately 6 GB or more for public research data. Use a new directory outside the project. The following reads exact public revisions without checking out upstream programs. Run from research/veritas/v4. Network is needed only for fetching.

```bash
set -eu
D=$(mktemp -d)
export D
python -B - <<'PY'
import os, subprocess
from pathlib import Path
from cohort import EDH, KM, BM
base = Path(os.environ['D'])
sources = [('edh','epigraphic-database-heidelberg/data',EDH), ('km','rois-codh/kmnist',KM)]
sources.extend(('bm/'+k,'BritishMuseumDH/'+k,v) for k,v in BM.items())
for path, project, pin in sources:
    repo = base/path
    repo.mkdir(parents=True)
    subprocess.run(['git','init','-q',repo],check=True)
    subprocess.run(['git','-C',repo,'fetch','--depth=1','https://github.com/'+project+'.git',pin],check=True)
PY
python -B cohort.py "$D" "$D/inputs"
diff -r inputs "$D/inputs"
python -B measure.py "$D" "$D/results"
python -B report.py "$D/results"
for name in text.jsonl visual.jsonl summary.json; do cmp "results/$name" "$D/results/$name"; done
```

## ASTRA and independent checks

Only [aggregate.json](aggregate.json) is proposed for internal integration review. SHA-256 `d6e443a7891439bfb19c82b91b3f34606c0678f5df46077491c9abca916850dc`. The exporter accepts only the exact recorded summary digest and explicitly selects count fields. The three screens in order are visual, function, restoration. On negative trials report admissions, including shuffled answered counts. Keep denominators, abstentions, limitations, HOLD and source credit visible. Exclude the research directory, labels, per-trial files and photos from any visitor build. The V3 Mentuwoser exhibit remains the sole museum example approved for implementation work under #14. No app patch, network calls, hosted preview or public permission here.

Optional internal PDF with ReportLab 4.4.9 (BSD) and system DejaVu fonts, one page per language. No third-party fonts or PDF committed.

```bash
python -B brief.py /tmp/VERITAS-V4.pdf /usr/share/fonts/truetype/dejavu
```

Developer checks, from repository root. Use a full fetch and ASTRA's dependencies (Django 5.2.20 and WhiteNoise 6.12.0). The commands use disposable detached worktrees. No app branch writes. Git must have #13 and #11 objects.

```bash
set -eu
root=$PWD
tmp=$(mktemp -d)
git fetch origin work/astra-readonly-preview-v4 qa/qalqon-v4-fixed-boundary qa/qalqon-v3-worker-boundary
git worktree add --detach "$tmp/astra" 318da4ddb0b509869dc758e0618d5001cf12c532
git worktree add --detach "$tmp/qa" 0de7d6433ec22092dbaceb6f7e8681883945f6e8
v=$root/research/veritas
git show bcc24e777cb5dfa3ce9aedb0fec368d8224667db:research/veritas/test_qalqon_v3_boundary.py > "$tmp/test_boundary.py"
cp "$v/core.py" "$v/build.py" "$tmp/"
python -B "$tmp/test_boundary.py"
(cd "$v" && python -B -m unittest -q)
(cd "$v/preview" && python -B -m unittest -q && python -B benchmark.py && sha256sum -c SHA256SUMS)
(cd "$tmp/qa" && QALQON_CORE="$v/core.py" python -B -m unittest -q checks.qalqon_v4_jsonl checks.qalqon_v4_boundary)
(cd "$tmp/astra" && python -B -m preview.audit && LAB_MODE=visitor python -B manage.py check)
python -B "$v/preview/check_astra.py" "$tmp/astra"
python -B "$v/v4/check_visitor.py" "$tmp/astra"
```

Observed 12 V4 tests, 16 core, 13 V3 preview, 13 unchanged #11 and 17 QALQON V4 checks passing. All 11 V3 hashes reproduced. ASTRA audit matched BOSH, including retrospective pixel admissions 56/64 and 0/64, gradient 64/64 and 6/64 and maximum context discrepancy 6e-9. The scientific lineage pin 255a21f differs intentionally from the runtime parser pin 1bedd40a03863bf04b0f3658cf42dcc81da1f355. Five canonical fixtures, one fixed case and three negative form checks passed. Six visitor routes across RU, EN and UZ returned 200 on GET and 405 on POST in Django. No independent browser, account, infrastructure or security acceptance is claimed.
