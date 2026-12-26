# 65. Viewer v1.16 with engine 1.1.0: build and test record

**Added on 2026-12-26: a review found gaps in the acquisition check of v1.16. The candidate is now v1.17 (`73`). This record is kept.**

*2026-12-26. Approved by the project lead (D31). Built to the specification in `62`. **Status: candidate.** Not frozen, not sent to anyone. Human QA and a physician's reading of the new texts are pending. Viewer v1.15 and engine 1.0.0 are unchanged.*

## 1. What a reader sees differently

| Topic | v1.15 | v1.16 |
|---|---|---|
| Proposed research criterion | "> 15 %" | **at or above 5 %** of the whole lung |
| Counting rule | below −950 HU, not stated beside the result | **selector**: "at or below −950 HU" (default) or "below −950 HU"; always written beside the value |
| What the rule changes | – | headline, low-density volume, region table, histogram share, overlay, ROI, criterion and CSV, all together |
| Comparison with the criterion | rounded percentage | **whole voxel counts**; the counts are shown |
| Methods | one list | "Whole-lung measurement" (A) and "Refined measurement" (B, C, D) |
| Methods B, C, D | – | note: the 5 % value comes from studies that measured the lung differently and is not validated for this region |
| Sharp or unknown kernel | value and criterion shown | **criterion hidden, with the reason**; all continuous values stay |

The criterion cannot be edited on the page. There is no criterion for lobes, combined regions or the ROI, and no diagnostic word. "15 %" appears once, as history, in the information panel.

## 2. When the criterion is hidden

Set in `configs/research_criterion_v1.json`; its identifier and hash are on the page and in the CSV.

| Condition | Result |
|---|---|
| kernel sharp, unknown or not recorded | hidden |
| slice spacing above 3.0 mm | hidden. **Engineering limit, not validated** |
| contrast recorded as given | hidden |
| contrast, slice thickness or inspiration not recorded | shown, with the missing items named |

## 3. How it is built

- `scripts/parenchyma_viewer_assets_v1_16.py` imports the frozen v1.15 page code and applies a list of replacements. Each must match exactly once, so the file is the complete difference.
- `scripts/build_parenchyma_viewer_v1_16.py` calls the frozen builder unchanged and adds the second counting rule, the criterion and the acquisition check.
- `src/lung_ct/qct/engine_v1_1.py` wraps engine 1.0.0. Methods A–D and all existing values are the same.
- Built from existing local scans and masks only: three pages, one soft kernel (PQ-05) and two sharp (PQ-21, PQ-71). They are in a local run folder and never enter Git.

## 4. Tests

| Test | Result |
|---|---|
| New browser test (`scripts/test_parenchyma_v116.py`), three pages | **183 of 183** (61 each) |
| – including: continuous values, histograms, voxels and lobe labels equal v1.15 | equal |
| – including: 5 % exactly is "at or above"; one voxel fewer and 4.9996 % are "below" | correct |
| New unit tests (`tests/test_criterion_v1_1.py`) | 17 passed |
| Full test suite with isolation tests | 538 passed |
| v1.15 rebuilt (PQ-71) | byte-identical |

**The older v1.15 browser tests were also run on v1.16 (PQ-05):**

| Older suite | On v1.16 | Reason for each failure |
|---|---|---|
| Controls | 110 of 114 | version label (2), default counting rule, CSV field names |
| Main viewer | 36 passed, 2 failed | default counting rule |
| ROI; regions; display | 23 of 23; 1 of 1; 26 of 26 | – |
| Projections | **stopped after 12 passed checks** | the test only knows the version name "v1.15" |

The failures are the intended changes. To confirm this, a test copy with the v1.15 label and the v1.15 default rule was run: projections 15 of 15, main viewer 38 of 38, controls 47 of 48. The one failure is the CSV field names. The older tests were not edited.

## 5. Not done

1. Human visual check of the three pages.
2. A physician reads the new texts (`62` §5, test 8).
3. The freeze record. It follows 1 and 2.
4. Pages for the other scans. PQ-05 for the demonstration stays v1.15 until the lead decides.
