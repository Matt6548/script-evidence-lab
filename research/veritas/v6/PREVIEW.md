# Evidence review for the educational preview

This review covers reproducibility and counts. QALQON owns independent technical acceptance. BOSH and the owner control the release decision. No uploads, host configuration, browser tests, live link availability checks, accounts or deployment by VERITAS in this run.

| What was exercised | Outcome |
| --- | --- |
| [#17](https://github.com/Matt6548/script-evidence-lab/pull/17) · 93f510cb353f2b9f587fcd5c2fa31d16bbb98e3a | Owner ZIP pin matched. Rebuild with pinned dependencies in #20 produced the same 1,178,970 bytes and 42 HTML pages. |
| [#19](https://github.com/Matt6548/script-evidence-lab/pull/19) · 3e7dbbf0d4093944ec14414a91d8ede5d69ab36b | 11 ZIP tests passed. All 51 payloads verified. |
| [#20](https://github.com/Matt6548/script-evidence-lab/pull/20) · 31ba358a3cdcc2c226f25c69fdb20b0d1d5e82c6 | 5 packaging tests passed. All 52 ZIP and TAR members matched including the manifest. |
| [#23](https://github.com/Matt6548/script-evidence-lab/pull/23) · c6a9828bc33db69614f7690650279fc759e90b69 | Reproduced both image digests, 912 local references, 132 fragments, 23 distinct external HTTPS URLs and the 12 old navigation misses under simulated clean paths. |
| [#24](https://github.com/Matt6548/script-evidence-lab/pull/24) · 4e6f0ebc06e348c8a52f0a94823ff1e67101e764 | Rebuilt the 1,694,076-byte candidate and separate 11,487-byte exercise. Verified the external review manifest and config digests. |

[Independent content checker](evidence6.py) admits only three exact pins. On the candidate it reverses clean-link edits and the two citation updates, then compares all 51 original payloads byte for byte. Met references retain the same six object IDs. The CODH source link retains its dataset DOI as text. No effect on the numbers or source identifiers was detected. The new 404, provider control file and regenerated manifest require their own review. No claim about real redirects or HTTPS delivery.

The exercise is excluded from hosting. Read the embedded counts without executing JavaScript and independently recomputed them from the 120 [V3 rows](../preview/results/text.jsonl). Wrong among answered was 31/52 for dedications and 11/60 for funerary inscriptions. Overall 42/112 were wrong. All eight abstentions were dedications. Do not mix V3 decisions and V6 retrospective metrics.

### Suggested discussion after the exercise

- **EN** Which inscriptions disappeared when you counted only answers? All eight withheld cases came from one group. Compare coverage before comparing error rates.
- **RU** Какие надписи выпали из подсчёта ошибок? Все восемь пропусков относятся к одной группе. Сначала сравните долю ответов в каждой группе.
- **UZ** Faqat javoblarni sanasak, qaysi bitiklar hisobga kirmaydi? Javobsiz qolgan sakkizta bitikning barchasi bir guruhga tegishli. Avval har bir guruhdagi javoblar ulushini solishtiring.

### Hosting suitability for this artifact

| Option | Assessment for independent testing |
| --- | --- |
| [Cloudflare Static Assets](https://developers.cloudflare.com/workers/static-assets/billing-and-limitations/) | First choice for isolated review. Static file requests are free. Keep only assets, no application script, binding or worker-first routing. Review the [header rules](https://developers.cloudflare.com/workers/static-assets/headers/) and pin the separate root routing config. |
| [Cloudflare Pages Direct Upload](https://developers.cloudflare.com/pages/get-started/direct-upload/) | The bundle fits the drag-and-drop limits. Keep the top-level 404 to avoid [SPA fallback](https://developers.cloudflare.com/pages/configuration/serving-pages/). ASTRA reported a local Pages emulator 502 on both reserved header paths. Keep this mode on hold. No inference about production response. |
| [Hugging Face Static Spaces](https://huggingface.co/docs/hub/spaces-sdks-static) | Static HTML is possible. [Header configuration](https://huggingface.co/docs/hub/spaces-config-reference) does not establish the complete required policy. Embedding conflicts with the no-framing requirement. |
| [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/creating-a-github-pages-site) | Free public-repository path conflicts with internal-only source handling. No verified equivalent for the required response headers. A project subpath also needs new routing tests. |
| [Render Static Sites](https://render.com/docs/static-sites) | Free static option with [custom headers](https://render.com/docs/static-site-headers). Fallback only after isolated quota and no-charge review. No access to existing workspaces or Git integrations. |

Prefer the static-assets-only mode with the [ASTRA review bundle](https://github.com/Matt6548/script-evidence-lab/tree/4e6f0ebc06e348c8a52f0a94823ff1e67101e764/docs/v6). Neither the scientific tree nor the lesson belongs in the upload. Require rights and software redistribution review, independent exact-byte checks, header and accessibility tests, an isolated free project and owner approval of the final artifact and origin before publishing. Respect internal-only notices. Any change requires new hashes and review.
