# VERITAS V3 · independent research preview

**Local research only. All three scientific screens remain on HOLD.** The task is to compare evidence for a known form and expose misleading similarities. There is no automated reading, dating, translation or identification. BOSH, QALQON and owner decisions remain outstanding. No training, public accounts, deployment, or new shared index.

## Guided case for ASTRA

1. Open the locally generated Mentuwoser exhibit. The red rectangle on the complete stela is the query. The green rectangle shows the candidate location. The Met, accession 12.184, dates the object to about 1944 BCE and describes its commemorative context. The upper loop and crossbar are consistent with the ankh form. The association with life comes from a [separate museum explanation](https://www.metmuseum.org/art/collection/search/548476). The exact crop label is our provisional annotation. The museum has not reviewed it.
2. Compare the first two candidates, A3 and A2. Both show a loop and stem. Inspect the grayscale input and enlarge it. In the visitor view, scores are calculated by the offline producer at build time. Changing presentation does not run inference.
3. Select the third candidate B1. Its original outline resembles a bird. Align the candidate by a 90° counterclockwise turn. Its combined similarity of .7725 approaches A2 at .7771 despite the different form. Alignment is a hypothesis about geometry. It supplies no linguistic evidence.
4. Expand the method and source panels. Keep this record in the read-only fixed collection. The three on-screen comparisons are a subset of the [full 11-candidate record](results/met-544320.json). No external images, scripts or fonts load. Only deliberate source-link navigation needs the internet.

## Reproduction

Use a full Git checkout with the ASTRA #7 Git object available. With a shallow clone, first fetch the named upstream branches. The EDH dump is only needed for source reconstruction. CPython 3.12.16, Pillow 13.0.0, Linux x86-64 and Node 24.24.0 were used locally. Use the same Pillow build for byte-for-byte WebP decoding. No GPU, API key, database or model checkpoint. From the repository root in Bash or Git Bash:

```sh
git fetch origin work/astra-platform-v1 work/astra-research-preview-v3 qa/qalqon-v3-worker-boundary
cd research/veritas
python -B -m unittest -v
python -B evaluate.py
sha256sum -c SHA256SUMS
cd preview
python -B benchmark.py
python -B handoff.py --fixed-case > results/met-544320.json
sha256sum -c SHA256SUMS
python -B -m unittest -v
python -B render.py /tmp/VERITAS-Mentuwoser.html
node ui_check.mjs /tmp/VERITAS-Mentuwoser.html
```

The last command tests nine rendered-data and control combinations with mock elements. It does not inspect a browser layout. Optional browser coverage requires Playwright and a working, trusted local Chromium. The system browser launcher here lacked its executable and the separate cloud browser could not reach loopback. No browser or screenshot PASS is claimed.

```sh
CHROMIUM=/path/to/approved/chromium python -B browser_check.py /tmp/VERITAS-Mentuwoser.html
```

The original worker tests and [QALQON #11](https://github.com/Matt6548/script-evidence-lab/pull/11) must both stay intact. This replay copies the exact test file beside the producer because it also starts the CLI relative to its own path. To check ASTRA use the matching Django environment. No migration or live account is involved.

```sh
work=$(mktemp -d)
cp ../core.py ../build.py "$work/"
git show bcc24e777cb5dfa3ce9aedb0fec368d8224667db:research/veritas/test_qalqon_v3_boundary.py > "$work/test_qalqon_v3_boundary.py"
python -B "$work/test_qalqon_v3_boundary.py"
git archive 702a57128f1dceaa16676ad4af9cea81dba6e2d8 preview studio | tar -x -C "$work"
python -B check_astra.py "$work"
```

## Results and decisions

[Pre-score plan](https://github.com/Matt6548/script-evidence-lab/commit/f1e70384fd46201eabd3c5fac6a1bc88eb2154d5) · [development crop correction before scoring](CORRECTION.md) · [machine-readable results](results/summary.json) · [source register](SOURCES.md).

| Task | Simple methods | Candidate and control | Screen |
| --- | --- | --- | --- |
| Same broad function in external Latin editions | Majority 60/120, unigram 80/120 | TF-IDF 71/120, permutation acceptance 33/120 | HOLD |
| One hidden letter | Frequency 19/120, forward 40/120 | Combined 42/120, wrong on 62/100 answered | HOLD |
| Patch and quarter-turn registration | Fixed 16/64, pixels with rotation 64/64 | Gradients with rotation 64/64, false acceptance 6/64 | HOLD |

**Text transfer.** The 34 Latin reference editions remain in I.Sicily, 24 funerary and 10 dedication. All external cases come from another publisher. A correct retrieval has the same broad editorial function. The mapping of Weihinschrift to dedication is a proxy. There are no independently adjudicated semantic parallels. TF-IDF returned 49/60 correct funerary neighbors and 22/60 correct dedications, while unigrams returned 49 and 31. Its object-level 95% Wilson interval is 50.2–67.5%. It answered 112 cases and made 42 mistakes among them. Within-record shuffles preserve letter counts and length. They passed the v1 screen 27.5% of the time against a 10% ceiling. [Per-object ranks](results/text.jsonl) include the control decision and exact hidden position.

The restoration top-one interval is 27.1–43.9%. The top five include the masked character on 68.3% of cases. On the full test set, normalized micro and macro CER both equal .65. This is a single artificial loss with known width. The combined model's 62% conditional error exceeds the 25% ceiling despite 83.3% coverage. The weak transfer and high error support expert review and explicit abstention. Do not infer a historical reading from them.

**Image geometry.** Preserve aspect ratio. Center a resized luminance crop on its mean background. Compute the v1 unsigned gradient descriptor on grayscale instead of the v1 binary gallery. Compare cosine within the crop and within a larger frame extending by 30% of the longer side per edge. The wider frame includes the center. Its contribution is 20%, so it is not independent evidence. No contextual language model is involved. [Development trials](results/stela.jsonl) exclude the query region. At the original orientation, pixel matching gave 9/12 and both gradient variants 12/12. With rotation search even pixels recovered the appearance group for all 36 rotated variants. These are repeated views of one deliberately annotated example. Context showed no gain here.

[Matched registration controls](results/geometry.jsonl) are a different test. The four physical objects were excluded from development. Each object has its own known reference patches for within-object registration. Positive queries use blur and displacement after rotation. Gradient and centered pixel cosine both retrieved every paired transform. In the negatives the shuffled 32 × 32 tiles preserve each 128 × 128 patch histogram exactly. Six of 64 negatives passed the fixed .80 score and .04 margin check (9.375%, target at most 5%). By object, acceptance was 1/16, 4/16, 0/16 and 1/16 for 322006, 322595, 324407 and 327384. The four-object bootstrap interval for positive accuracy collapses to [1, 1] because every observed object had perfect registration. It cannot bound generalization to new material. There are only four independent visual groups. A second photograph or a new script may behave very differently.

**Scoring agreement.** Unique IDs and complete relevance judgments are required. Same-region rotations are consolidated before scoring the stela. Registration instead ranks distinct patch-angle pairs. Ties resolve by ascending ID and then angle. MRR uses the full first relevant rank and every query including abstentions. Hit@5 measures any relevant result. The majority rule is a class prediction only. No case carries zero known relevant references. No empty or ambiguous transcription is assigned an error rate. Per-class results and all threshold decisions are retained. No stopping or tuning by observed accuracy.

### V1 remains visible

[Original report and limits](../README.md) · [unchanged results](../results/summary.json). In the earlier split retrieval had 32/38 proxy hits. Single-letter forward-only achieved 19/38 versus combined 16/38. Two-letter combined achieved 8/38. Gradients alone achieved 72/100 versus combined 71/100. All nine synthetic rings returned candidates. Different corpora, galleries, metrics and paired tasks prevent a direct improvement claim.

## Worker and integration boundary

The separate [producer patch](https://github.com/Matt6548/script-evidence-lab/commit/1bedd40a03863bf04b0f3658cf42dcc81da1f355) repairs the JSONL boundary. Old #6 produced 16 failing assertions across the 13 independent methods. The new producer passed 13/13 plus the original 16 tests. The version string stays veritas.v1 because successful payloads are unchanged. The new core.py SHA-256 is `79621622a2fe0eac7ea7fae413f40ca653ea41632f2b35b84fcda1671757d1f6`. ASTRA must explicitly review and update its independent pin before adopting it. No changes were made to its files. All five canonical fixed responses matched ASTRA 702a571 byte for byte under its canonical serializer. This does not authorize arbitrary inference.

| Source | sel.run.v1 mapping | Restriction |
| --- | --- | --- |
| Fixed case | `input_sha256` binds the checked #7 WebP, parameters include pixel boxes, patch hashes, algorithm, angles, constituent scores, all ranks and source revision | Fixed original only, no browser-supplied metadata |
| Exact private text | `adapt(wire, original, expected)` binds raw request and UTF-8 bytes, normalized hash, language, index, worker, method and status | Trusted host must supply authorized original and digest, never trust a client digest |
| Binary mask | Only a canonical 784-byte 0/1 original is accepted by adapt | Cannot bind a PNG or WebP through this helper. Use ASTRA's explicit image-to-mask lineage for its own plate |
| Insufficient evidence | No hypotheses, explicit reason, review pending | Never convert a failure into a reading |

The adapter recomputes locally. It does not authenticate, insert records, accept arbitrary subprocess results or set permissions. Private candidate outputs still require the same protections as inputs. Enforce upstream timeouts, bounded resources, account isolation, trusted input derivation, review and consent. The demonstration has no upload path. The CLI refuses duplicate keys, wrong field types, nonfinite numbers and oversized input. The line limit includes its newline. Direct Python `analyze` remains an internal function for typed data. The fixed response and adapters are proposals only. Independent permission and authenticity review is outstanding.
