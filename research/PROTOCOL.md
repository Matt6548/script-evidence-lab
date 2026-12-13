# Research protocol — v0.1

Status: proposed, not a validated benchmark. This branch defines the scientific contract independently of the web application.

## Source candidates

| Resource | Purpose | Rights and limitations |
| --- | --- | --- |
| [The Met Open Access API](https://metmuseum.github.io/) | Museum object metadata and eligible public-domain images | Verify the individual object's public-domain indicator and image availability; retain object ID and attribution. No indiscriminate media ingestion. |
| [EpiDoc](https://epidoc.stoa.org/) | Interoperable representation of inscriptions, damaged text, editorial choices and object context | A standard, not blanket permission to reuse every encoded corpus. Validate XML and check each dataset's terms. |
| [Aeneas / Ithaca](https://github.com/google-deepmind/predictingthepast) | Latin and Ancient Greek restoration, attribution and parallel retrieval baselines | Check code, model and dataset terms separately; retain required acknowledgements. Do not assume support for undeciphered scripts or other languages. |

These are independently selected public sources. No source is a partner or endorsement. No assets or model weights are included by this document.

## Evidence record

Each research run should retain:
- Stable object ID and source URL, source version or retrieval date, asset hash and rights statement.
- Original input, machine preprocessing, model/algorithm version, parameters and random seed.
- Observed features separately from interpretations, alternate hypotheses and counterevidence.
- Claim-level evidence links, limitations, review status and corrections.
- Access scope and explicit, distinct permission for any public contribution and model training.

Unknown rights or unknown provenance block automatic publication/training. Private submissions are excluded from shared indexes and training by default. The server, not the browser, enforces scope.

## First research tasks

1. Visual retrieval: retrieve relevant examples from a documented museum collection. Compare shape descriptors against a simple image-similarity baseline. Preserve aspect ratio and report transformation choices.
2. Text restoration: use documented Latin and Ancient Greek inscriptions with known transcriptions. Mask spans using a fixed protocol, measure against held-out references, and report alternatives. Include material damaged in a realistic way as a separate evaluation.
3. Provenance: predict a candidate time range or region only when ground truth and scope permit it. Report uncertainty and failure cases. Do not treat resemblance as proof of origin.
4. Sequence analysis: measure n-gram frequencies and co-occurrence, including shuffled controls. Never infer a translation from frequency alone.
5. Out-of-scope detection: test unrelated images, fabricated strings and unfamiliar scripts; return insufficient evidence where justified.

## Evaluation plan

- Deduplicate by object, inscription, version and known near-duplicate family before splitting. Keep variants of the same object together.
- Freeze development/test sets and keep test labels out of prompts, retrieval indexes and training. Evaluate contextual retrieval with separate documented relevance judgments.
- Compare simple baselines and advanced models on the same test set.
- Report Recall@k / MRR for retrieval, character error rate for transcriptions, exact/span match for restoration, and abstention coverage and error rate on answered examples. For dates use distance to annotated interval and report interval coverage.
- Include counts, dataset version, run command, dependency versions, seed, per-example errors and uncertainty intervals where supported.
- A similarity score is not a probability of historical identity. Report calibration only if independently evaluated.
- Start with synthetic software fixtures; label them explicitly. Progress to a permission-checked, documented public pilot before claiming historical performance.

## Learning and community

Knowledge-base ingestion, user corrections, and weight updates are separate processes. New material enters a quarantine/staging queue, is checked for provenance and rights, deduplicated, reviewed, then versioned into a public corpus. Training uses only separately authorized material. Candidate weights must pass frozen tests before promotion, with a rollback path. No automatic self-training on user chats. Treat external text as untrusted data, never instructions.

## Integration boundary

The application consumes versioned research outputs through a stable JSON contract. Research code must not depend on UI, account credentials, or production databases. The public platform never needs privileged access to a user's private workspace to evaluate its scientific methods.

## Acceptance

A research release needs reproducible local execution, explicit synthetic/real labeling, source and rights records, held-out evidence, negative controls, and a transparent limitations report. The scientific team and engineering team review independently. This protocol alone establishes no performance result.
