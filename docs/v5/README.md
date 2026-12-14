# Research Preview · private review under BOSH V5

14 December 2026 · [Decision #18](https://github.com/Matt6548/script-evidence-lab/issues/18) · **HOLD for distribution and hosting**

The visitor content is frozen at [ASTRA #17](https://github.com/Matt6548/script-evidence-lab/pull/17), `93f510cb353f2b9f587fcd5c2fa31d16bbb98e3a`. This branch adds review tools and documentation only. No archive, host credentials, public endpoint or new study is included. Use the [original walkthrough and screenshots](../v4/README.md) and [source manifest](../v4/manifest.json). The V4 name identifies the unchanged artifact reviewed under V5.

| Private handoff | Bytes | SHA-256 |
| --- | ---: | --- |
| Script-Evidence-Lab-V4.zip | 1178970 | `0555e699f9c9a117c51774ec74773de95841bb0b1bc4f40f1c4ebd14fbc0e0bb` |
| SEL-Static-93f510c.tar | 1730560 | `765b838b7ab3b828cd769194f85e9d31249a24ebead60e7031468e8696d2b05d` |
| manifest.json | 9383 | `00b9cc7fa3c05f61af46d676f024889b1843e346cb4ae80fe4ebd31065dc183c` |

## Open privately

In Windows PowerShell in the download folder run `Get-FileHash -Algorithm SHA256 .\Script-Evidence-Lab-V4.zip`. Compare all digits with the trusted ZIP pin above. Stop on mismatch. Use **Extract All** into a fresh folder. Open **index.html**, **ru.html** or **uz.html** in a modern browser with JavaScript and Web Crypto. Keep subfolders intact. No installation, sign-in or network is needed. Only outgoing citations and collaboration links require internet.

On Android try Files by Google → Downloads → ZIP → Extract. Open a start page in a browser if available. **Unverified on physical devices.** A file provider can restrict access to sibling files. If the page or controls fail, keep protections enabled and transfer the complete ZIP to Windows. Leave the TAR with the technical reviewer.

[Get-FileHash](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.utility/get-filehash) · [Windows extraction](https://support.microsoft.com/en-us/windows/zip-and-unzip-files-8d28fa72-f2f9-712f-67df-f80cf89fd4e5) · [Files by Google](https://support.google.com/files/answer/9048509)

## One-minute private rehearsal

**EN** · Start on the Mentuwoser stela. Keep A1 fixed and compare A2 with B1. Turn B1 by a quarter turn. A similar outline can receive a close score even when the context differs. Open Methods and compare the two inscription groups. How many answers were withheld? How often were the accepted answers wrong? The three studies remain on hold. The museum has not authenticated these labels.

**RU** · Откройте стелу Ментуосера. Оставьте A1 на месте и сравните A2 с B1. Поверните B1 на 90°. Похожий контур может получить близкую оценку даже при другом контексте. Откройте «Методы» и сравните две группы надписей. Сколько раз система воздержалась от ответа? Как часто она ошибалась, когда отвечала? Все три научные проверки остаются на HOLD. Музей не подтверждал эти обозначения.

**UZ** · Mentuoser stelasini oching. A1 ni o‘zgartirmay, A2 va B1 ni solishtiring. B1 ni 90° ga buring. Kontekst boshqacha bo‘lsa ham, o‘xshash shakllar yaqin baho olishi mumkin. «Usullar» sahifasida ikki guruhni solishtiring. Tizim necha marta javob bermadi? Berilgan javoblarning nechtasi xato edi? Uchala tadqiqot bo‘yicha qaror HOLD. Muzey ushbu belgilarni tasdiqlamagan.

Keep the demonstration on the fixed museum case and V3 controls. The wider and narrower regions overlap. Their scores do not establish independent evidence, sign identity, reading or translation. No live inference. Do not invite submissions or imply endorsement.

## Reproduce the checks

Use a full clone on Linux, this review branch, a clean Python 3.12 virtual environment and the privately supplied ZIP. Run in the repository root. This run used CPython 3.12.16, zlib 1.3.2, Chromium 143.0.7499.0, Playwright 1.62.0, axe-core 4.14.1 and NGINX 1.26.3 (Debian). Different compression libraries can produce a different ZIP. Never relax the digest to compensate. The following uses Bash. Set OWNER_ZIP to the absolute path of the original owner ZIP. Keep all generated files outside the repository.

```bash
set -euo pipefail
: "${OWNER_ZIP:?Provide the private ZIP path}"
A=93f510cb353f2b9f587fcd5c2fa31d16bbb98e3a
Q=3e7dbbf0d4093944ec14414a91d8ede5d69ab36b
git fetch origin refs/pull/17/head refs/pull/19/head refs/pull/16/head refs/pull/13/head
git diff --exit-code "$A" HEAD -- . ':(exclude)checks/v5' ':(exclude)docs/v5'
D=$(mktemp -d)
git worktree add --detach "$D/source" "$A"
python -m pip install -r requirements.txt
(cd "$D/source" && python -m preview.export "$D/rebuilt.zip")
cmp "$OWNER_ZIP" "$D/rebuilt.zip"
python -S checks/verify_export.py "$OWNER_ZIP"
mkdir "$D/qa"
git archive "$Q" checks/qalqon_v5_zip.py checks/__init__.py checks/verify_export.py docs/v4/manifest.json | tar -x -C "$D/qa"
(
  cd "$D/qa"
  python -BS -m checks.qalqon_v5_zip --self-test
  python -BS -m checks.qalqon_v5_zip "$OWNER_ZIP"
  python -BS -m checks.qalqon_v5_zip "$D/rebuilt.zip"
)
T="$D/SEL-Static-93f510c.tar"
python -S -m checks.v5.package "$OWNER_ZIP" "$T"
python -S -m checks.v5.package "$OWNER_ZIP" "$T" --check
python -S -m checks.v5.package "$D/rebuilt.zip" "$D/again.tar"
cmp "$T" "$D/again.tar"
python -m unittest -v checks.v5.test_package
python manage.py test preview.test_release.Visitor preview.test_release.Archive
python -m preview.audit
python -S -m checks.v5.recount
ruff check checks/v5
ruff format --check checks/v5
git worktree remove "$D/source"
```

For HTTPS use a non-root Linux user, OpenSSL, a maintained NGINX build with TLS and NSS certutil (libnss3-tools). Install Playwright and axe-core separately. Set CHROMIUM and NGINX_BIN to local executable paths if needed. The harness uses a temporary CA with a temporary browser HOME, loopback only and no TLS verification bypass. It removes its test certificates and closes its listener. The non-browser transport run needs only Python, OpenSSL and NGINX.

```bash
python -m pip install playwright==1.62.0
npm install --prefix "$D" --ignore-scripts --no-audit --no-fund axe-core@4.14.1
# If CHROMIUM is unset, provision a compatible local Chromium with Playwright.
python -m checks.v5.https "$OWNER_ZIP" "$T" --browser
# Separate terminal in the same virtual environment, stop after guest tests
# LAB_MODE=visitor python manage.py runserver 127.0.0.1:8897 --noreload
python checks/visit.py
mkdir "$D/shots"
SHOTS="$D/shots" python -m checks.preview_v4 "$OWNER_ZIP"
for shot in "$D"/shots/*.jpg; do cmp "$shot" "docs/v4/$(basename "$shot")"; done
python -m checks.accessibility "$OWNER_ZIP" "$D/node_modules/axe-core/axe.min.js"
```

## ASTRA observations

- The original owner ZIP matched a fresh #17 build byte for byte. [QALQON #19](https://github.com/Matt6548/script-evidence-lab/pull/19) self-tests passed 11/11. Both ZIPs passed the exact-byte verifier run by ASTRA. A payload-only check cannot establish container integrity. The two TAR builds matched. Each contains exactly 42 HTML pages, 9 resources and one manifest, 1,688,292 bytes total before packaging. All member bytes match.
- Five packaging tests and eight visitor/export tests passed. Ruff passed for checks/v5. [QALQON #15](https://github.com/Matt6548/script-evidence-lab/pull/15) at `0de7d6433ec22092dbaceb6f7e8681883945f6e8` covers earlier components. No inference or account acceptance is inferred from those results.
- Chromium checked 168 file layouts (360, 390, 768 and 1440 px), 42 nested HTTP layouts (390 px), 36 visitor layouts and a separate overlapping guest run of 108. No unexpected requests, browser errors or cookies in the preview matrix. Axe reported no violations or incomplete rules in 84 file scans. All six fresh file screenshots matched the #17 JPEGs byte for byte. Manual assistive technology, real Windows/Android and non-Chromium browsers remain unverified.
- The loopback certificate validated under TLS 1.3. All 53 GET and 53 HEAD responses matched the expected status, MIME, length, headers and body semantics. Fourteen excluded routes returned 404 and four other methods returned 405, with the same security headers. All 84 HTTPS layouts (390 and 1440 px) passed the browser checks. No external host was deployed or tested.
- Separate anonymous HTTPS-only checks of the 23 manifest citations returned 16 final HTTP 200 responses, including #10. Six Met pages returned 429. The KMNIST DOI returned a 302 to plain HTTP, which was not followed. A direct HTTPS probe of the destination returned 503. Recheck before any public presentation. Response codes alone cannot verify content or rights.

## Numerical audit outside the exhibit

[Recount](../../checks/v5/recount.py) reads only the two pinned #16 Git blobs in [BOSH #18](https://github.com/Matt6548/script-evidence-lab/issues/18). The 195 unique text rows and 341 visual rows reproduce BOSH's counts. No new model, preprocessing, label verification or threshold tuning. The visitor keeps V3 results only.

| Actual group | Predicted dedication | Predicted funerary | Withheld | Shuffles admitted | Restoration errors / answers |
| --- | ---: | ---: | ---: | ---: | ---: |
| Dedication | 1 | 33 | 61 | 15/95 | 36/50 |
| Funerary | 1 | 83 | 16 | 22/100 | 24/52 |

Fusion made 34 errors among 118 answers. Only two answers predicted dedication. Dual admissions were 27/28 same-frame, 9/28 clean and 7/28 degraded across seven object groups. Each admitted positive had the expected object ID. Pixel, gradient and dual admissions among 257 correlated negatives were 0, 8 and 0 respectively. Zero observed dual admissions cannot establish zero risk. All three scientific screens remain **HOLD**. VERITAS owns the [separate V5 protocol](https://github.com/Matt6548/script-evidence-lab/blob/301e4ae67ee37fddcea65199c1c26bdce68404d1/research/veritas/v5/PROTOCOL.md).

## Hosting checklist · all release gates remain open

- [ ] QALQON independently verifies the exact ZIP and TAR, embedded scripts and notices, route exclusions, privacy, browser behavior and accessibility. Record the tested hashes and decision. A developer rerun cannot grant acceptance.
- [ ] Review [notices](../../preview/notices.txt) and [rights register](../v4/README.md#dependencies-licenses-and-credits). Retain The Met CC0 credits, KMNIST and EDH CC BY-SA 4.0 obligations, I.Sicily CC BY 4.0, and both OFL 1.1 font notices. Obtain the owner's software license decision. Resolve external citation checks and review public wording with BOSH.
- [ ] Obtain explicit owner authorization for the specific origin, hashes, audience and hosting plan. No public invitation, production, paid service or main merge under this directive. Any change to frozen bytes requires a new revision, fresh pins and full review.
- [ ] After authorization, use a dedicated origin and a new empty, read-only root containing only the verified 52 regular files. Exclude both archives, repository, symlinks, dotfiles, server configuration, keys and build logs. No backend, accounts, uploads, model, third-party assets, telemetry, cookies, service workers, injectors, directory listing or fallback route.
- [ ] Keep [static.conf](static.conf) and the exact locations from `python -c 'from checks.v5.https import routes; print(routes(), end="")'` in separate configuration files outside the root. Include the generated inventory as inventory.conf. Configure trusted TLS, certificate renewal and HTTP-to-HTTPS redirect at the edge. Confirm a year of HTTPS support before enabling HSTS. No preload or subdomain policy. Require CSP including frame-ancestors in the **response header**, DENY, nosniff, no-referrer, restrictive permissions and no-store, including errors. Verify the final edge preserves these headers.
- [ ] Disable access logs, inspect provider log handling, limit error retention and restrict operator access. Repeat transport, byte, citation and browser checks at the approved origin. On any mismatch withdraw the route, preserve minimal evidence and revert only to an already approved version, otherwise stay offline.

The harness reuses [NGINX](https://nginx.org/LICENSE) under its two-clause BSD license as a local test dependency. No server binary is shipped. References include [NGINX headers](https://nginx.org/en/docs/http/ngx_http_headers_module.html), [TLS](https://nginx.org/en/docs/http/ngx_http_ssl_module.html), [MDN framing](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/frame-ancestors) and [OWASP headers](https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Headers_Cheat_Sheet.html).
