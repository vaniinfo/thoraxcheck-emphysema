# 85. Third checkpoint 2026-12-26: hand-off Q01–Q06

*For the independent reviewer. It answers the hand-off on branch `research-validation-handoff`, commit `a662c75`. It can be read without access to the local files. **Work has stopped for review.***

> **Correction of 2026-12-26 (R03, D50).** Withdrawn: the row in §7 about bits above Bits Stored, and decision 6 in §8. The decoder is correct (`86`). The current checkpoint is `87`.

## 1. Summary

- **In 18 of the 21 refused scans, the values above 4095 HU lie away from the lung mask.** Where they come from cannot be confirmed in any scan.
- **All 21 scans stay refused.** The limit of 4095 HU is unchanged. A more detailed check exists as a design with synthetic tests only.
- **That check can never accept a scan.** A synthetic scan with a dark streak in the lung gave the same result as one without.
- **The wording of the last round was too strong in several places** and is corrected (§4). No number changed.
- **Meeting sheet and faculty proposal are drafts.** Nothing was sent. No human review has taken place.

## 2. Tasks

| Task | State | Document |
|---|---|---|
| Q01 High-HU design and synthetic tests | done; **design only, not in force** | `81` |
| Q02 Audit of the 21 refused scans | done; 21 audited, 0 skipped, 0 readmitted | `82` |
| Q03 Meeting material | draft; **meeting not held** | `83`, with `74` and `75` |
| Q04 Faculty proposal and access | draft, not sent | `84` |
| Q05 Corrections | done | §4 |
| Q06 Records | this document | – |

The project lead confirmed the publication of the Q02 totals before the audit (D48).

## 3. Observed results

**Q02, 21 development scans** (coarse, unreviewed lung masks)

| | Scans |
|---|---:|
| High values inside the lung mask | 2 |
| Outside, within 5 mm | 1 |
| Only farther away | 18 |
| In one main cluster / up to 10 clusters / more | 4 / 8 / 9 |
| Encoding fully confirmed / partly known / unknown | 0 / 21 / 0 |
| Siemens, with recorded intercept −8192 | 14 |
| Philips, with recorded intercept −1024 and no recorded unit | 7 |
| Very low values already replaced at conversion | 12, all Siemens |
| Result of the proposed check: refused / indeterminate / eligible for human review | 0 / 21 / 0 |

Median size: 685 voxels, 0.65 mL, 0.001 % of the scan volume.

**Q01, synthetic:** 46 tests passed. A documented high value outside the lung left 300 (below −950) and 400 (at or below) of 8,000 voxels unchanged, LAA-950 exactly 5 %. With an added streak: 28.625 %, same check result.

## 4. Corrected wording (Q05)

| Topic | Earlier | Now |
|---|---|---|
| Kernel (`77`) | exclusion "does not reduce the effect of the kernel" | it **did not reduce the measured gap in the 45 patients studied**. Exploratory, reused pairs; 15 of 60 lost, 14 of them Siemens; 8 pairs differ in the kernel alone |
| Main number | +0.29 "to a gap of about 8" | median of the contrast **within patients**: +0.29 points (0.21 to 0.42), 42 of 45 larger. Median gaps 7.97 (A) and 8.28 (C) are separate |
| Cause | "comes from the image intensities, not from the masks" | in 8 pairs the effect persisted with the same masks: **consistent with** an intensity contribution, not proof |
| Images | 96 of 96 reproduced | 96 single images; the complete pairs use 90 |
| Scans near 5 % (`76`) | existing scans "are not enough" | the scans **measured so far** do not fill the groups. 66 suitable patients were not measured; 21 refusals may bias the shares |
| Number to screen | "about 1,300 patients" | arithmetic from one patient, not a forecast; measured patients, so about 1,700 attempts at the refusal rate seen. No estimate for groups without a patient |
| Phantom (`78`) | loader "not the likely cause" | accuracy not established; cause unknown |
| Viewer v1.17 (`73`) | – | candidate; criterion applied to no present scan |

Claims C38, C39, C43 and C44 are amended; C47 and C48 are new.

## 5. Conclusions that the results support

1. The present limit often reacts to something outside the measured lung.
2. Position alone does not make a scan suitable.
3. The saved files cannot settle where the values come from. The original DICOM headers are needed.

## 6. Possible explanations, not tested

- The 14 Siemens scans may use the vendor's extended HU scale. Their recorded intercept fits it, but Bits Stored and sign are not recorded.
- Metal, contrast or a scaling fault may cause single high values. We did not try to tell them apart.

## 7. Limits, faults and deviations

| Item | Effect |
|---|---|
| Masks are coarse and unreviewed | "outside" may be wrong where a mask leaves out dense lung |
| Conversion replaced values at or below −2000 HU | real low values beside metal cannot be told from padding |
| Existing DICOM conversion drops bits above Bits Stored without a message (found in Q01) | documented and tested; not changed, because the code is in use. No case is known |
| One synthetic test first had a wrong expected value (30 instead of 28.625 %) | corrected before the design was committed; the check itself was not changed |
| The maker of each scan was cross-tabulated with position and replaced values after the run | not in the frozen plan; descriptive only |
| Some public pages could not be opened again | marked in `84` §2 |

No other deviation from the frozen plan.

## 8. Decisions requested

| # | Decision | Recommendation |
|---|---|---|
| 1 | Who reviews PQ-05 with the clinician, and when (`74`, `83`)? | **first priority** |
| 2 | May the seven questions go to the clinical lead (`75`)? | yes; question 6 before any comparison |
| 3 | Who is the faculty sponsor (`84`)? | needed before any application |
| 4 | Very high HU: keep refusing? | yes, until original DICOM headers are available |
| 5 | May a qualified person look at the 21 scans locally? | yes, after PQ-05 |
| 6 | Should a new loader version report bits above Bits Stored? | yes, as a small separate task |
| 7 | Amendment to protocol `69` (`76` §5) | stays proposed |
| 8 | Send the RSNA inquiry, and by whom (`84` §3)? | after the sponsor is found |

**Human review:** PQ-05 not done; anatomical QA 0 of 38; usability 0 of 31; no physician has read the viewer texts.

## 9. Files, commits and checks

| Commit | Content |
|---|---|
| `021e14a` | designs, audit program and synthetic tests, before the audit |
| the commit that contains this file | results, drafts, corrections, records |

**New files:** `configs/high_hu_qc_design_v1.json`, `configs/high_hu_audit_v1.json`, `scripts/high_hu_audit.py`, `src/lung_ct/prospective/__init__.py`, `src/lung_ct/prospective/high_hu_qc.py`, `tests/test_high_hu_design.py`, `docs/parenchyma/81` to `85`.

**Changed files:** `STATUS.md`, `HANDOFF.md`, `NEXT_STEPS.md`, `DECISIONS.md`, `RESEARCH_TOPICS.md`, `scripts/INDEX.md`, `docs/parenchyma/00_README.md`, `73`, `74`, `76`–`80`, and the claim registry (`docs/manuscript_emphysema/04_…`, two files).

**Checks:** 681 tests passed, including isolation. Freeze record of v1.15: 22 of 22. Pages of PQ-05 in v1.15 and v1.17 rebuild byte for byte, so the 851 browser checks of the last round still apply; they were not repeated. Engines 1.0.0, 1.1.0 and 1.2.0, the HU limit, all viewers and closed protocols are unchanged. The privacy audit has 0 errors.

**Not done:** no new segmentation, model run, training, download, registration or contact; no use of Cohorts A, B, C, the reserves or institutional data; no LAA-950 for the refused scans.
