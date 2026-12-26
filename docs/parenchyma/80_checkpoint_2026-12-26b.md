# 80. Second checkpoint 2026-12-26: hand-off P01–P08

*For the independent reviewer. It answers the hand-off on branch `research-validation-handoff`, commit `1173c90`. It can be read without access to the local files. **Work has stopped for review.***

> **Amendment of 2026-12-26 (Q05, D49).** The corrected wording is in `85` §4. It replaces the statements here in §1 (kernel effect, existing scans), §4 numbers 1 to 3 and §6 ("existing scans insufficient"). No number changed.

## 1. Summary

- **Leaving out vessels and airways does not reduce the effect of the kernel.** It adds a median of 0.29 points to a gap of about 8 points (45 patient pairs).
- **Our existing scans cannot answer the question about 5 %.** Of 79 newly measured patients, one lies between 3 and 8 %; 34 are needed.
- **The phantom check was only partly passed:** 3 of 5 limits. The cause of the two failures is not known.
- **Viewer v1.17 is stricter.** It applies the 5 % criterion only when all scan information is recorded. For our present scans that is never the case.
- **No human review has taken place.** The material for one supervised case is ready.

LAA-950 is the share of lung voxels at or below −950 HU. Method A measures the whole lung lobes; B also leaves out the outermost voxel layer and the airway lumen; C leaves out segmented airways and vessels; D does all of this.

## 2. Tasks

| Task | State | Document |
|---|---|---|
| P01 Viewer and engine | built and tested; **candidate, human check pending** | `73` |
| P02 One-case review | material ready; **review not done** | `74` |
| P03 Clinical questions | draft, not sent | `75` |
| P04 Existing scans near 5 % | done; **not enough scans**; amendment proposed | `76` |
| P05 Paired reconstructions | done with 45 of 60 pairs | `77` |
| P06 Phantom | done; **2 of 5 limits failed** | `78` |
| P07 Inquiry and COPDGene drafts | drafts, not sent | `79` |
| P08 Records | this document | – |

The project lead confirmed the Cohort B exception, the download, the new viewer version and the publication of totals before work on them began (D42–D45).

## 3. Observed results

**P05, main question:** (C sharp − C soft) − (A sharp − A soft), percentage points

| | Pairs | Median (95 % interval) | Larger / smaller |
|---|---:|---|---|
| **All complete pairs** | **45** | **+0.29 (0.21 to 0.42)** | **42 / 3** |
| Only the kernel differs | 8 | +0.31 (0.07 to 0.43) | 8 / 0 |
| Kernel and geometry differ | 37 | +0.29 (0.17 to 0.44) | 34 / 3 |
| Counted below −950 HU | 45 | +0.28 (0.20 to 0.41) | 42 / 3 |

Gap between sharp and soft with Method A: median 7.97 points (5.86 to 12.45). The mean of the main result is +0.33 (0.25 to 0.40). Positive means a larger gap, not a better or worse method.

**P04:** Method A in 79 patients: 75 below 1 %; 3 from 1 to below 3 %; 1 from 3 to below 5 %; none at 5 % or above (95 % upper limit 4.6 % for each group).

**P06:** all 12 objects found; large objects: median volume error −1.5 %. Two large objects +40.3 and +51.8 %, two small −41.8 and −26.6 %. Three readers identical.

**P01:** 64 unit tests and 851 browser checks passed. Values, histograms and voxels equal v1.16.

## 4. Conclusions that the results support

1. Choosing Method C or D does not make sharp and soft images comparable.
2. In the 8 pairs with identical grids, the extra gap comes from the image intensities; using one mask set for both images changes it very little.
3. A study near 5 % needs another source of patients.
4. v1.16 could apply the criterion to scans whose suitability was unknown. v1.17 does not.

## 5. Possible explanations, not tested

- The extra gap is mostly arithmetic: without dense vessels, the same dark voxels are a larger share (+0.55), partly offset by dark voxels removed with them (−0.32). The split is exact. That dense vessels are the reason fits the design's expectation but was not tested separately.
- HU above 4095 may come from metal or from a wider scanner setting.
- The failed phantom objects may touch a neighbouring structure (large) or lose faint edges in our measuring rule (small).

## 6. Negative findings, faults and deviations

| Finding or fault | Effect |
|---|---|
| Kernel gap not reduced by exclusion | negative result |
| Existing scans insufficient | protocol `69` cannot start with them |
| Phantom limits P3 and P4 failed | not tuned, not repeated |
| **Refusal rule for HU above 4095** removed 21 of 100 scans (P04) and 15 of 60 pairs, 14 of them Siemens (P05) | the kernel-only group shrank from 22 to 8 pairs. Rule not relaxed |
| Earlier viewer tests on v1.17: 6 failures and one early stop | all intended, listed one by one (`73` §4), same as v1.16 |
| Our new browser test first had a wrong expectation (ROI text) | test corrected, page unchanged |
| Our suite runner first lacked a page list, and two tests started in the same second | rerun completely; no result affected |
| One unit test demanded an exact zero | tolerance set before the design was committed |

**No deviation from the three frozen designs.** Two protected lists are not available in this repository; how their exclusion was ensured is written in `configs/borderline_feasibility_v1.json`.

## 7. Limits

- All masks are automatic and unreviewed. P04 used coarse 3 mm masks.
- P05 uses pairs that had been studied before. It is not independent validation. The secondary comparisons are not corrected for their number.
- In 37 of the 45 pairs the slice geometry also differs.
- The phantom shows nothing about HU accuracy or lung segmentation.
- There is no reference for emphysema in any of this.

## 8. Decisions requested

| # | Decision | Recommendation |
|---|---|---|
| 1 | Who reviews PQ-05, and when (`74`) | **first priority** |
| 2 | May the seven questions go to the clinical lead (`75`)? | yes |
| 3 | Source for scans near 5 % (`76` §6) | apply for COPDGene; do not screen more CT-RATE patients |
| 4 | Accept the amendment to protocol `69` (`76` §5)? | yes, with the clinical difference still open |
| 5 | A separate, tested rule for HU above 4095? | yes, as a design first: synthetic tests, then a check that low-density counts are not affected |
| 6 | Phantom: stop, or new plan on another series? | stop for now; the DICOM reading agrees between three readers |
| 7 | Send the RSNA inquiry (`79`), and by whom? | yes, after the text is approved |
| 8 | Viewer v1.17: are the required items right? | keep until the clinical lead answers |

Earlier open decisions remain in `72` §9.

## 9. Human review status

| | State |
|---|---|
| PQ-05 side-by-side review | **not done** |
| Anatomical QA, 38 scans | **0 done** |
| Usability, 31 items | **0 tested** |
| Physician reading of the viewer texts | **not done** |

## 10. Files, commits and checks

| Commit | Content |
|---|---|
| `0aee691` | P04 and P05: designs and programs, before any result |
| `649c890` | P06: test plan, before any object was measured |
| the commit that contains this file | viewer v1.17, engine 1.2.0, results, records |

**Results (local, not in Git):** `runs/KX1_kernel_exclusion_pairs_20261226`, `runs/BF1_borderline_feasibility_20261226`, `runs/PH1_phantom_size_check_20261226`, `runs/PV17_parenchyma_viewer_v117_20261226`.

**Checks:** 635 tests passed, including the isolation tests. v1.15 rebuilds byte for byte; its freeze record is 22 of 22. Versions 1.0.0, 1.1.0, v1.15 and v1.16 are unchanged. The privacy audit has 0 errors. New data: one phantom series, 127.5 MB, CC BY 3.0 (`THIRD_PARTY.md` §7). No new segmentation, model run or training; no Cohort A, C or reserve data; nothing sent.

**Reading list**

| Order | File |
|---|---|
| 1 | this file |
| 2 | `77_kernel_exclusion_pairs.md` with `configs/kernel_exclusion_pairs_v1.json` |
| 3 | `76_borderline_feasibility.md` with `configs/borderline_feasibility_v1.json` |
| 4 | `73_viewer_v1_17_record.md` with `configs/research_criterion_v2.json` |
| 5 | `78_phantom_size_check.md` with `configs/phantom_size_check_v1.json` |
| 6 | `75_clinical_questions.md`, `74_one_case_review.md`, `79_inquiry_drafts.md` |
| 7 | `docs/manuscript_emphysema/04_claim_evidence_registry.md` (C38–C46), `DECISIONS.md` (D42–D46) |
