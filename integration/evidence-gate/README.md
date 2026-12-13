# Evidence Gate — integration proposal v1

Status: reference prototype; not production authorization. Independent review required.

## Purpose
A shared, deterministic metadata gate for ASTRA's application and VERITAS's scientific pipeline. It separates public display, shared retrieval indexing, model training and historical benchmark admission. An eligible_for_review response never authorizes publication, ingestion, training or access.

## Input contract
The service must assemble the record from trusted, versioned server-side catalog and review records, not accept these fields as authoritative assertions from a browser, uploaded document, model, or user.
- schema_version: integer 1
- record_id, source_ref, catalog_revision, rights_ref, review_ref: nonblank references
- asset_sha256: lowercase 64-character SHA-256 hex digest of the intended immutable asset
- scope and lineage_scope: public or nonpublic/unknown; only public passes
- evidence_class: historical, scholarly, religious, fictional, synthetic; unknown held
- provenance_status, rights_status: verified to pass; revoked rights deny
- review_status: accepted to pass; rejected denies
- permissions: separate explicit booleans for public_display, shared_index, model_training, historical_benchmark
- training_authorization: explicit true required for training, derived from an independently recorded rights/consent decision
- reference_status: verified required for historical benchmark, along with historical evidence class

Unknown/missing required inputs fail closed. Rights checks must reflect the exact intended use, including derivative assets and user consent, not blanket license assumptions. The caller must verify the digest against actual bytes, resolve each reference, verify the underlying rights, compute transitive lineage and check revocation against current authoritative records. Evidence class is descriptive, not a truth label.

## Outputs
deny: prohibited or malformed. hold: missing verification. eligible_for_review: metadata prerequisites satisfied only. No output grants access or claims historical correctness. No user content is persisted or transmitted by the function.

## Integration responsibilities
ASTRA: server-only call sites, authentication, resource authorization, account isolation, trusted metadata generation, audit logs without raw private data, transactional recheck before action, revoke/remove indexed material. Do not expose a public endpoint that can approve caller-supplied metadata.
VERITAS: document provenance and rights, distinguish synthetic and historical data, provide immutable asset identifiers, classify evidence and record benchmark reference verification. Keep test labels out of training/retrieval and independently review group splits.
QALQON: attack malformed input, forged metadata, lineage laundering, revocation races, cross-account access, and benchmark leakage. The gate cannot enforce these by itself.
BOSH: own versioned integration interface; resolve changes through separate reviewed PRs.

## Reproduction
From repository root with Node.js 22 or compatible newer version:

    node --test integration/evidence-gate/gate.test.mjs

33 assertions executed against the same function and fixtures in a JavaScript isolate. The Node test file was generated for independent reproduction; Node runner execution not yet verified. All fixtures synthetic, including those testing branches labeled historical. No actual historical corpus or live account service was evaluated.

## Release restrictions
No automatic deployment, no live ingestion/training, no credentials, no personal research materials. No claim of legal clearance, historical validity or security certification. The metadata gate must be integrated and independently reviewed before operational use.
