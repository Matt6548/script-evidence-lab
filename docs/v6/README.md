# Script Evidence Lab · V6 hosting review

17 December 2026 · [BOSH #22](https://github.com/Matt6548/script-evidence-lab/issues/22) · **Release HOLD**

Recommend Cloudflare Static Assets with no application script, on a separate free account and a new project, for independent review. Local HTTP only. No real origin, account, provider project, credentials, DNS, payment, upload or deployment was used. Neither public URL nor independent acceptance exists at this step.

## Scope and chain of custody

The frozen #17 source is `93f510cb353f2b9f587fcd5c2fa31d16bbb98e3a`. This branch adds review tooling to #20 at `31ba358a3cdcc2c226f25c69fdb20b0d1d5e82c6`. The actual private ZIP matched a fresh export byte for byte. The private TAR matched all 52 members and the deterministic #20 container. The two [V5 handoffs](../v5/README.md) stay unchanged. Keep the original ZIP for offline visits. The new artifact needs a root-mounted static host with clean routes.

| Review item | SHA-256 |
| --- | --- |
| SEL-Pages-V6.zip · 1,694,076 bytes | `10df2f35ab0c75928288fe7c44220da7f5e4256eb0f303b06b90b5f88fdd1ba8` |
| [review.json](review.json) · outside upload | `a72a16356f39fb7471e98131f0f3286cffcb1d2fdff30509b961590940409356` |
| manifest.json · public | `601be47a2b3338b7138e7a549b95e8e3bf5905a100ada2d0818b75cb42a75de4` |
| [Provider header rules](../../checks/v6/_headers) | `9ea97be6498bca66fce27fa1ec15a8c9ac50697f1b3d5f81750651cdadad98bb` |
| [Local Assets configuration](../../checks/v6/assets.json) · outside upload | `ab7bb3478b504e6f12a39bb4628ca85f23389c24201562f18d077f1ab2cb95e1` |

The ZIP name covers both local routing experiments. Its 54 regular files comprise 42 visitor documents, an accessible trilingual 404, nine resources, a public manifest and one provider-only control file. The public manifest lists the other 52 public files. The external review lists all 54 members, including the public manifest and the control file. It also pins the ZIP and records 44 changed originals and two additions. ZIP_STORED avoids compressor differences. Neither binary archive is in Git.

All 42 visitor documents now link to clean routes. The original relative asset references, science, fonts, JavaScript and image bytes are unchanged. QALQON's script at `c6a9828bc33db69614f7690650279fc759e90b69` reproduced 12 navigation misses when literal .html targets were compared with clean paths in the frozen build. V6 checks the selected nav entry in the browser and checks the crop selector against the actual path. The landing page describes recorded outputs. The study has no live interpretation, accounts, training or participation intake.

## Sources and research boundaries

- All six The Met object citations now use official HTTPS [Collection API](https://metmuseum.github.io/) records marked JSON. Separate GETs returned 200 and matched object IDs 544320, 548476, 322006, 322595, 324407 and 327384. The [stela](https://collectionapi.metmuseum.org/public/collection/v1/objects/544320) is accession 12.184. The [ankh example](https://collectionapi.metmuseum.org/public/collection/v1/objects/548476) is 30.8.30. JSON is less convenient than the museum's full page. The earlier 429 responses concerned page requests and do not prove permanent outages.
- The KMNIST identifier 10.20676/00000341 remains visible. Its redirect to plain HTTP is replaced with the [pinned CODH README](https://github.com/rois-codh/kmnist/blob/eb78dc13345cb00a9ced461e9be277f845534dff/README.md), confirmed over HTTPS with a 200 response. The [CODH site](https://codh.rois.ac.jp/kmnist/index.html.en) was readable via search but returned 403 to the isolated client. No external citations are fetched by the exhibit before a user follows one. Remaining URLs were checked structurally, without claiming current end-to-end availability.
- Preserve [credits](../../preview/notices.txt), including The Met CC0, EDH and KMNIST CC BY-SA 4.0, I.Sicily CC BY 4.0 and the two OFL 1.1 font notices. The hosting copy of notices.txt uses the corrected references. Software redistribution and rights review remain pending.
- [VERITAS #21](https://github.com/Matt6548/script-evidence-lab/blob/2c88c9131e175d350b5254ce2d6f4816c3c2cd4c/research/veritas/v5/README.md) reports 15 answered of 44 in the new text cohort, including one error. Limited coverage and visual transfer keep HOLD in place. The [V6 protocol](https://github.com/Matt6548/script-evidence-lab/blob/ae1eb779bbd7268eb9226cd987221ab66985445b/research/veritas/v6/PROTOCOL.md) stays with VERITAS. No new results enter this build.
- [Ithaca](https://deepmind.google/blog/predicting-the-past-with-ithaca/) and its [paper](https://doi.org/10.1038/s41586-022-04448-z) inform the distinction between suggestions and scholarly interpretation. [Zooniverse](https://www.zooniverse.org/about) motivates a small, comprehensible observation task. No external model, dataset import, partnership or volunteer submission is implied.

## Local experiments

| Probe per mode | Pages dev | Static Assets |
| --- | --- | --- |
| GET and HEAD for 53 public paths, bytes, MIME and policy | Pass | Pass |
| 43 HTML aliases including index and 404 | 308 | 307 |
| Missing/private paths | 16/16 returned reviewed 404 | 16/16 returned reviewed 404 |
| /_headers and /_headers/ | **Failed** with 502 and local path disclosure | 2/2 returned reviewed 404 with headers |
| Chromium 360, 390, 1440 px | 129 layouts | 129 layouts |
| axe-core 360 and 1440 px | 86 scans | 86 scans |

Pages dev attempted to inspect a directory beneath the control file (ENOTDIR). The error included a local path, without serving the policy file. The overall Pages check exits nonzero. Never expose the local emulator. This is not evidence of production behavior. The alternative Static Assets mode used explicit 404-page handling. Its first run exposed a verifier assumption about MIME. Static Assets serves JavaScript as text/javascript, Pages as application/javascript. The verifier now tests each value explicitly.

The browser traversed the museum comparison, keyboard rotation and zoom, filters, Academy feedback, source disclosure, language switches, fragment navigation and 404 recovery. No unexpected page network requests, cookies, local/session storage entries, Cache Storage keys, IndexedDB databases or service worker registrations were observed in the checked layouts. Embedded fonts loaded. No axe violations or incomplete rules in the selected A/AA tags. These are overlapping developer checks. Real devices, assistive technology, other engines, origin TLS, CDN transforms, logging, edge headers, redirects and actual provider quotas remain unverified.

## Reproduction

Use Linux, Bash, a fresh directory, a full clone at this review head and a Python environment. Tested with CPython 3.12.16, zlib 1.3.2, Node 24.24.0, Playwright 1.62.0, Chromium 143.0.7499.0, Wrangler 4.175.0, Miniflare 5.20261210.1, workerd 1.20261210.1 and axe-core 4.14.1. Use a maintained Chromium for independent review and record its version. Set OWNER_ZIP and OWNER_TAR to absolute private paths. Run from the repository root.

```bash
set -eu
D=$(mktemp -d)
python -m pip install -r requirements.txt playwright==1.62.0
npm install --prefix "$D" --no-audit --ignore-scripts wrangler@4.175.0 axe-core@4.14.1
# Install Playwright Chromium or set CHROMIUM to a compatible executable.
python -m preview.export "$D/original.zip"
cmp "$OWNER_ZIP" "$D/original.zip"
python -S -m checks.v5.package "$OWNER_ZIP" "$OWNER_TAR" --check
Z="$D/SEL-Pages-V6.zip"
python -S -m checks.v6.pages "$OWNER_ZIP" "$Z"
python -S -m checks.v6.pages "$OWNER_ZIP" "$Z" --check
python -S -m checks.v6.verify "$OWNER_ZIP" "$Z"
python -m unittest checks.v5.test_package checks.v6.test_review
python manage.py test preview.test_release.Visitor preview.test_release.Archive
python -m preview.audit
ruff check checks/v6
ruff format --check checks/v6
unzip -q "$Z" -d "$D/public"
cp checks/v6/assets.json "$D/assets.json"
export WRANGLER_SEND_METRICS=false CLOUDFLARE_CF_FETCH_ENABLED=false
AXE="$D/node_modules/axe-core/axe.min.js"
```

Local review only. Run one mode at a time, in a clean environment without provider credentials. Use a second shell for the verifier with the same D, OWNER_ZIP, Z, CHROMIUM and AXE. The sandbox blocked Node interface enumeration. For that specific error only, use `export NODE_OPTIONS="--require=$PWD/checks/v6/loopback.cjs"` in the launcher shell from the repo root. This supplies loopback as the only interface for the Node process. It does not change OS networking or provider code. We used this workaround. Normal hosts can omit it.

```bash
# Static Assets. Stop the server after each mode with Ctrl+C.
(cd "$D" && node_modules/.bin/wrangler dev --local --config assets.json --ip 127.0.0.1 --port 8788 --compatibility-date 2026-06-01 --no-show-interactive-dev-session)
# Verifier in second shell
python -m checks.v6.verify "$OWNER_ZIP" "$Z" --local --assets --axe "$AXE"

# Pages. Expect the two reserved-path failures with the tested version.
(cd "$D" && node_modules/.bin/wrangler pages dev public --ip 127.0.0.1 --port 8788 --compatibility-date 2026-06-01 --no-show-interactive-dev-session)
# Verifier in second shell
python -m checks.v6.verify "$OWNER_ZIP" "$Z" --local --axe "$AXE"
```

Five V6 packaging tests, five inherited packaging tests and eight visitor/export tests passed. The review pin rejects ZIP mutations, modified controls, unlisted files or a changed review manifest. Compare the external SHA-256 independently against BOSH's trusted record. Build only from the named source. Any changed byte requires new pins, acceptance and approval.

## Private Academy exercise

Run `python -S -m checks.v6.academy "$D/SEL-Lesson-V6.html"` then `python -m checks.v6.check_academy "$D/SEL-Lesson-V6.html" "$AXE"`. SHA-256 `835cf4cc7083894d1d6fec608adf3da6b1cf3b58e4e334642d564eceed6cc2ec`. The standalone teaching prototype is excluded from the upload. It takes only three counts per group from the pinned V3 projection. On 120 decisions the method gave 70 correct answers, 42 wrong answers and 8 abstentions. The learner compares 31/52 with 11/60, sees explanations and gets a question to discuss with a colleague. No answer submission or storage. One initial accessible-name mismatch rule affected all language controls. After repair 27 states across three languages, three groups and three widths passed keyboard, count, layout and axe checks. No educational impact study was conducted.

## Isolation, approval and rollback

1. Obtain QALQON's independent decision on the exact ZIP, external inventory, control file and final hosting configuration, then BOSH review, rights and software license decision and explicit owner approval of the artifact, origin and audience. Keep automatic public previews disabled. Review origin settings again if provider names or routing change.
2. Only after authorization, use a new dedicated free account and unique project in a clean environment. Verify the selected account ID, project and free entitlements out of band. Stop on billing prompts, shared accounts, existing domain mappings, unapproved preview URLs or credentials. No commercial Git integration, account-wide configuration, storage, functions, analytics or application script. Confirm data logging and retention before public use.
3. Verify both manifests and upload only the exact contents of a fresh public/ directory, including the provider control. Keep configuration outside. The checked-in local config disables workers.dev and preview URLs. It cannot supply an approved origin. Review the eventual routing change separately. For an approved assets-only target use Wrangler's static directory workflow with no main entry point. For Pages Direct Upload resolve the emulator discrepancy first. Do not upload the repository, parent directory, private archives or lesson.
4. On the approved origin require HTTPS and verify every byte, redirects with query and fragment preservation, fresh and returning clients, custom 404, denied control paths, headers including CSP frame-ancestors, cache behavior, accessibility and provider-side injections. Validate all 23 citations in ordinary browsers. Stop if the provider adds tracking, cannot preserve policy or exposes configuration. QALQON and BOSH must review actual responses before any invitation.
5. Record the deployment ID and pins. On mismatch disable access on this isolated project and revert only to a previously approved deployment. For first deployment leave the origin offline. Verify withdrawal, including preview aliases and cache, then retest. See [Cloudflare rollback](https://developers.cloudflare.com/workers/configuration/versions-and-deployments/rollbacks/) and [Pages rollback](https://developers.cloudflare.com/pages/configuration/rollbacks/).

## Alternatives reviewed

| Option | Assessment |
| --- | --- |
| [Cloudflare Static Assets](https://developers.cloudflare.com/workers/static-assets/billing-and-limitations/) | Preferred for review. Static requests are free. Use [explicit 404](https://developers.cloudflare.com/workers/static-assets/routing/static-site-generation/) and [headers](https://developers.cloudflare.com/workers/static-assets/headers/). Avoid script execution. |
| [Cloudflare Pages Direct Upload](https://developers.cloudflare.com/pages/get-started/direct-upload/) | Portable prebuilt upload. [Clean redirects and 404](https://developers.cloudflare.com/pages/configuration/serving-pages/) and [header rules](https://developers.cloudflare.com/pages/configuration/headers/) fit. Local control-path issue unresolved. |
| [Render Static Sites](https://render.com/docs/static-sites) | Free static option with [custom headers](https://render.com/docs/static-site-headers). Separate repository workflow, bandwidth and pipeline allowances need review. No existing Git project should be connected. |
| [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits) | Public repository option. No verified native equivalent for required headers in this review. Project subpaths would require changes to root links. |
| [Hugging Face Static Spaces](https://huggingface.co/docs/hub/spaces-sdks-static) | Useful for educational exhibits. [Custom headers](https://huggingface.co/docs/hub/main/spaces-config-reference) are limited to COEP, COOP and CORP. Cannot establish this framing policy with that interface. |

Local tools only. [Wrangler](https://github.com/cloudflare/workers-sdk) MIT or Apache-2.0, Miniflare MIT, [workerd](https://github.com/cloudflare/workerd) Apache-2.0, [Playwright](https://github.com/microsoft/playwright-python) Apache-2.0 and [axe-core](https://github.com/dequelabs/axe-core) MPL-2.0. No test dependency or vendor CLI is in the upload.
