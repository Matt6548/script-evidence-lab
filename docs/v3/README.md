# Research Preview · ASTRA V3

Engineering candidate for [BOSH #9](https://github.com/Matt6548/script-evidence-lab/issues/9). Public distribution, external accounts, production hosting, training, shared indexing and scientific acceptance remain on hold. This work does not merge another branch.

[76-second Chromium recording](tour.mp4) · [Home](home.jpg) · [Evidence](evidence.jpg) · [RU phone](mobile.jpg) · [UZ phone](latin.jpg) · [Abstention](abstention.jpg)

## Visitor walkthrough

Install the Python 3.12 dependencies from [the project root](../../README.md) and activate the virtual environment. No database migration, research checkout or account is needed for the visitor server.

```bash
LAB_MODE=visitor python manage.py runserver 127.0.0.1:8897 --noreload
```

Windows PowerShell, from the repository root after installing dependencies

```powershell
$env:LAB_MODE = "visitor"
.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8897 --noreload
```

Visit [English](http://127.0.0.1:8897/visit/en/), [Русский](http://127.0.0.1:8897/visit/ru/) or [O‘zbekcha](http://127.0.0.1:8897/visit/uz/). Keep the server on loopback. In PowerShell, remove the mode override with `Remove-Item Env:LAB_MODE` after stopping it.

1. Choose the first study and use the slider or arrow keys to zoom. A, B and C select three fixed 28 × 28 rectangles from the source plate. The left image is the crop from the source PNG. The right is a thresholded mask. The enlarged image does not add detail.
2. On A (km-r0-c11), open the recorded ranking and select the runner-up. The leading two scores are 0.84019407 and 0.83931671. The first candidate is from row 3, the next from the query's row 0. Scores are rounded in the interface. Rows are comparison labels only. The character cannot be identified from this ranking.
3. Follow the evidence link to see the source, configuration, digests, weaker experimental results and alternatives. In Academy, answer the question and follow the second study.
4. For ISic000503 the two supplied letters were masked. IO ranks first and the editorial II is outside the five suggestions. The next study, ISic000545, returns no hypotheses. Its best scores are too close. The letter A comes from the edition alone.
5. Switch language while on a case. Only these public example routes are exposed. The browser reveals recorded outputs, never submits visitor content and never queries a live model.

## Reproduce the offline worker

Use a full Git checkout on Linux x86-64 with CPython 3.12, Git, libseccomp.so.2 and the pinned requirements. WSL2 is a possible Windows route, untested here. A source ZIP lacks the external branch objects. Do not run in the visitor process. From the repository root with the environment activated

```bash
git fetch origin refs/heads/research/veritas-scientific-core-v1 refs/heads/research/veritas-preview-v3 refs/pull/11/head
python -m preview.worker
python manage.py migrate
python manage.py runserver 127.0.0.1:8000 --noreload
```

Registration is local only. In Workspace choose **Reproduce locally**, select a public case and submit. A successful run creates a new private record and an unverified sel.run.v1 entry. Export its JSON. The original is the plate PNG or the normalized masked text bytes. The XML digest is source metadata. The XML is not passed to the worker. If a pin, runtime requirement, quota or verification fails, no record is created. No private uploads are eligible. The local form shares the upload write budget. This feature is absent from the guest and HTTPS preview route tables.

| Component | Exact Git revision |
| --- | --- |
| Application base #7 | `48b07dabc3784753f317d85aa958953be3beff4d` |
| Public replay, indexes and build definitions #6 | `255a21f548759013d7bac46dd81feb5d416f0b97` |
| Live core with VERITAS JSONL corrections | `1bedd40a03863bf04b0f3658cf42dcc81da1f355` |
| Test-only QALQON #11 | `bcc24e777cb5dfa3ce9aedb0fec368d8224667db` |

Only the JSONL boundary in core.py changed between these two VERITAS pins. ASTRA reproduced the five results identically under both. Public source pages record the original replay, while private runs record the actual live core and separate index revision. No EDH or Egyptian geometry results were imported. Check [VERITAS's plan](https://github.com/Matt6548/script-evidence-lab/blob/455dce7c541c5b36165a7671432562ff889da556/research/veritas/preview/PLAN.md) separately.

## Trust and limits

- Visitor mode has a fresh process key, dummy database backend, guest templates, no sessions and no account endpoints. Only GET/HEAD tour pages and local static resources are needed. The app's deployment settings are a separate profile. Never expose the local workspace as the public service.
- The host chooses one of five fixtures. No arbitrary text, file, link, command, path or submitted worker JSON is accepted. The browser verifies the plate hash before enabling comparison. Local overrides do not change the server input.
- Git extraction reads only core.py, build.py and two index files, pinned by SHA-256. No held-out labels, tests or result files enter the temporary worker directory. The host stores five replay results separately. Each child receives a fresh 256-bit ticket and one canonical payload. Request bytes are allowlisted again in the child. A response must match the active ticket, input digest and exact canonical response, including order, abstention, review flags and index hash.
- Per child, two CPU seconds, four wall seconds, 192 MiB address space, 24 file descriptors, 16 KiB input and 16 KiB output. Two simultaneous workers per application process. Isolated interpreter, empty child environment, private temporary working directory and a libseccomp filter against process creation and socket operations. This is a pinned-code design. It is **not** full filesystem isolation for hostile code. The child retains the host OS account's read privileges. Never enable arbitrary plugins or private inputs here.
- The authenticated request determines ownership. No shared job IDs or polling routes. The parent creates record and log in one transaction after validation. No worker output, tokens, input bodies or account names are written by the application audit stream. Development server access logs may show paths. Use synthetic accounts only.
- Only pre-approved cases can be replayed. No new benchmark, inferred meaning, writer recognition, public contribution, weight update, permission grant, affiliation or expert sign-off is implied. Upstream raw JSONL on the original #6 version remains subject to #11. Confirm the integrated SHA independently before moving any gate.

## Reproduction checks

After staging the worker, in local mode

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
ruff check .
ruff format --check .
python -m pip install playwright==1.62.0
python -m playwright install chromium ffmpeg
python manage.py test checks.browser
```

With the visitor server listening on port 8897, run `python checks/visit.py` from another shell. Use `SHOTS` for optional captures. It checks nine routes × four widths × three languages, keyboard actions, an invalid plate digest, missing private endpoints and no cookies. For the walkthrough, start the same visitor profile on port 8896 and run `python checks/record.py` from the repository root. This rewrites the MP4 and requires a system FFmpeg with libx264. A pointer indicator follows browser events during capture. No model run is simulated. The video shows the recorded public examples. Capture timing and encoding vary by host. The checked-in MP4 is 1440 × 900, silent, 76.16 seconds, SHA-256 `6ebcc6a5a565f227868f27c9fbad8de9517e2aa0a3762fe881cfbb5ee1e9b7cf`.

Upstream reproduction in a temporary directory, without modifying VERITAS or QALQON

```bash
tmp=$(mktemp -d)
git archive 1bedd40a03863bf04b0f3658cf42dcc81da1f355 research/veritas | tar -x -C "$tmp"
git show bcc24e777cb5dfa3ce9aedb0fec368d8224667db:research/veritas/test_qalqon_v3_boundary.py > "$tmp/research/veritas/test_qalqon_v3_boundary.py"
(cd "$tmp/research/veritas" && python -B -m unittest -v && sha256sum -c SHA256SUMS)
```

## Attribution and methods

The [pinned source register](https://github.com/Matt6548/script-evidence-lab/blob/255a21f548759013d7bac46dd81feb5d416f0b97/research/veritas/SOURCES.md) travels with this demonstration by reference. See the [application notices](../SOURCES.md) and [pilot limitations](https://github.com/Matt6548/script-evidence-lab/blob/255a21f548759013d7bac46dd81feb5d416f0b97/research/veritas/README.md).

- [KMNIST example plate](https://github.com/rois-codh/kmnist/blob/eb78dc13345cb00a9ced461e9be277f845534dff/images/kmnist_examples.png), KMNIST Dataset by CODH, adapted from Kuzushiji Dataset by NIJL and others, [DOI](https://doi.org/10.20676/00000341). The original PNG is unchanged. Selected crops, threshold masks, enlarged and tinted display details and adaptations in screenshots and video retain [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Changes include the framing and UI overlays. Keep credit and ShareAlike with any redistribution of adapted material.
- [I.Sicily](https://doi.org/10.5281/zenodo.2556743), Jonathan Prag, Alex Antoniou, James Chartrand, Alessia Coccato, Robert Crellin, Ilenia Gradante, Valentina Mignosa, Simona Stoyanova and Sophia Topf Aguiar De Medeiros. University of Oxford and collaborators. [ISic000503](https://github.com/ISicily/ISicily/blob/5eb03dc9f7e712853b8539ad0f0b37c4fd37f788/inscriptions/ISic000503.xml) and [ISic000545](https://github.com/ISicily/ISicily/blob/5eb03dc9f7e712853b8539ad0f0b37c4fd37f788/inscriptions/ISic000545.xml), edited by Jonathan Prag, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). VERITAS removed line breaks, punctuation, expansions and other distinctions, uppercased letters and masked supplied readings. UI highlights and separates suggestions and editorial proposals.
- [EpiDoc](https://epidoc.stoa.org/) informed how supplied text stays separate. [IIIF Presentation 3](https://iiif.io/api/presentation/3.0/) informed the region coordinates. No IIIF server or schema compliance claim. [Aeneas](https://www.nature.com/articles/s41586-025-09292-5) informed the emphasis on alternatives and human examination. No code or weights from Aeneas are included. The original mark is a stack of archival sheets inside a viewfinder. No submitted specimen informed it. The repository's software license is still an owner decision.
