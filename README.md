# Script Evidence Lab

**Open heritage intelligence — discover, understand, preserve.**

Script Evidence Lab is an independent, non-commercial scientific platform in development for investigating historical writing, inscriptions, manuscripts, artifacts, and cultural heritage through reproducible computational methods.

## Mission

Help researchers, educators, students, and interested members of the public explore historical materials, compare visual and linguistic evidence, and form testable hypotheses. The service is intended to be accessible without subscription fees, subject to responsible resource limits.

## Research principles

- Preserve provenance, original records, uncertainty, and alternative interpretations.
- Separate visual resemblance, textual interpretation, and historical evidence.
- Never present AI-generated reconstructions as original artifacts or unverified readings as established translations.
- Use appropriately licensed or permissioned materials; record attribution and reuse conditions.
- Make evaluations reproducible and include negative controls, held-out examples, and human review.
- Treat user submissions as private by default; public contribution and model training require distinct, informed choices.
- Respect cultural and religious contexts and applicable heritage protections.

## Initial scope

1. An accessible research studio for comparing inscriptions and images.
2. An independently sourced catalog of documented artifacts and texts.
3. An evidence-based research workflow with citations and uncertainty.
4. User accounts and private research workspaces with server-side access controls.
5. An educational area and controlled scientific contributions.
6. A versioned evaluation suite and auditable knowledge-base updates.

## Research Preview V4 · internal review

[Open the review guide](docs/v4/README.md) · [Museum comparison](docs/v4/stela.jpg) · [Control results](docs/v4/methods.jpg) · [Manifest](docs/v4/manifest.json) · [Test output](docs/v4/results.txt)

After installing the pinned dependencies, run `python -m preview.export review.zip`, then `python -S checks/verify_export.py review.zip`. Extract the entire archive and open **index.html**, **ru.html** or **uz.html**. The export needs no account, migration or worker. It presents the fixed Mentuwoser comparison, public-source examples and the frozen V3 tests. All three scientific screens remain HOLD. No hosting or public launch is approved.

## Previous Research Preview V3

[Start the guided demo](docs/v3/README.md) · [Watch the browser recording](docs/v3/tour.mp4) · [View screenshots](docs/v3/evidence.jpg)

Use the visitor profile for a read-only walkthrough. It requires no database or research package. After installing the dependencies below, set `LAB_MODE=visitor` before starting Django. The default local profile separately supports authenticated reproductions on Linux. Stage the pinned worker with `python -m preview.worker` before the full tests. Follow [the V3 instructions](docs/v3/README.md) for prerequisites and exact revisions. No public deployment.

## Local workspace

The original ASTRA v1 workspace is a local, reviewable Django preview. English, Russian and Uzbek interfaces share eight public museum objects. Researchers can register, save a museum record or upload a file, compare images and transcriptions, record evidence and invite a registered reviewer. A chronological atlas, material graph and three guided exercises are open to guests.

[Desktop](docs/screens/en1440home.jpg) · [Russian mobile](docs/screens/ru390home.jpg) · [Uzbek mobile](docs/screens/uz390library.jpg) · [Studio](docs/screens/studio.jpg) · [Atlas](docs/screens/en1440atlas.jpg)

## Run locally

Use Python 3.12. In Windows PowerShell, from the repository root, run

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe manage.py migrate
.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

On Linux or macOS, run

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 127.0.0.1:8000
```

Visit [the local lab](http://127.0.0.1:8000/). Use loopback only. No account, external service, hosted database or API key is needed to explore the catalog. Registration creates a local username and password. Keep the database and local signing key private. The preview has no email recovery.

## Review

1. Open the studio and compare the two tablets. Swap images, zoom, pan and try the reveal and overlay modes. Compare two transcriptions locally beneath the viewer.
2. Create a test account. Open a museum record, save it to your workspace and add an observation with a citation. Alternatively upload a synthetic image, UTF-8 text or PDF.
3. In a separate browser profile, register another username. Invite it from the first record, review it, then revoke access and reload the second session. Only the owner can export JSON or download the original.
4. Read the [engineering notes](docs/ENGINEERING.md) for the import contract, controlled preview, limits and testing. [Asset provenance and licenses](docs/SOURCES.md) cover the public examples.

No public release, automated publication, model training, historical validation or independent acceptance has taken place.

## Development

Use isolated branches and reviewed pull requests. Keep raw submissions, credentials, and unlicensed datasets outside the repository. No production deployment or paid service activation without approval.

Code and dataset licenses are to be reviewed and documented before distribution or external contributions. A non-commercial public service mission is not itself an open-source license.
