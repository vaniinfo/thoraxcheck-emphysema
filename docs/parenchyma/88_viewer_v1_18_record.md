# 88. Viewer v1.18: 5 % research reference shown for comparison

*2026-12-27. Approved as V01–V02 (D52). **Status: proposed candidate.** Not accepted, not frozen, not sent. No person has looked at the pages. Display only: no measurement, engine, acquisition rule or earlier viewer changed.*

## 1. Why

v1.17 shows the 5 % comparison only when all scan information is recorded and suitable. That is the case for none of our present scans, so readers never saw it. v1.18 shows the comparison for every valid whole-lung measurement and says in the same box why it must not be interpreted.

The 5 % value stays a **proposed research value**. It is not a diagnostic cut-off and not validated.

## 2. What the page shows

One box below the method selector, for the whole lung only:

| Part | Content |
|---|---|
| Notice, scan information incomplete or unsuitable | "Research reference shown for comparison only; acquisition requirements not met or not confirmed. Criterion not applied for interpretation." |
| Notice, everything confirmed | requirements are met; this does not verify anatomy, clinical suitability or clinical validity |
| Acquisition state | incomplete or unsuitable, with every known problem and every missing item, exactly as v1.17 decides them |
| Table, Methods A–D | percentage with a grey bar and a line at 5 %, voxel counts, volumes, comparison |
| Comparison | "At or above 5% research reference", with "(exactly 5%)" where it applies, or "Below 5% research reference" |
| Methods on different sides | "Methods differ relative to the 5% research reference", marked as arithmetic only |
| Limits | not a diagnosis; which measured lung to use is not decided; not validated for lung without edges, vessels or airways; masks not reviewed by a person |

**Rules**
- The comparison uses whole voxel counts: 100 × low ≥ 5 × measured. A value shown as 5.00 % that lies beside the line carries a note.
- The box always counts voxels **at or below −950 HU**. If the reader selects "below −950 HU", the box says so. The alternative comparison appears only in "Compare the four measurements", named as an alternative count.
- No comparison for lobes, combined regions or an ROI.
- **No result** when there are no measured voxels, or when counts are missing, impossible or contradict the stored percentage. Such a method is also left out of "methods differ".
- **No result after a failed technical check:** geometry not valid, lung cut off, lung mask not plausible, or scan on the exclusion list. *This is our reading of "never override a refusal". Please confirm.* **Confirmed for this point only on 2026-12-27 (D56); details in [90](90_checkpoint_2026-12-27.md) §4.**

**CSV:** every row of v1.17 stays, except for the version label. New rows start with `reference` and carry `reference_display_v1`: status, reasons, counting rule, method, numerator, denominator, comparison, "comparison only" and mask review, each in its own row. The strict count has its own rows, marked as not the reference definition.

## 3. How it is built

- `configs/viewer_reference_display_v1.json`: texts and rule. The build stops if it does not match the criterion file.
- `src/lung_ct/qct/reference_display.py`: reads the stored counts and the finished acquisition check.
- `scripts/parenchyma_viewer_assets_v1_18.py`: the complete list of replacements over v1.17.
- `scripts/build_parenchyma_viewer_v1_18.py`: converts a finished v1.17 page. It opens no CT or mask file and measures nothing.

The exact counts were already stored in the v1.17 pages, so no new measurement was needed. Built: PQ-05, PQ-21 and PQ-71, local only.

## 4. Tests

| Test | Result |
|---|---|
| Unit tests `tests/test_reference_display.py` | 56 passed |
| 15 synthetic pages with known answers, Edge | 1,466 of 1,466 |
| The same pages, Chrome | 1,466 of 1,466 |
| Three real pages, Edge: panel, counts, CSV | 282 of 282 |
| Direct comparison with v1.17 in the browser, three pages | 651 of 651 items equal |
| PQ-05 in Chrome: the same checks and comparison | 94 of 94; 217 of 217 items equal |
| CT block, mask block and all stored values against v1.17 | identical, 3 pages |
| v1.15 and v1.17 rebuilt (PQ-05) | byte-identical |
| v1.15 freeze record | 22 of 22 |

**Synthetic cases:** below, exactly at and above 5 %; shown as 5.00 % but below; no low voxels at all; empty method; damaged counts; each acquisition state; contradictory or invalid entries; methods on both sides.

**The direct comparison** repeats the same actions on both versions: three views, native images, averages, MIP and MinIP, two windows, reset, full screen, all methods, both counting rules, regions, histograms, overlays, ROI and CSV.

**Earlier browser suites on v1.18 (PQ-05): the same known failures as v1.17, no others.** The older tests were not edited.

| Suite | On v1.18 | On a test copy* | Reason |
|---|---|---|---|
| Controls | 110 of 114 | 113 of 114 | version label (2), default counting rule (1), CSV field names (1; also on the copy) |
| Main viewer | 36 of 38 | 38 of 38 | default counting rule (2) |
| Projections | 12 passed, 1 failed, then stopped | 15 of 15 | knows only the labels v1.14 and v1.15 |
| Display, ROI, regions | 26 of 26, 23 of 23, 1 of 1 | the same | – |

*\*A local copy with the label "v1.15" and the old default rule. List of accepted failures: `configs/viewer_v1_18_expected_differences.json`.*

**Faults found while testing:** three in our new tests, none in the page. One word search also matched parts of longer words, one check read a closed section as empty, and the comparison started two browsers at the same moment and hung. All three were corrected and the tests run again completely.

## 5. Limits

- Technical checks only. No person has tested whether the box is understood, and no one has checked the anatomy.
- Showing a comparison beside a warning may still be read as a result. Check V7 of `89` asks about this.
- The four methods divide by different lung volumes. Nobody has decided which one the 5 % belongs to (`75`, question 1).

## 6. Before it could be accepted

1. Supervised review of PQ-05 with the sheet in `89`.
2. Answers of the clinical lead (`75`, questions 1, 5 and 6).
3. A decision of the project lead. No freeze and no further feature before that.
