# VERITAS V7 · Do letter patterns travel between editions?

18 December 2026 · [BOSH V7](https://github.com/Matt6548/script-evidence-lab/issues/22#issuecomment-7833565053) · Internal review

**Two scientific HOLDs.** On a different Latin edition the simpler nearest-neighbour rule scored slightly higher than the boundary combination. Preserving the ends of scrambled inscriptions exposed a major weakness of the old filter. A permutation check rejected most such controls but answered only one of 36 real dedications. None of the experimental methods or cohorts enters the visitor release.

[Plan](PLAN.md) · [How to reproduce](REPRODUCE.md) · [Source and rights register](SOURCES.md) · [Text results](results/text.json) · [Image results](results/vision.json)

| Scope | Git commit |
| --- | --- |
| Unchanged VERITAS #25 | 23d6604995ca2ec0b5f1130ffc64fcb269acb455 |
| Protocol recorded before V7 scoring | adbd2a9f7575f5af13a34be6e4fefdf4e46eb1ef |
| Measurements, tests and local audit tools | d7a94808d8c2474a4f38beab04eba2e0ec36ac6d |

## Educational release evidence

Rechecked the actual private ZIP from [ASTRA #27](https://github.com/Matt6548/script-evidence-lab/pull/27) at 33d13ade3f792625ce82b2f928cc47aef7f03d80 against the actual baseline from ASTRA [#24](https://github.com/Matt6548/script-evidence-lab/pull/24) at 4e6f0ebc06e348c8a52f0a94823ff1e67101e764. [The checker](preview7.py) reads the 120 text and 384 geometry rows from V3. For each EN, RU and UZ methods document it compares 40 fractions in document order and two pairs of discordant counts. All 120 fraction occurrences and six pairs agree in each archive. Only notices.txt and manifest.json changed among 54 files. The third-party credit section, external target list and 52 other payloads are unchanged. ASTRA’s V7 archive audit also passed. This is a static content check covering repeated translations of the same results. It does not establish translation accuracy, browser behavior, licensing or acceptance.

The separately pinned lesson reproduced 31/52 dedication errors and 11/60 funerary errors, 42/112 overall. Eight withheld cases were all dedications. Keep this lesson private. The host manifest still reads HOLD. The review covered no remote origin, provider credentials, browser run, public launch or live inference. No change requested to scientific counts in #27. Approval of the notice and acceptance of the new exact archive remain separate. The I.Sicily DOI redirected to Zenodo via HTTPS but returned 403 here. The [DataCite record](https://api.datacite.org/dois/10.5281/zenodo.2556743) resolved the same identifier to ISicily full public release v1.0.1. The existing pinned GitHub source remains important for verification. No live DOI access PASS. Any new release pin requires review before the checker accepts it.

## External Latin test

The test set comes exclusively from *Inscriptions of Roman Tripolitania* (IRT 2009). Of 1,018 XML entries, 336 failed the edition, language or tag checks, 155 had other labels, 426 had complex markup, 25 failed length or alphabet restrictions and two met the overlap rule. Retained 36 dedications and 24 funerary inscriptions, plus 14 honours reserved for the out-of-scope challenge. EDH supplied 300 balanced references and 117 calibration cases, excluding both Libyan rows. No evaluation on those 417 rows. No use of IRT for reference weights or cutoff selection.

| Forced choice | Dedication correct | Funerary correct | Balanced accuracy |
| --- | ---: | ---: | ---: |
| Fixed majority tie | 0/36 | 24/24 | 50.00% |
| Nearest length | 16/36 | 8/24 | 38.89% |
| Nearest unigrams | 16/36 | 17/24 | 57.64% |
| Nearest 2–4 grams | 30/36 | 19/24 | **81.25%** |
| Body centroids | 22/36 | 24/24 | 80.56% |
| Prefix and suffix centroids | 22/36 | 22/24 | 76.39% |
| 70% body and 30% edges | 22/36 | 24/24 | **80.56%** |

Balanced accuracy is the mean of the two recalls. The n-gram neighbour was uniquely correct in 11 disagreements and the combination in eight. The small score gap does not establish superiority. The 89.50% from V6 describes a different, retrospective evaluation. Edge tokens are proxies for formulaic beginnings and endings. They do not constitute a Latin morphological parser.

### What the threshold missed

The V6 rule was recalibrated on EDH control margins only (cutoff 0.04936022). V7 also requires that at most one of 39 interior permutations reaches the observed absolute body margin. Each keeps the outer four letters on each side. The statistic (1 + exceedances including ties) / 40 is discrete. It measures contrast against rearrangements under a specific null, not a probability of historical correctness.

| True class | V6 rule answered | Wrong | With permutation check | Wrong | 95% interval for new coverage |
| --- | ---: | ---: | ---: | ---: | ---: |
| Dedication | 5/36 | 2/5 | **1/36** | 0/1 | 0.5–14.2% |
| Funerary | 21/24 | 0/21 | **10/24** | 0/10 | 24.5–61.2% |

By predicted group the old errors were 0/3 and 2/23, respectively. New errors were 0/1 and 0/10 with descriptive 95% Wilson upper bounds of 79.3% and 27.8%. Both coverage floors failed. The new rule withheld 49 of 60. The absence of errors among eleven answers is weak evidence.

| Preserved by control | Dedication old → new | Funerary old → new |
| --- | ---: | ---: |
| Length and letter counts | 3/36 → 0/36 | 4/24 → 0/24 |
| Also first four letters | 6/36 → 0/36 | 14/24 → 0/24 |
| Also last four letters instead | 3/36 → 0/36 | 8/24 → 0/24 |
| Both ends | 6/36 → 0/36 | **18/24 → 1/24** |

Among 14 honours the old rule admitted one, the new rule none. The upper Wilson bound for 0/14 is 21.5%. Controls share source inscriptions. One shuffle per outer control and 39 inner draws per decision limit precision. Wilson intervals are descriptive and ignore common places and repeated formulas.

### Confounding and sensitivity

- Removing four letters from both ends gave 14/36 and 20/24 correct, balanced accuracy 61.11%. Trimming also shortens texts. This comparison alone cannot identify a causal formula effect.
- Matched 20 opposite-label pairs without replacement within exact catalog findspot keys. Mean absolute log length ratio fell from 0.945 across all cross-class pairs to 0.517, and mean total variation of letter frequencies from 0.341 to 0.298. Residual imbalance remains. On the subset the combined rule got 12/20 and 20/20 right. The guard answered 1/20 and 8/20.
- Lepcis Magna contributed 48/60 primary cases. Expansion markup occurred in 55/60, leaving only five examples without it. Full breakdowns by class, place and expansion status are in the results. Place keys vary in granularity. Catalog labels and object identity require expert checking. No recovery of missing letters or translation was tested.

## Photographs from a second institution

New Met collection numbers, distinct from the V6 British Museum series and previous Met examples. In the fixed range of 40 records, one catalog response was unavailable, seven failed rights checks and six lacked a pair. All 26 retained objects used two different web-large JPEGs, 52 distinct byte and grayscale hashes. The first additional image may show detail, an alternative presentation or part of an ensemble. Gallery membership follows the catalog. Common photographer, crop overlap, and physical identity were not independently established.

| Method | Synthetic 90° accepted | Other view accepted | Wrong among other-view answers | View ties | Absent false admissions | Tile false admissions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| V5 upright | 0/26 | 5/26 | 1/5 | 13 | 1/26 | 1/26 |
| SIFT angles reset | 1/26 | 7/26 | 0/7 | 9 | 0/26 | 4/26 |
| Oriented SIFT | **26/26** | **7/26** | 0/7 | 14 | 0/26 | **4/26** |

Orientation helped on synthetic rotation. The two SIFT conditions shared six real-view admissions and exchanged one each. Resetting angles reuses detected SIFT keypoints and changes the descriptor orientation. All three rules use V5 affine verification with duplicate coordinates suppressed before consensus. Oriented SIFT had nine unique correct view leads and admitted seven. Coverage was 26.9% (95% Wilson 13.7–46.1%). The error upper bound among seven answers was 35.4%. Absent controls tied 20/26 times. Tile admissions reached 15.4% (6.2–33.5%). Both coverage and tile gates failed. A tile match can reflect surviving local detail. These tests cannot validate sign reading.

### CPU time

Process CPU milliseconds, median / 95th percentile, one pass on Xeon Platinum 8573C, single-thread configuration. No download, gallery build or reference preparation in the measured section. [Text timing](results/text-ms.json) covers each real string including all baselines and 39 permutations (74 inputs). [Vision timing](results/vision-ms.json) covers query description and comparison to 26 references for each real view. These are local measurements, not browser or service latency guarantees.

| Path | Median ms | p95 ms |
| --- | ---: | ---: |
| Text | 5.6 | 11.7 |
| Upright | 247.8 | 469.1 |
| Reset | 172.1 | 325.0 |
| Oriented | 149.8 | 198.1 |

**Next decision.** Keep the simpler nearest n-gram method as a comparator. Before changing thresholds, obtain a fresh multi-site cohort with expert-confirmed functions and independent photographic overlap labels. Preserve the failures above. No weights, new public datasets, visitor submissions or automated learning.
