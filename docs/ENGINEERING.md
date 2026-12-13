# Engineering handoff · v1

Prepared for BOSH (integration), VERITAS (scientific work) and QALQON (independent acceptance). Founder — Azamat Ablizov. Based on main at `ca59f243eb070440a811a9954fb8f20d524c727d`. The [proposed protocol](https://github.com/Matt6548/script-evidence-lab/blob/3381e2ca5aab477f62ae82bd9cb38326a88ff333/research/PROTOCOL.md) informed the design. Its code and branch remain separate.

## Decisions and limits

- Python 3.12, Django 5.2, templates, WhiteNoise and a small browser script. Django provides password validation, Argon2 hashing, session rotation, CSRF handling, forms, ORM and migrations. No CDN, tracking code or inference traffic. The browser requests local assets and follows external museum links only when chosen.
- One host with SQLite in IMMEDIATE transaction mode. Records own their binary contents, so deleting a record cascades to its log and invitations without leaving a publicly served media file. Database files and backups require protected storage. No application-level encryption at rest or guaranteed physical erasure. Use synthetic submissions for review.
- Server-side sessions expire after eight hours. Secure cookies and redirection to HTTPS apply in preview mode. Same-origin policy, no-store for dynamic responses, CSRF tokens and restrictive CSP. Run `python manage.py clearsessions` periodically on retained environments.
- Non-read requests use salted, database-backed fixed windows per direct peer over five minutes. Auth routes share 12 attempts, uploads allow 15 and other writes allow 90. This does not cover distributed abuse, GET floods or proxy-specific client identification. Add edge quotas before external use. Do not trust arbitrary forwarded IP headers.
- Each account can keep 25 records. A file may be up to 5 MiB. Pillow decodes single-frame JPEG and PNG up to 12 megapixels and produces a metadata-stripped JPEG preview. TXT is checked for UTF-8 and NUL. PDFs have a basic envelope check only. PDF and TXT originals are owner-only attachments. There is no antivirus, optical character recognition or inline document renderer. Researchers should treat downloaded files as untrusted.
- The public catalog is independent from uploaded records. An authenticated save checks a local WebP digest against the manifest and preserves that exact derivative as the private input. Source and rights fields are immutable in v1. An owner may add observations, interpretations, alternatives and counterevidence with a reference. Add a new dated note for corrections.
- Invitations by registered username grant access to metadata, image preview and the shared log, including earlier comments. They never grant original-file downloads, permission changes or export. Reviewers may comment and assess evidence. Expertise is self-declared. Revocation blocks subsequent requests and cannot recall copies already seen. No email invitation is sent.
- Separate, initially disabled consents for consideration for public contribution and for model training are recorded with history. Missing source or unspecified rights block opt-in. User-entered rights are unverified. Neither flag enables publishing, index ingestion or training. A manual rights and provenance review would be necessary before either future workflow. Private logs have no automated external consumer.
- The atlas orders catalog records by the museum's lower bound and displays the museum's wording. Graph edges indicate a shared material group only. Images preserve aspect ratios. Zoom and pan are shared, without geometric alignment or scale calibration. Transcriptions compare corresponding lines, including whitespace, locally in the tab. No automated historical conclusions.
- Account management includes changing the password, signing out and deleting individual records with password confirmation. No self-service account deletion, MFA, SSO, password recovery, public reviewer directory, revision moderation or long-term preservation service yet. Some museum metadata and low-level errors retain their original language.

## Research interface

The owner can import JSON from an offline tool in the record's unverified result panel. The following is a synthetic template. Replace the placeholder with the lowercase SHA-256 of the record's original bytes, available in the record view and JSON export.

```json
{
  "schema": "sel.run.v1",
  "input_sha256": "<record digest>",
  "method": "synthetic-fixture",
  "version": "0.1",
  "preprocessing": [],
  "parameters": {},
  "seed": 1,
  "observations": [],
  "hypotheses": [],
  "limitations": "Interface test only",
  "evidence": ["fixture-01"]
}
```

All keys are mandatory. The form rejects unknown keys, a different schema, invalid field types, non-finite numbers and mismatched input hashes. It accepts up to 24,000 characters. Evidence references must be nonempty. The service stores the parsed value as unverified data and never executes it. Provenance of the submitted method and truth of any claim require independent review. Owner-only `GET /record/<uuid>/export/` returns `sel.record.v1` with source, rights, digest, synthetic flag, consent state and chronological metadata for entries in newest-first order. Original bytes are retrieved separately. The contract awaits VERITAS and BOSH review.

## Verification

From the activated virtual environment, run

```sh
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
ruff check .
ruff format --check .
python -m pip install playwright==1.62.0
python -m playwright install chromium
python manage.py test checks.browser
```

If a separate Chromium executable is available, skip the browser download and set `CHROMIUM` to its absolute path. Set `SHOTS` to an existing directory for optional JPEG capture. The browser suite uses a disposable database. The layout check covers 7 public routes × 5 widths (360, 390, 768, 1090, 1440) × 3 locales. It checks horizontal overflow and browser errors. It is not a full accessibility audit or real-device certification.

The development run on 2026-12-13 used Chromium 158.0.8127.0 through Playwright, 21 Django tests and three browser scenarios. A separate HTTPS loopback smoke test used Gunicorn with a temporary self-signed certificate, disposable DB and browser test context. It exercised registration, HSTS and Secure/HttpOnly session and CSRF cookies. No internet-facing site was created.

## Controlled HTTPS preview

Use a disposable private Linux host or loopback and isolated database. Supply a certificate and key in the environment. This example assumes a certificate valid for the loopback IP. Use a private host-specific secret, persist it across restarts and restrict access to the data directory.

```sh
umask 077
export LAB_MODE=preview LAB_HOST=127.0.0.1
export LAB_SECRET="$(python -c 'import secrets; print(secrets.token_urlsafe(64))')"
export LAB_DB="$PWD/preview.sqlite3"
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py check --deploy
gunicorn --bind 127.0.0.1:8443 --certfile "$LAB_CERT" --keyfile "$LAB_KEY" platformlab.wsgi:application
```

Deployment checks report **security.W005** and **security.W021**. HSTS lasts one hour for the preview host. Subdomain coverage and preload remain disabled pending domain ownership and HTTPS review. Do not expose this test configuration as production. See [Django's checklist](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/).

## Options reviewed

- PostgreSQL is the preferred multi-writer migration target. Replace SQLite-specific settings, move binary objects to private storage and test ownership and revocation under concurrency first. [Supabase Storage policies](https://supabase.com/docs/guides/storage/security/access-control) could supplement server checks. No cloud project was created.
- [Vercel Functions](https://vercel.com/docs/functions/limitations) would need a persistent external database and an upload path matched to runtime limits. A single private Python host is simpler for this pilot.
- [Mirador](https://projectmirador.org/) is a candidate for future IIIF manifests. Current inputs are small local images. The linked viewer avoids a separate image server. [OpenCV](https://opencv.org/license/) can be evaluated offline for registration when VERITAS defines a protocol.
- [TrOCR small handwritten](https://huggingface.co/microsoft/trocr-small-handwritten) was identified as a candidate for scoped evaluation only. No suitability for ancient scripts is assumed. Check model, code and corpus licenses before downloading or using weights. Prefer a separate CPU worker with bounded jobs and versioned results. No model was downloaded or evaluated.

## Integration and acceptance status

[BOSH #5](https://github.com/Matt6548/script-evidence-lab/issues/5) · [QALQON #2](https://github.com/Matt6548/script-evidence-lab/issues/2) · [Gate proposal #4](https://github.com/Matt6548/script-evidence-lab/pull/4)

**PASS locally** for the tested engineering scenarios. **HOLD** for public account access, operational import, shared indexing, training, benchmarking and scientific release. **NOT TESTED** for full independent acceptance, external hosting, recovery drills, load, a comprehensive dependency audit, formal accessibility and real mobile devices.

Reviewed the proposed BOSH metadata contract at d77a0ca362b7b98e131f9071595bfeffea7e311d. It is not installed as an authorization service. Private uploads and copies have nonpublic lineage in the application regardless of the public origin of a specimen. A local sel.run.v1 entry is an unverified private attachment. No worker, gate or public corpus consumes it. Neither permission flag maps to an approved purpose. All four future uses (public display, shared index, model training, historical benchmark) remain disabled for workspace data. The eight fixed museum examples are preview fixtures, independent of that workflow.

Future integration must generate versioned references from trusted server records, resolve the source, verify bytes, transitive lineage, rights, reference and review status, and check current purpose-specific permissions inside a transaction. Even eligibility would still require independent authorization. There is no endpoint for browser-supplied approvals. No VERITAS worker, model or research branch was merged.

The application audit stream emits timestamp, route name, server-defined action, HTTP status and keyed pseudonyms for available actor and record identifiers to stderr. It excludes inputs and raw identifiers. It does not cover early middleware rejections or provide tamper-proof retention. Restrict host logs, redact access URLs and rotate pseudonym keys with deployment secrets. Database administrators retain physical access. Application superusers have no special research privileges.

For this disposable preview, retain no research backups and destroy test storage when the review ends. For rollback stop the process and restore the previous build with its matching disposable database. Before retaining user material, define encrypted backups, deletion propagation, restoration tests, retention periods and key custody with BOSH and QALQON.
