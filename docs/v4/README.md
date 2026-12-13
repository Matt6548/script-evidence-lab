# Script Evidence Lab · Research Preview V4

**Internal read-only candidate for [BOSH #14](https://github.com/Matt6548/script-evidence-lab/issues/14).** Software acceptance, operational inference, historical performance and public deployment each require their own decision. No release, paid service, data intake, shared index or training was enabled. [Collaboration #10](https://github.com/Matt6548/script-evidence-lab/issues/10) is an invitation. No institutional endorsement is implied.

[Home](home.jpg) · [Stela](stela.jpg) · [Methods](methods.jpg) · [Russian 390 px](ru390.jpg) · [Uzbek 360 px](uz360.jpg) · [Uzbek 768 px](uz768.jpg) · [Manifest](manifest.json) · [Recorded output](results.txt)

## Try it locally

Extract the entire ZIP. Open **index.html** for English, **ru.html** for Russian or **uz.html** for Uzbek in a current desktop browser with JavaScript and Web Crypto. Keep the files together. No server, database, account or internet connection is needed for the tour. External citations and collaboration links require a connection. The ZIP stays outside the public repository.

**По-русски.** Распакуйте весь архив и откройте **ru.html**. На странице «Стела» выберите B1 и сравните два положения фрагмента. На странице «Методы» переключите группы надписей. Пороговые решения относятся ко всей выборке.

**O‘zbekcha.** Arxivni to‘liq oching va **uz.html** faylini brauzerda ishga tushiring. «Stela» sahifasida B1 ni tanlab, ikki holatni solishtiring. «Usullar» sahifasida bitik guruhlarini almashtiring. Qarorlar butun to‘plamga tegishli.

Build from the project root with Python 3.12 and the [pinned packages](../../requirements.txt). The exporter selects the visitor settings before Django starts and refuses to overwrite an existing archive. The verification command needs only the Python standard library and a trusted copy of the committed manifest.

```bash
python -m pip install -r requirements.txt
python -m preview.export Script-Evidence-Lab-V4.zip
python -S checks/verify_export.py Script-Evidence-Lab-V4.zip
```

On Windows use the same commands with `.venv\Scripts\python.exe` after creating the environment. To run only the Django walkthrough on loopback use `LAB_MODE=visitor python manage.py runserver 127.0.0.1:8897 --noreload`. In PowerShell first set `$env:LAB_MODE = "visitor"`. Open [/visit/ru/](http://127.0.0.1:8897/visit/ru/) or the corresponding en or uz route. The default local workspace and the separate HTTPS preview profile include accounts. Keep both out of any read-only hosting plan.

## What to examine

1. Open the stela. A1 stays fixed. A3, A2 and B1 are the three highest context scores among eleven candidates in one photograph. Compare the cropped details against the annotated strip and expand the complete image. Keyboard users can select a candidate with Enter or Space, move the zoom slider with the arrow keys and toggle grayscale. The map stays in the original orientation. The enlarged view uses source pixels. The 28 × 28 preprocessing was used only for the recorded comparison.
2. Toggle the quarter-turn on B1. The bird-like outline scores 0.77247855 against A2's 0.77706766. At these angles the gradient alone reverses their order. The wider region overlaps the crop. It supplies no independent corroboration. Image controls change the view only. The labels remain provisional.
3. On Methods, change the EDH filter from all texts to dedicatory and funerary subsets. The bars show first-ranked hits before abstention. The lines below show answers and errors after filtering. The decision panels retain whole-cohort denominators. The pixel diagnostic is explicitly retrospective. The Academy and prior KMNIST and I.Sicily cases remain available from the overview.
4. Check Sources. [The Met 544320](https://www.metmuseum.org/art/collection/search/544320) is a commemorative stela, accession 12.184, c. 1944 BCE. [548476](https://www.metmuseum.org/art/collection/search/548476) is separate contextual evidence for the ankh's association with life. Neither the crops nor their interpretation have museum authentication. There is no identification, translation or claim of a new reading.

## Reviewed inputs and decisions

| Input | Exact Git revision | Use |
| --- | --- | --- |
| ASTRA #12 | `b8c5a55a19b4b1ecfe57267b92f25c86e179ba13` | Branch base, existing read-only studies |
| VERITAS #6 | `255a21f548759013d7bac46dd81feb5d416f0b97` | Original five fixed outputs and local index lineage |
| Corrected producer | `1bedd40a03863bf04b0f3658cf42dcc81da1f355` | Authenticated local worker only |
| VERITAS #13 | `6d942c2bd601cb127089aed2379b3b4fc54e8d56` | Fixed stela case and V3 aggregate counts |
| QALQON #11 | `bcc24e777cb5dfa3ce9aedb0fec368d8224667db` | Unchanged parser regression |
| QALQON #15 | `0de7d6433ec22092dbaceb6f7e8681883945f6e8` | Independent test scripts rerun by ASTRA |
| VERITAS #16 | `4d6c5acc0b2eb74957dc32f83139112df241a963` | Separate internal assessment only |
| ASTRA tested checkout | `3a6ecc4b854487058ea224bc347ece876f8b9d24` | Includes screenshots, manifest and tests. Handoff documentation follows |

[Recount](../../preview/audit.py) verifies the four Git blobs from #14, compares raw counts to the summary and checks every gradient gate against rounded values. All eleven context scores agree with 0.8 × crop gradient + 0.2 × wider gradient within 6 × 10⁻⁹. A digest binds the [minimal projection](../../preview/recorded.json) to the visitor views. ASTRA also reran the #13 benchmark with the pinned prepared inputs. All tracked results and the fixed handoff matched byte for byte. Source XML reconstruction and specialist label review were outside this run.

| Frozen V3 test | First choice before abstention | Why HOLD |
| --- | --- | --- |
| Function | TF-IDF 71/120, unigram 80/120, majority 60/120 | 42 wrong among 112 answers. Shuffles admitted 33/120, limit 10%. TF-IDF alone won 18 cases, unigrams alone 27 |
| One masked letter | Both directions 42/120, forward 40/120, frequency 19/120 | 62 wrong among 100 answers, limit 25%. Exclusive wins 4 vs 2 give no superiority claim |
| Synthetic alignment | Fixed 16/64, rotated pixels and gradients each 64/64 | Only four physical objects. Gradients admitted 6/64 tile permutations, limit 5% |

Applying the gradient rule to pixels **after seeing the data** admitted 56/64 paired and 0/64 permuted examples. The scales are uncalibrated. The frozen decision stands. Mentuwoser was development material and was excluded from the four-object alignment test.

The newer [#16 handoff](https://github.com/Matt6548/script-evidence-lab/blob/4d6c5acc0b2eb74957dc32f83139112df241a963/research/veritas/v4/README.md) stays outside the tour. ASTRA regenerated the report, diagnostics and count-only projection from recorded measurements and verified 20 checksums. Aggregate SHA-256 `d6e443a7891439bfb19c82b91b3f34606c0678f5df46077491c9abca916850dc`. The dual rule answered 27/28 degraded same-frame controls, 9/28 other exposures and 7/28 degraded other exposures. No false admissions in 257 correlated controls cannot establish zero risk. Selective function errors were 33/34 for dedications and 1/84 for funerary texts. Restoration errors were 60/102. All three V4 screens remain HOLD. No pooling, new threshold, photograph transfer or fresh visual inference was performed by ASTRA.

## Archive and application boundaries

- The visitor URL table exposes a root redirect, 42 read-only routes and 14 explicit assets. It uses the dummy database, no session middleware and no static discovery. Private records, model execution, arbitrary files and form submissions are excluded. No changes to account ownership, consent, rate limits or the five-case worker allowlist.
- The [exporter](../../preview/export.py) renders a fixed list of routes with Django's in-process client. All links are relative except deliberate HTTPS citations. Each internal document and fragment is checked, including reachability from index.html. No service worker, telemetry, remote script or remote font. A restrictive meta policy disables connections and form submission. A hosted version would still need HTTP headers, including framing controls, host review and separate authorization.
- The ZIP contains 42 HTML pages, 4 design files, 2 local image constants and 3 notice files plus manifest.json. The two image scripts contain only the pinned public-source bytes encoded as data URLs for offline use. The CSS includes eight font subsets. Tests decode and compare the assets, verify the exact inventory and reject injected links, hidden extra files, duplicate names and changed bytes. There are no raw trial rows, held-out identifiers, executable worker code, source trees, accounts, uploads, logs or private images. The source panels explicitly show public provenance digests.
- Python 3.12.16, zlib 1.3.2, fixed ZIP timestamps, sorted paths and normalized modes. A clean detached checkout reproduced the same 1,178,970 bytes, SHA-256 `0555e699f9c9a117c51774ec74773de95841bb0b1bc4f40f1c4ebd14fbc0e0bb`. Manifest SHA-256 `00b9cc7fa3c05f61af46d676f024889b1843e346cb4ae80fe4ebd31065dc183c`. ZIP compression may vary between environments. Compare every payload against the reviewed Git manifest. Hashes do not establish signer identity.
- The earlier `aa8c4f6` ZIP independently reproduced by VERITAS had a different digest. Accessible names, wording and decorative arrows changed in `6cfa5bc`. Verify the new digest above for this candidate.

## Reproduction

Run the following from a full checkout in a Python 3.12 environment on Linux x86-64 with Git and libseccomp.so.2. The default test profile creates a disposable database. The browser tests require Playwright 1.62.0 with an approved Chromium binary. This run used Chromium 143.0.7499.0 selected by CHROMIUM. Browser automation used synthetic local accounts. Keep the static ZIP and tool installations outside any directory served to visitors.

```bash
git fetch origin refs/pull/6/head refs/pull/11/head refs/pull/13/head refs/pull/15/head refs/pull/16/head
python -m preview.audit
python -m preview.worker
python manage.py check
LAB_MODE=visitor python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
ruff check .
ruff format --check .
python -m pip install playwright==1.62.0
python -m playwright install chromium
python manage.py test checks.browser
```

With the visitor process already running on port 8897, in a second shell using the same virtual environment and ZIP

```bash
python checks/visit.py
python -m checks.preview_v4 Script-Evidence-Lab-V4.zip
npm install --prefix /tmp/access4 --no-audit --no-fund --ignore-scripts axe-core@4.14.1
python -m checks.accessibility Script-Evidence-Lab-V4.zip /tmp/access4/node_modules/axe-core/axe.min.js
```

Set SHOTS to an empty output directory for optional screenshots from checks.preview_v4. The six images above are from the extracted archive. The recording in docs/v3 documents the earlier interface only.

| Developer checks | Observed result |
| --- | --- |
| Django tests and authenticated Chromium scenarios | 45/45 and 4/4 passed. Includes five real local outputs, owner isolation, invalid replies and resource limits |
| Prior guest matrix | 108 layouts, rejected corrupt PNG, no cookies |
| New views, offline files, nested local HTTP | 36 + 168 + 42 layouts, zero unexpected requests or browser errors. Corrupt WebP withheld. Widths 360, 390, 768 and 1440, HTTP subpath at 390 |
| axe-core on all pages at 360 and 1440 | 84 scans, zero reported violations or incomplete rules after accessible-name fixes |
| #11 with corrected core, #15 scripts, #13 preview, #16 report | 29 including 13 unchanged regressions, 10 + 7, 13 and 12 tests passed, respectively |

The layout matrices overlap. They count renderings, not distinct URLs. The automated scan uses WCAG A and AA tags through 2.2. It provides no conformance certification. Manual assistive-technology checks, physical mobile devices, non-Chromium engines and independent QALQON acceptance remain open. The checks exercise real Linux CPU and memory limits in short-lived child processes. A sleeping test child exercises the real four-second timeout and slot recovery. The worker retains its host account's filesystem privileges and a two-slot per-process semaphore. General-purpose inference is outside scope.

### Recheck scientific and QA inputs

Use a temporary directory and detached worktree. Keep other teams' branches unchanged. The refreshed V4 report uses saved measurements. See [VERITAS](https://github.com/Matt6548/script-evidence-lab/blob/4d6c5acc0b2eb74957dc32f83139112df241a963/research/veritas/v4/README.md) for the separate full source procedure.

```bash
set -eo pipefail
root=$PWD
tmp=$(mktemp -d)
for name in boundary jsonl
do
  git show "0de7d6433ec22092dbaceb6f7e8681883945f6e8:checks/qalqon_v4_$name.py" | python -B -
done
git archive 1bedd40a03863bf04b0f3658cf42dcc81da1f355 research/veritas | tar -x -C "$tmp"
git show bcc24e777cb5dfa3ce9aedb0fec368d8224667db:research/veritas/test_qalqon_v3_boundary.py > "$tmp/research/veritas/test_qalqon_v3_boundary.py"
(cd "$tmp/research/veritas" && python -B -m unittest -q && sha256sum -c SHA256SUMS)
git worktree add --detach "$tmp/v3" 6d942c2bd601cb127089aed2379b3b4fc54e8d56
(
  cd "$tmp/v3/research/veritas/preview"
  python -B -m unittest -q
  python -B benchmark.py
  python -B handoff.py --fixed-case > "$tmp/case"
  cmp results/met-544320.json "$tmp/case"
  git diff --exit-code -- results
  sha256sum -c SHA256SUMS
)
git worktree remove "$tmp/v3"
mkdir "$tmp/current"
git archive 4d6c5acc0b2eb74957dc32f83139112df241a963 research/veritas | tar -x -C "$tmp/current"
(
  cd "$tmp/current/research/veritas/v4"
  python -B -m unittest -q
  python -B report.py results
  python -B diagnostics.py
  python -B projection.py
  sha256sum -c SHA256SUMS
  sha256sum aggregate.json
  python -B check_visitor.py "$root"
)
```

## Dependencies, licenses and credits

[Bundled notices](../../preview/notices.txt) · [application sources](../SOURCES.md) · [prior study credits](../v3/README.md) · [VERITAS source register](https://github.com/Matt6548/script-evidence-lab/blob/6d942c2bd601cb127089aed2379b3b4fc54e8d56/research/veritas/preview/SOURCES.md)

| Material | Rights and use |
| --- | --- |
| The Met, New York, Gift of Edward S. Harkness, 1912 | [Open Access](https://www.metmuseum.org/hubs/open-access), CC0 1.0. The existing WebP derivative is displayed, cropped, marked, enlarged, rotated or shown in grayscale. Four other objects contribute aggregate counts only |
| CODH KMNIST and NIJL sources | [CC BY-SA 4.0](https://github.com/rois-codh/kmnist), plate and adapted masks retain ShareAlike |
| I.Sicily, Jonathan Prag and collaborators | [CC BY 4.0](https://isicily.org/how-to/), normalized editions with editorial proposals masked, compared and credited |
| Heidelberg Academy, EDH | [CC BY-SA 4.0](https://github.com/epigraphic-database-heidelberg/data), selected and transformed records summarized in aggregate. Preserve attribution and ShareAlike on adaptations |
| IBM Plex Sans 5.3.1 and Source Serif 4 5.3.2 via Fontsource | Unchanged WOFF2 subsets and original [Plex](../licenses/ibm-plex-sans.txt) and [Serif](../licenses/source-serif-4.txt) OFL 1.1 notices |
| Build and local workspace | Django 5.2.20, asgiref 3.13.0, pycparser 3.12, sqlparse 0.6.1 (BSD family), Pillow 13.0.0 (MIT-CMU), cffi 2.1.0 (MIT-0), argon2-cffi 25.1.0 and bindings 26.2.0, Gunicorn 27.0.1, WhiteNoise 6.12.0 and Ruff 0.17.7 (MIT). Installed separately |
| Test tooling only | [Playwright](https://github.com/microsoft/playwright-python) 1.62.0 (Apache-2.0) and [axe-core](https://github.com/dequelabs/axe-core) 4.14.1 (MPL-2.0). Neither browser nor scanner is redistributed |

Coordinates follow [W3C spatial fragments](https://www.w3.org/TR/media-frags/) and [IIIF Presentation](https://iiif.io/api/presentation/3.0/) conventions. No claim of IIIF conformance. The archived viewer uses native Canvas for the two fixed images and HTML meters for counts. No additional runtime vendor package, model or API is needed. Browser checks deliberately block external navigation. GitHub source references were checked separately. The two DOI references were cross-checked against project citations, without a live end-to-end redirect test. Repository-wide licensing remains an owner decision.
