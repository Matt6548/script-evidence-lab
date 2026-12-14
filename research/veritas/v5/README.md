# VERITAS V5 · Coverage before claims

Internal review for [BOSH #18](https://github.com/Matt6548/script-evidence-lab/issues/18). **HOLD** for historical performance, restoration, operational inference, model learning and release. A separate educational exhibit may be considered on its own evidence. No new data or experimental methods integrated in ASTRA. No private inputs, server, accounts, training, model selection on test, claim of decipherment or external outreach.

| Frozen stage | Revision |
| --- | --- |
| V4, unchanged | 4d6c5acc0b2eb74957dc32f83139112df241a963 |
| [V5 protocol](PROTOCOL.md), before new screening or scoring | 301e4ae67ee37fddcea65199c1c26bdce68404d1 |
| [Cohorts](inputs) and measurement code, before calibration | e1e043a79371aaf3a53161fac985d95545976ce4 |
| [Development calibration](results/calibration.json), before test | d8e67891f1c54a4e66e9e5dfbb2fb5475b647893 |

[Rights and attribution](RIGHTS.md) · [recount](results/audit.json) · [all results](results/summary.json) · [text measurements](results/test.jsonl) · [image scores](results/visual.jsonl) · [reproduction](REPRODUCE.md)

## Static evidence and the independent numerical audit

Recounted #16 from its two raw Git blobs. Confirmed all BOSH headline counts, including 116 funerary predictions and 2 dedication predictions among 118 answers. Within these predicted classes there were 33 and 1 errors respectively. Among actual dedications there were 33 errors in 34 answers. A pooled score obscures this failure. Visual dual admissions were 27/28 same, 9/28 other exposures and 7/28 degraded. The 257 correlated controls admitted 0 dual, 0 pixel and 8 gradient matches.

Built ASTRA #17 at 93f510cb353f2b9f587fcd5c2fa31d16bbb98e3a twice. Both ZIPs and the existing private owner copy compared byte-identical at 1,178,970 bytes. SHA-256 `0555e699f9c9a117c51774ec74773de95841bb0b1bc4f40f1c4ebd14fbc0e0bb`. Checked all 51 entries against the pinned manifest plus manifest bytes. 42 HTML documents and nine other payloads total 1,678,909 uncompressed bytes. The #19 checker also passed the actual owner archive and a rebuild. Literal checks found none of 299 V4/V5 HD IDs in the payloads. That scan cannot rule out arbitrary encodings or sensitive content in general. The exhibit still shows the recorded #13 study. No new photo, test row, development score or worker is proposed for distribution.

These are VERITAS reproductions. QALQON retains the independent decision. Browser and physical-device testing were **not performed here**. No working local Chromium binary. Owner software rights, static QA, BOSH scope review and explicit hosting approval remain separate gates.

## New Latin cohort

From 30,762 previously unreviewed EDH candidates, 688 dedications and 1,015 funerary editions passed the V3 filters. Excluded 1,597 repeated ancient places and one near duplicate, trimmed one for balance. The retained 104 have unique HD, TM and place IDs across splits. Per class 20 references, 10 development and 22 test. No HD or TM overlap with retained prior texts, no shared EDH place, and a substring and trigram guard. This is a balanced transfer test, not a population estimate. Place IDs are imperfect object and provenance proxies. Formula families, chronology and editors may remain related. Independent catalog function tags serve as labels. No new expert annotation or verification against stone.

| Policy | Correct / 44 | Answers | Wrong among answers | Shuffles accepted / 44 |
| --- | ---: | ---: | ---: | ---: |
| Majority, deterministic tie | 22 | 44 | 22 | 44 |
| Unigram nearest | 30 | 44 | 14 | 44 |
| TF-IDF nearest | 32 | 44 | 12 | 44 |
| Top-three mean within class | 32 | 44 | 12 | 44 |
| Calibrated singleton | 15 | 16 | 1 | 0 |
| Singleton + support, primary | 14 | 15 | 1 | 0 |

Raw baselines always choose a class. Class-conditional rank sets use within-class development scores and inclusive ties. Both ambiguous and empty sets abstain. The additional support cutoff is strictly above 9/19, the frozen development shuffle percentile. This filter removed one correct answer and no additional shuffled inputs. No guarantee on future coverage or conditional risk, especially after filtering and with ten development items per class. The rank fractions are not posterior probabilities. Each test row includes its paired permutation. No statistical claim from a two-hit difference.

| Actual class | Predicted dedication | Predicted funerary | Abstained | Answer coverage | Error among answers |
| --- | ---: | ---: | ---: | ---: | ---: |
| Dedication | 10 | 1 | 11 | 11/22 | 1/11 |
| Funerary | 0 | 4 | 18 | 4/22 | 0/4 |

Among predictions, 10/15 were dedication (0/10 wrong), 5/15 funerary (1/5 wrong). True funerary coverage was 18.2% (descriptive Wilson 95% interval 7.3–38.5%), below the frozen 50% floor. The 0/4 conditional error interval extends to 49.0%. Correct answers cover just 14/44 queries. **Function HOLD.** The changed corpus and methods preclude a causal improvement claim relative to V4. Restoration was not reevaluated.

## Local matching and registration

Seven new objects, 60 distinct JPEG digests, four folds. In [each row](results/visual.jsonl) the gallery maps a catalog object to pixel cosine, mutual patch count and affine inlier count, in that order. The Harris-style detector retains at most 300 peaks. Local 32-pixel gradient patches use 16 spatial cells and eight unsigned bins, square-root normalization, mutual matching and a ratio filter. Seeded affine consensus rejects degenerate triples. Counts below six or leads below three abstain. [Source records](inputs/photos.json) include exposure timestamps, models, file paths and digests. Other exposures use nonadjacent photographs without synthetic rotations. Negative portrait galleries omit the true object and include the four other heads. These are category-matched controls without independent difficulty ratings.

| Condition | Pixel admitted | Local matches admitted | Affine inliers admitted |
| --- | ---: | ---: | ---: |
| Synthetic affine | 25/28 | 28/28 | 28/28 |
| Illumination | 28/28 | 28/28 | 28/28 |
| Both | 25/28 | 28/28 | 28/28 |
| Real other frame | 0/28 | 5/28 | 4/28 |
| Other series, one object | 0/4 | 0/4 | 0/4 |
| Other portraits only, negative | 0/20 | 0/20 | 0/20 |
| Shuffled tiles, negative | 0/28 | 4/28 | 3/28 |

All admitted positives matched the catalog object. A result can exploit a shared background or support. The four accepted real probes were on four different objects. Three matched even after shuffling tiles, with 19, 6 and 8 inliers respectively. The null destroys global layout but preserves local neighborhoods. This makes the failure relevant to claims of whole-object registration. No independently annotated keypoint geometry, pose or symbol identity.

**Tie diagnostic added after scoring.** Raw other-frame top-1 was 9/28 pixel, 9/28 local, 7/28 registered. Unique correct leaders were 9, 8 and 6. On the two Ain Sakhri series, all four registered trials scored zero for the entire gallery. Lexical tie-breaking alone gives 4/4 raw hits, with zero unique wins and zero answers. The summary retains the prespecified raw hits and adds tied_leads and unique_hits. No gate or measurement changed. Both series have same-day Nikon D5100 EXIF. Across-series generalization is untested beyond this single item. The 164 rows are correlated. No binomial confidence from treating them as independent objects.

**Visual HOLD.** Other-frame and cross-series coverage fail. Series risk is undefined, only one cross-series object is available, and tile admissions exceed 5%. Next study needs independently labeled acquisitions across days and cameras, and spatially distributed correspondence checks. It would require a fresh freeze and untouched groups.

## Internal presentation

Start with the fixed Met example and ask what a rotation can establish. Show the high-scoring alternative with a different provisional outline. Distinguish object metadata, editorial labels and algorithmic similarity. Only then show the separate V5 coverage graphic and the cross-series ties. The trilingual brief is a private rehearsal aid. No invitation, partnership, external publication, license grant or operational capability is implied.
