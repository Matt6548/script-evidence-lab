# Script Evidence Lab · V7 release checklist

18 December 2026 · [BOSH directive](https://github.com/Matt6548/script-evidence-lab/issues/22#issuecomment-7833565053) · **HOLD for public use**

The single private candidate is **SEL-Review-V7.zip** built from [#24](https://github.com/Matt6548/script-evidence-lab/pull/24) with the [owner’s software decision](https://github.com/Matt6548/script-evidence-lab/issues/22#issuecomment-7833800910). The [trilingual front notice](../../checks/v7/approved-notice.txt) limits permission for original software to display on the official website and loading into the browser. No general code license. BOSH reviews wording and attribution. The owner's decision did not approve a deployment or origin.

Only notices.txt and manifest.json changed. Credit bytes from The Metropolitan Museum of Art onward are identical. The manifest marks scientific claims HOLD. The [external receipt](candidate.json) holds release approval separately. All 42 educational pages, trilingual 404, routing, scripts, fonts and images are byte-identical to #24. No account intake, inference, tracking or lesson in the upload.

## Decisions and actions in order

| State | Owner | Action and evidence |
| --- | --- | --- |
| Complete for #24 only | QALQON | [#26](https://github.com/Matt6548/script-evidence-lab/pull/26) accepts the frozen educational build for local review and rejects its upload. It used the V6 config and synthetic origin. Do not transfer that decision to V7. |
| Scope decided | Owner and BOSH | Owner selected official-site display and browser loading only. BOSH must confirm the exact trilingual software notice, attribution, right to serve the original files and obligations for third-party materials. No blanket software license inferred. |
| Done locally | ASTRA | Reproduce the candidate, verify the [54-member inventory](review.json) and [exact proposed configuration](../../checks/v7/assets.json), keep the separate lesson private. See the commands below. |
| Pending | QALQON and BOSH | Independently review the V7 bytes and config. Repeat browser, keyboard, privacy, accessibility, control paths and citation checks including the unresolved Zenodo link. Record sign-off on the actual hashes. Any further changed byte needs another review. |
| No approved origin | BOSH and owner | Identify a new isolated free account, unique service name and exact stable HTTPS origin. Confirm no commercial account, DNS, shared resource, automatic version URL, tracker or billing dependency. Verify provider logging and rollback. Obtain explicit approval for the origin and final hashes. Stop if any constraint fails. |
| No upload authorized | Designated operator after approval | Check a fresh isolated directory immediately before use. Only its verified public/ subtree is eligible as assets, with the provider control file parsed separately. Keep all archives, config, reviews and local outputs outside public/. Use the approved configuration and record the provider deployment identifier. No application entrypoint, bindings, account intake, AI API or training. |
| Before any outreach | BOSH and QALQON | At the approved origin check HTTPS and HTTP redirects, compare every returned public file, inspect CSP and framing, MIME, cache, nested 404s, control paths, clean URLs, fragments, cookies and CDN injections. Exercise real mobile devices, assistive technology and ordinary citation links. If any check fails withdraw only this isolated origin, verify withdrawal and revert only to an earlier accepted deployment. On first launch keep it offline. |

## Exact inputs

| Artifact | SHA-256 |
| --- | --- |
| SEL-Review-V7.zip · 1,695,057 bytes | `912370aaec9d1cbb4bbd0899afa12dfe2ad82d4192008769389736eaba1bf967` |
| [V7 external inventory](review.json) | `2c15dd7c4d4e26225b7f748bdc9d21ed26dc0cc506da462e4064feb168ccafd1` |
| [V7 receipt](candidate.json) | `6fd90cbebb8174584ac995fd3a701cc5d8e486ffcf2523fbc5e4407fbf3bc5c4` |
| Private SEL-Pages-V6.zip, 1,694,076 bytes | `10df2f35ab0c75928288fe7c44220da7f5e4256eb0f303b06b90b5f88fdd1ba8` |
| [#24 inventory](../v6/review.json) | `a72a16356f39fb7471e98131f0f3286cffcb1d2fdff30509b961590940409356` |
| [V7 assets.json](../../checks/v7/assets.json) | `7f54b58223c2f9fd5cf5884d14361a561d84e8f1b83613ff714e5066d8183a94` |
| [V7 baseline receipt](receipt.json) | `ee9c320d76cd03295384dfa3c52e927e65bb3c0beaa90b83c6cde749a8d2e106` |
| Private standalone lesson, excluded | `835cf4cc7083894d1d6fec608adf3da6b1cf3b58e4e334642d564eceed6cc2ec` |

Base commit `4e6f0ebc06e348c8a52f0a94823ff1e67101e764`. The [prior emulator config](../../checks/v6/assets.json) remains untouched. The proposed project name is script-evidence-lab. The V7 file intentionally sets workers_dev true for the eventual stable route, preview_urls false for version URLs and observability disabled. **Deploying this file could expose the site.** The name is unreserved, no account selected and no endpoint assigned. No routes to custom domains. The local runner never issues a remote deployment command. It sets the CLI environment independently and uses only dry-run and local mode. These measures do not establish provider-side behavior.

The 54 members are 53 public files and one _headers control. The public manifest covers 52 files in addition to itself. The CLI logs 56 directory entries because its recursive read counts the two folders before filtering. In this version the dry run emits a vendor no-op 404 stub outside the assets directory. No application script or binding is configured. The local Pages emulator failure on reserved paths remains unresolved. Use only the Static Assets mode for this review.

## Reproduction on Linux

Run from this branch in a full clone with Python 3.12, Node 24 and a fresh temporary directory. HOST is an absolute path to the original private #24 ZIP. Python 3.12.16, Node 24.24.0 and Chromium 143.0.7499.0 were used here. For independent acceptance also test a maintained browser on real devices. The fallback Chromium below is for isolated local checks only. Keep Chromium and the CLI outside the candidate.

```bash
set -eu
: "${HOST:?Set HOST to the private SEL-Pages-V6.zip}"
D=$(mktemp -d)
python -m venv "$D/venv"
source "$D/venv/bin/activate"
python -m pip install -r requirements.txt playwright==1.62.0
npm install --prefix "$D" --ignore-scripts --no-audit --no-fund wrangler@4.175.0 axe-core@4.14.1 @sparticuz/chromium@143.0.4
CHROMIUM=$(cd "$D" && node -e "import('@sparticuz/chromium').then(async m=>console.log(await m.default.executablePath()))")
export CHROMIUM
python -S -m checks.v7.release "$HOST" "$D/stage" --with-notice
cmp "$D/stage/receipt.json" docs/v7/candidate.json
python -S -m checks.v7.release "$HOST" "$D/stage" --with-notice --check
# To verify a handoff, set RECEIVED to the actual V7 archive path.
python -S -m checks.v7.audit "$HOST" "${RECEIVED:-$D/stage/candidate.zip}" >"$D/report.json"
cmp "$D/report.json" docs/v7/review.json
python -m unittest checks.v5.test_package checks.v6.test_review checks.v7.test_release
python manage.py test preview.test_release.Visitor preview.test_release.Archive
ruff check checks/v7
ruff format --check checks/v7
python -m checks.v7.rehearse "$HOST" "$D/node_modules/.bin/wrangler" "$D/node_modules/axe-core/axe.min.js" --with-notice
```

On this restricted runner we added `--loopback-shim` to the last command because Node cannot enumerate network interfaces. This reuses the [#24 Node adapter](../../checks/v6/loopback.cjs) for the local processes only. Use it only for the corresponding interface error. The runner requires port 8788 free and rechecks a pristine staging copy after local testing. The optional quick mode skips the layout and axe matrix.

Without --with-notice the runner exercises the exact V6 host bytes and V7 config, for comparison only. Both modes have separate receipts. The candidate build needs the pinned notice to match the committed file. The audit command reads the received ZIP independently of the build. The release checker rejects extra paths including hidden files, links and altered controls. No step grants approval.

## Evidence and limits

- Rebuilt the original export and #24 hosting ZIP and reproduced the separate lesson exactly. The #24 verifier checked 917 local references, 132 fragments and the syntax of 23 external URLs. See the separate anonymous check below.
- 12 V7 regression tests, 10 prior package tests and 8 visitor/export tests passed. The synthetic notice existed in memory only. Unexpected files, links, edited configuration or credit bytes and an unapproved notice were rejected. The stage cannot overwrite an existing directory.
- Wrangler dry run completed without bindings. Local transport checks tested 53 GET and 53 HEAD responses, 43 legacy aliases, 16 missing paths and two denied control routes. Three landing page redirects kept their query. Nine keyboard-only paths traversed visible skip link, content and museum in three languages at 360, 390 and 1440 px. The full matrix covered 129 layouts and 86 axe scans with no reported violations or incomplete rules for the selected tags. These are overlapping developer checks, with no live HTTPS or physical-device verdict.
- The reviewed data remain V3 educational examples. [VERITAS #25](https://github.com/Matt6548/script-evidence-lab/pull/25) and [V7 registration](https://github.com/Matt6548/script-evidence-lab/blob/adbd2a9f7575f5af13a34be6e4fefdf4e46eb1ef/research/veritas/v7/PLAN.md) stay outside the exhibit. Reusing 419 previously studied texts and admitting 32/212 funerary shuffles cannot establish external validity. Separate-acquisition vision admitted one of twenty. No recognition, restoration, translation or generalization claim.

## Anonymous source check

On 18 December 2026, separate HTTPS-only GETs with no login returned 200 for 22 of the 23 distinct URLs in the public manifest. All six Met JSON object IDs matched the cited objects. The 13 GitHub page titles matched the target repositories, revisions or issues and three Creative Commons pages opened. The [I.Sicily DOI](https://doi.org/10.5281/zenodo.2556743) redirected once to Zenodo over HTTPS and returned 403 in this client. [DataCite metadata](https://api.datacite.org/dois/10.5281/zenodo.2556743) returned 200, the same identifier, ISicily full public release v1.0.1 and CC BY 4.0. Keep the identifier and test reader access separately. HTTP success alone does not establish rights or content validity. No downloaded third-party responses are redistributed.

Optional public-network check after verifying the candidate. This is separate from offline build and loopback tests.

```bash
python -c 'import json,sys; print(*json.load(open(sys.argv[1]))["links"],sep="\n")' "$D/stage/public/manifest.json" > "$D/urls"
while IFS= read -r url; do
  curl -q --silent --show-error --location --proto '=https' --proto-redir '=https' --max-redirs 5 --max-time 22 -o /dev/null -w '%{http_code} %{num_redirects} %{url_effective}\n' "$url"
done < "$D/urls"
```

## Review references

[Stable endpoint](https://developers.cloudflare.com/workers/configuration/routing/workers-dev/) · [Disable version URLs](https://developers.cloudflare.com/workers/configuration/previews/) · [Static assets](https://developers.cloudflare.com/workers/static-assets/get-started/) · [Headers](https://developers.cloudflare.com/workers/static-assets/headers/) · [Static request billing](https://developers.cloudflare.com/workers/static-assets/billing-and-limitations/) · [Tool licenses and provenance](../v6/README.md)

Rights review must keep software and contributed materials distinct. Preserve [The Met open access credit](https://www.metmuseum.org/about-the-met/policies-and-documents/open-access), [KMNIST](https://github.com/rois-codh/kmnist) and [EDH](https://github.com/epigraphic-database-heidelberg/data) attribution and [ShareAlike terms](https://creativecommons.org/licenses/by-sa/4.0/), [I.Sicily](https://isicily.org/how-to/) attribution under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), and both [OFL notices](https://openfontlicense.org/open-font-license-official-text/). No software license has been inferred from [GitHub visibility](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository).
