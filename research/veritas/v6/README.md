# VERITAS V6 · What survives a change of source?

17 December 2026 · Internal research for [BOSH #22](https://github.com/Matt6548/script-evidence-lab/issues/22). **Both scientific screens HOLD.** No release, deployment, public inference, recognition, training or decipherment. The educational preview has its own acceptance process.

[Protocol before scoring](PROTOCOL.md) · [Reproduce](REPRODUCE.md) · [Attribution and limits](RIGHTS.md) · [Static evidence review](PREVIEW.md)

| Stage | Git revision |
| --- | --- |
| Unchanged #21 | 2c88c9131e175d350b5254ce2d6f4816c3c2cd4c |
| Registered plan | ae1eb779bbd7268eb9226cd987221ab66985445b |
| Measurements, code and tests | f2699f7145a100b56b194706ba36877a899992f1 |

## Latin catalog function

A held-out country tests whether formulaic letter patterns travel across modern catalog regions. The 419 Latin scholarly editions were all studied in earlier experiments. We held out each of 30 countries in turn and used another 63–96 rows from whole countries for the control threshold. Each reference set had 100 dedications and 100 funerary inscriptions. HD, TM, ancient-place identifiers and normalized strings are distinct. Modern countries are imperfect proxies for historical communities. Spain contributes 89 rows. Scores pool cases across countries before averaging the two class recalls.

| Forced decision | Balanced accuracy |
| --- | ---: |
| Majority with fixed tie rule | 50.00% |
| Unigram nearest | 62.34% |
| Character 2–4 gram nearest | 75.50% |
| Character 2–4 gram centroids | 86.64% |
| Centroids plus prefix and suffix features | 89.50% |

The last rule got 186/207 dedications and 189/212 funerary cases right. Against unigram, the difference was +27.17 percentage points, paired 95% percentile range +23.89 to +30.70 from 2,000 country resamples. This describes variability in the recorded predictions with overlapping reference sets. No refitting in the bootstrap. The smaller boundary feature ablation corrected 29 centroid errors and introduced 17. Its net gain of 12 cases has no separate confirmatory test.

| Actual group | Answers | Errors among answers | Abstentions | Admitted letter shuffles |
| --- | ---: | ---: | ---: | ---: |
| Dedication | 121/207 | 0/121 | 86 | 15/207 (7.25%) |
| Funerary | 117/212 | 0/117 | 95 | **32/212 (15.09%)** |

The abstaining rule answered 238/419. By predicted group there were 0/121 and 0/117 errors as well. Descriptive Wilson upper limits are 3.08% and 3.18%, ignoring dependence. No guarantee on new data. The 10% shuffle ceiling failed for funerary texts. Of those 32 admissions, 25 still voted funerary and seven voted dedication. Letter composition can survive destroyed order. No post-test threshold change. The 181 abstentions cannot count as correct. No restoration experiment here.

[Row scores](results/text.jsonl) use a signed dedication minus funerary similarity margin and the fold-specific absolute cutoff. Join on HD to the [source cohorts](RIGHTS.md). [Full tables](results/text.json) include both error denominators, rejections and failure reasons. For the selective row, mean recall includes abstentions as misses. Forced methods always answer controls.

## Photographic transfer

1,963 JPEG entries inventoried across eight pinned repository projects. Eight previously used exposures excluded. Selected 120 distinct original digests, including 64 gallery references, 32 other views and 24 second-series exposures. Seven new objects contribute primary queries. The previous brickstamp remains a gallery distractor with its own separate query results. Five new projects have multiple qualifying date and camera groups. These are acquisition proxies within one institution. We cannot establish independent photographers, shared field of view or object identity from EXIF.

| New objects only | Probes | Pixel | Single scale | Two scales | Two scales + spread |
| --- | ---: | ---: | ---: | ---: | ---: |
| Same frame, synthetic affine and light change | 28 | 24 | 28 | 28 | 28 |
| Another exposure, main series | 28 | 0 | 6 | 8 | **6** |
| Another acquisition group | 20 | 0 | 1 | 1 | **1** |
| True object removed | 28 | 0 | 0 | 0 | 0 |
| Similar category only, true object removed | 20 | 0 | 0 | 0 | 0 |
| Rearranged tiles, true object present | 28 | 0 | 5 | 7 | **1** |

Cells count admissions. Every accepted positive had the repository label. Every accepted control counts as a false admission. The last three controls overlap. The tile control tests spatial coherence and preserves local patches, so a hit need not mean object confusion. The sole surviving tile case was Mentuemhat, bin 0, with eight spatial inliers. Requiring support in three quadrants of both images removed six tile admissions and two valid other-view admissions relative to two scales alone. It retained four of the six single-scale other-view successes and added two different ones.

On other views, the spatial rule answered for three of seven new objects (Kouros 1/4, Mentuemhat 3/4, Ry 2/4). Gudea gave the only successful separate-acquisition query. Ties occurred in 17/28 other views, 18/20 separate acquisitions and **20/20** hard negatives. The hard negative result cannot establish discrimination. Only five objects inform the cross-acquisition result. Frame-level binomial intervals would exaggerate precision. The 50% coverage gate failed on both real photograph strata. No pooling with synthetic positives.

[Photo inventory](photos.json) · [Score matrices](results/vision.jsonl) · [Per-object and pooled results](results/vision.json). Scores per gallery object are maximum pixel cosine, single-scale inliers, two-scale inliers and spatially supported inliers in that order. Maxima can come from different references. The source-absent and hard trials are deterministic restrictions of each view row. Confidence, identity, dates and readings cannot be inferred from inlier counts.

## Next experiment, outside this candidate

Seek rights-cleared photographs from a second institution with independent object IDs, acquisition provenance and overlap annotations. Freeze a new test set before comparing an orientation-aware baseline and compact frozen embeddings. Keep a separate set of plausible lookalikes, fragments and inscriptions from unrelated functions. For text, challenge boundary dependence with held-out editorial sources and controls that preserve endings. Require two independent reviews of the edition, license and disputed labels before admitting new knowledge. Record dissent and source version. No submission intake or automatic learning.
