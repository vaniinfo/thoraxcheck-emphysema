# 73. Viewer v1.17 with engine 1.2.0: stricter acquisition check

*2026-12-26. Approved as P01 (D42). **Status: candidate.** Not frozen, not sent. No person has looked at the pages. Viewers v1.15 and v1.16 and engines 1.0.0 and 1.1.0 are unchanged.*

> **Clarification of 2026-12-26 (Q05, D49).** v1.17 is a candidate. Its 5 % criterion has not been applied to any present scan. It is a proposed research value, not a validated diagnostic cut-off. It is never used with incomplete scan information, for single lobes or for an ROI. Both counting rules and the exact voxel counts stay visible. The 15 % of v1.15 is history. No further features and no freeze are planned.

> **Note of 2026-12-27 (D52).** The proposed successor v1.18 (`88`) shows the 5 % comparison also with incomplete or unsuitable scan information, marked "for comparison only". v1.17 itself and its acquisition check are unchanged.

## 1. Why a new version

v1.16 could show the 5 % criterion although important facts about the scan were unknown. Found in review:

| Gap in v1.16 | Now |
|---|---|
| Criterion shown when contrast, slice thickness or inspiration was not recorded | **not applied until all are recorded** |
| Recorded contrast was never passed on by the page builder | passed on, with its source |
| Inspiration never checked | required |
| Spacing was rounded: 3.0004 mm passed a 3 mm limit | compared without rounding |
| Zero, negative or "not a number" spacing passed | blocks the criterion |
| A method without any measured voxel was called "at or above" | "not measurable" |

## 2. The rule

The criterion is applied only when **every** item is recorded and suitable: kernel, slice spacing, slice thickness, contrast, inspiration, geometry.

| State | When | What the page says |
|---|---|---|
| **Confirmed** | all items recorded and suitable | result, counts and rule. Also: this does not show clinical suitability |
| **Incomplete** | no known problem, but something is missing, unclear or contradictory | not applied; the missing items are named; "missing information is not a finding" |
| **Unsuitable** | a known problem: sharp kernel, above 3 mm, contrast, poor inspiration, invalid number, failed check | not applied; the reasons are named |

- All continuous values stay visible in every state.
- **An automatic check of the image can block, but never confirm.** Example: a dark aorta does not prove that no contrast was given.
- Every value carries its source, in the scan information and in the CSV.
- The human review of the masks is shown separately: "not reviewed by a person".
- 3 mm stays a provisional engineering limit.

**Consequence: the criterion is not applied to any of our present scans.** CT-RATE does not record slice thickness or contrast.

## 3. How it is built

`configs/research_criterion_v2.json` (rule), `src/lung_ct/qct/criterion_v2.py` and `engine_v1_2.py` (engine 1.0.0 called unchanged), `scripts/parenchyma_viewer_assets_v1_17.py` (the complete list of text replacements over v1.16), `scripts/build_parenchyma_viewer_v1_17.py`.

Rebuilt from existing data: PQ-05 (state: incomplete), PQ-21 and PQ-71 (unsuitable, sharp kernel). They stay local.

## 4. Tests

| Test | Result |
|---|---|
| Unit tests `tests/test_criterion_v1_2.py`: every item, invalid numbers, limits, sources, exact 5 %, rounding, empty counts | 64 passed |
| Browser, nine synthetic pages with known answers, Methods A–D, both counting rules | 635 of 635 |
| Browser, three real pages | 216 of 216 |
| – measurements, histograms, CT and mask voxels equal v1.16 | equal, 3 pages |
| v1.15 rebuilt (PQ-05) | byte-identical |
| v1.15 freeze record | 22 of 22 |

**Earlier browser suites on v1.17 (PQ-05). The older tests were not edited; the failures are real failures of those tests:**

| Suite | On v1.17 | On a test copy* | Reason for the failures |
|---|---|---|---|
| Controls | 110 of 114 | 113 of 114 | version label (2), default counting rule (1), CSV field names (1; also on the copy) |
| Main viewer | 36 of 38 | 38 of 38 | default counting rule (2) |
| Projections | 12 passed, 1 failed, then stopped | 15 of 15 | knows only the labels v1.14 and v1.15 |
| Display, ROI, regions | 26 of 26, 23 of 23, 1 of 1 | the same | – |

*\*A local copy of the page with the label "v1.15" and the old default rule.* The accepted failures are listed one by one in `configs/viewer_v1_17_expected_differences.json`. `scripts/run_parenchyma_v117_suites.py` fails if any other check fails, or if a listed failure disappears. They are the same failures as for v1.16 (`65`).

**Fault in our new test:** its first version expected no word "criterion" in the ROI box. The box correctly says that the criterion does not apply to an ROI. The test was corrected, not the page.

## 5. Open

1. Human check of the pages: `74` for PQ-05 first.
2. A physician reads the new texts.
3. The clinical lead confirms the required items (`75`, question 5).
4. Freeze only after 1–3.
