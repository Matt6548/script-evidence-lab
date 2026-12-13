# VERITAS scientific core v1

**Decision for BOSH and QALQON · research preview only, independent review pending**

This offline pilot ranks text and shape neighbors, proposes missing spans, and tests character order. It implements parts of the [proposed evidence protocol](https://github.com/Matt6548/script-evidence-lab/blob/3381e2ca5aab477f62ae82bd9cb38326a88ff333/research/PROTOCOL.md) without merging that branch. It cannot identify a historical object, infer a language from an image, translate a sign, or date an inscription. No production integration, model download, account access or user training.

## Reproduce

From the repository root in Bash or Git Bash, using CPython 3.12.16 as tested on Linux. Evaluation and inference need only the standard library. The evaluation overwrites its own four local result files. Every path below is relative to this directory after the first command.

```sh
cd research/veritas
python -B -m unittest -v
python -B evaluate.py
sha256sum -c SHA256SUMS
python -B graph.py > /tmp/veritas-edges.jsonl
printf '%s\n' '{"version":"veritas.v1","task":"parallel","lang":"la","text":"VIXIT ANNIS"}' | python -B core.py
```

Use [SOURCES.md](SOURCES.md) to regenerate all five data files. See [RESEARCH.md](RESEARCH.md) for external methods, rights boundaries and experiments to prioritize. On Windows with no sha256sum, rerun the unit tests after evaluation. The pin test checks the same bytes. Use a UTF-8 environment and LF checkouts. Results depend on the stated Python version, including its Unicode tables and pseudo-random generator.

## What was measured

The test set contains 18 Latin and 20 Greek scholarly editions from I.Sicily and 100 historical character samples from one KMNIST example plate. The respective reference collections contain 73 editions and 190 samples. Eleven further inscriptions with editorial supplements remain **unscored**. Within each experiment the ranking inputs exclude test labels, test rows and supplied readings. Labels enter the stratified sampling process and offline scoring. See the [summary](results/summary.json) for per-language results and the [trials](results/trials.jsonl) for all 642 method-query pairs. These are repeated comparisons on the same samples.

| Full ranking before abstention | Top 1 | Wilson 95% | Hit@5 | MRR | Comparator top 1 |
| --- | ---: | ---: | ---: | ---: | --- |
| Same editorial function, TF-IDF | 32/38 | 69.6–92.6% | 100% | .921 | Unigrams 29/38, majority 24/38 |
| One letter, both directions | 16/38 | 27.9–57.8% | 71.1% | .570 | Frequency 7/38, forward 19/38 |
| Two letters, both directions | 8/38 | 11.1–36.3% | 39.5% | .295 | Frequency 0/38, forward 8/38 |
| Same plate row, gradient + topology | 71/100 | 61.5–79.0% | 87% | .787 | Pixels 66/100, gradients 72/100 |

Hit@5 asks whether any relevant reference occurs in five candidates. Mean Recall@5 counts the fraction of *all* relevant references recovered per query, 20.68% for function and 14.58% for row. MRR uses the first relevant rank. Character error rates for the two masked tasks were 57.9% and 61.8% on missing letters only. With widths one and two, Hamming and unit-cost Levenshtein distances coincide.

| ASTRA policy after abstention | Answered | Wrong among answers |
| --- | ---: | ---: |
| Parallel | 34/38 | 6/34 |
| One letter | 32/38 | 18/32 |
| Two letters | 31/38 | 23/31 |
| Shape | 100/100 | 29/100 |

The simple alternatives deserve equal attention. Against pixels the combined shape method gained 18 cases and lost 13 (paired exact McNemar p=.473). TF-IDF gained eight cases and lost five against unigrams (p=.581). Neither advantage is established. For one letter the forward factorization had three more hits than the combined score. Preserve these comparisons on fresh samples before selecting a model. Tests are exploratory, two-sided for paired wins and losses, with no multiplicity adjustment. Wilson intervals assume independent observations. Shared formulas, edition conventions and unknown scribal families can make them optimistic.

## Methods and failure analysis

1. **Text retrieval.** Rank only within the declared language by cosine on character 2–4-grams, sublinear TF and smoothed IDF fitted on references. Broad function agreement uses funerary versus dedication (including votive). It is a coarse proxy with two categories. There are no expert relevance judgments for individual pairs. Five of six errors were dedications retrieved as funerary. For example, ISic003003 and ISic000131 begin with MANTONIUS despite different functions. Formula, personal name and length can dominate the comparison.
2. **Missing sequence.** Mask one deterministic internal span of each width per test record. The start is three plus the SHA-256 integer of `veritas-1:<id>:<width>` modulo (length − width − 5). Enumerate all completions. From a uniform base, recursively smooth each next-letter count with four pseudo-observations from the shorter suffix, through order three. Sum log scores over the span and up to three subsequent known letters. Average this score with the reverse-direction analogue. The forward ablation still sees evidence from the right flank. The frequency baseline uses order zero. Synthetic loss has known length and clean context. In [actual losses](results/gaps.jsonl) ten cases received candidates and one abstained. ISic001047 agrees with the proposed Ρ, while ISic000503 ranks IO first and omits the editors' II from its first five. Agreement cannot establish what was on the stone.
3. **Visual retrieval.** Comparisons preserve square crop geometry. Pixel cosine is the baseline. Central differences vote into unsigned orientation bins with spatial interpolation over 4 by 4 cells. L2-normalize each cell and the resulting 128-vector. Combine 90% gradient cosine with 10% reciprocal of one plus L1 distance between ink-component and hole counts. Ink uses eight neighbors, background four, minimum component area three. The row is a proxy for the kana class. Candidate IDs contain row numbers for audit. They are used only for deterministic tie resolution and lookup. Rows 1 and 2 each matched row 6 incorrectly twice. The gradient-only ablation slightly exceeded the combined method. There is no support for interpreting a topological match as common origin.
4. **Order diagnostic.** Estimate pooled within-record conditional bigram entropy on the test set, never spanning record boundaries. Independently permute each sequence 199 times, preserving its single-letter inventory. Latin yielded 3.183 bits versus 3.664 mean shuffled and Greek 3.153 versus 3.648. Both lower-tail Monte Carlo values are .005 with the plus-one correction. This indicates local order under a restricted null. Repeated formulas and editorial normalization also create order. It cannot establish linguistic meaning.

### Controls and change history

[Control records](results/controls.jsonl) include ten exact self-queries (10/10 first), excluded from all reported test scores. Eight of 38 within-text shuffles and one of eight fabricated or unrelated strings returned neighbors, including a modern English sentence. The initial visual policy admitted 20/20 random masks and 2/5 simple patterns. After seeing this failure, we restricted ink adjacency, large component count and border fraction to their individual reference-set ranges. The same 20 and five controls then all abstained. We reran both policies on those controls. A fresh batch with density drawn from .08–.45 returned 1/100 noise matches and **9/9 synthetic rings**. The revised gate was devised after the initial evaluation. Its performance on the original examples is exploratory. It still accepts structured distractors. Keep this strictly a neighbor search and require manual review. No automated reading, acceptance or publication.

## ASTRA integration

Run `python -B core.py` in a private worker. One UTF-8 JSON object per line in and one JSON response per line out. Limit input to 16,384 bytes at the caller before buffering. Reject duplicate keys and enforce authentication, quotas and account isolation upstream. Use the following synthetic examples for smoke tests.

```json
{"version":"veritas.v1","task":"parallel","lang":"la","text":"VIXIT ANNIS"}
{"version":"veritas.v1","task":"restore","lang":"la","text":"VIXIT ANN?S HIC"}
{"version":"veritas.v1","task":"restore","lang":"grc","text":"ΦΙΛΕΧΡ?ΣΤΕΧΑΙΡΕ"}
```

For shape use exactly `version`, `task` set to `shape`, and `mask` with 784 row-major binary integers, 1 for ink. This local reference self-query exercises the complete wire format.

```sh
python -B -c "import core,json;print(json.dumps(dict(version=core.API,task='shape',mask=core.unpack(core.read('kmnist')[0]['bits']))))" | python -B core.py
```

Only la and grc are supported. Text uses up to 512 input characters and 8–200 normalized letters or placeholders. Use three or more letters on both sides of a single internal ? or ?? for restoration. Greek diacritics, whitespace and selected punctuation are discarded. Retain the private original separately. Offsets apply only to normalized text. Require at least three distinct letters, four intact adjacent pairs and at least half the pairs attested. Rank thresholds are .08 for parallels, .60 for shapes with 20–500 ink pixels and a structural check, and .25 log-score margin for restoration. These are heuristic screening values.

Branch on `status`. For `invalid_request` fix the envelope. For `insufficient_evidence` show the reason and no hypotheses. For `candidates` show at most five provisional reference IDs or proposed spans, method, limitations and the review requirement. Scores rank candidates within one query. Never render them as probabilities. Join reference IDs against the corresponding pinned index. For span evidence, cite the index digest and preserve the normalized mask. No query is written by this module. Responses can contain private normalized text. Do not log or share them. Test data, results and gate files must stay outside serving indexes. The two modalities have different provenance and no paired objects. No joint multimodal score is defined.

### Audit with BOSH

`graph.py` emits reference-only catalog edges with their source URLs. `evaluate.py --gate` emits one pending record per data line, including the SHA-256 digest of that line without its newline. This is a metadata handoff. All four operational permissions are false. The following check requires the BOSH commit in your local Git object store and Node (tested 24.24.0). It reads that commit without changing branches.

```sh
git show d77a0ca362b7b98e131f9071595bfeffea7e311d:integration/evidence-gate/gate.mjs > /tmp/veritas-gate.mjs
python -B evaluate.py --gate | node check_gate.mjs /tmp/veritas-gate.mjs
```

Expected 412 × 4 denials. No positive permission, independent expert sign-off or live security property is implied. QALQON should independently check deduplication, record rights, editorial exclusions, plate alignment, unseen structured distractors and the private worker boundary. Future acceptance requires new collections with verified object or manuscript groups.
