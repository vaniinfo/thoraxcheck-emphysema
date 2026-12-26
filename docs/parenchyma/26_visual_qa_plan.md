# 26. Local visual QA: Level 1 and Level 2 (prepared, not performed)

*2026-12-25, Phase 3 section 5. **No visual review has taken place.** No person has inspected these pages yet. The AI assistant has not viewed any CT image or screenshot, because viewing would send CT images to an external model service. Everything below is preparation.*

## 1. Pages and register (local only; never sent)

| Item | Path |
|---|---|
| QC pages, v1.12, 33 scans (native images by default, overlays on) | `<archive>\runs\PV4_parenchyma_viewer_v112_20261225_141211\qc\PQ-xx_qc.html` |
| Register (the existing Phase 2 register, extended in place) | `<archive>\runs\PQ2_parenchyma_existing_masks_20261225_074000\qa\visual_qa_register.csv` |
| Exact copy before the Phase 3 change | `...\qa\visual_qa_register_before_phase3.csv` |
| Selection record (rules, chosen scans, the facts used) | `...\qa\visual_qa_plan_phase3.json` |
| Frozen plan | `configs/parenchyma_visual_qa_v1.json` |
| Script (never fills review fields; refuses to run if any row is no longer PENDING) | `scripts/parenchyma_visual_qa_plan.py` |

The register keeps all Phase 2 columns and values. New columns: `qa_level`, `level2_reasons`, `qc_page_v112`, and five Level 1 items. All rows are `PENDING - not inspected`. The 5 addendum scans (`25`) were added as rows on 2026-12-25 (38 rows in total). Their QC pages: `<archive>\runs\PV6_addendum_qc_pages_v112_20261225_145452\PQ-xx_qc.html`.

## 2. Level 1: every scan (about 2 minutes each)

All 33 measured scans plus any addendum scans. Answer yes / no / unsure:

| Item | Question |
|---|---|
| L1_coverage | Both lungs fully on the images from apex to base? |
| L1_orientation | Orientation letters agree with the anatomy (heart and aortic arch on the patient's left, liver on the right)? |
| L1_alignment | Masks lie on the CT anatomy (no shift, flip or wrong scan)? |
| L1_leakage | No gross leak of lung, vessel or airway masks outside their structure? |
| L1_missing | No major structure missing (a whole lobe, the central vessel tree, the central airways)? |

## 3. Level 2: predefined subset of 8 scans (about 10 minutes each)

The rule was frozen in `configs/parenchyma_visual_qa_v1.json` before the selection was computed. It was written with the Phase 2 aggregate results known. It selects scans for human review, not for measurement.

| Scan | Selected by (rule; priority order) |
|---|---|
| PQ-71 | R1 lobar crossing (the only scan with a lobe on different sides of 15 % between methods); also R3 largest head-foot spacing |
| PQ-21 | R2 highest whole-lung LAA-950 (method B); also R5 highest share of vessel-mask voxels below −950 HU (possible over-segmentation) |
| PQ-88 | R2 median-rank LAA-950 |
| PQ-04 | R2 lowest LAA-950 (several scans tie at the lowest value; lowest code wins) |
| PQ-05 | R3 soft-kernel scan with the highest LAA-950 |
| PQ-41 | R4 highest artery + vein share of the lung |
| PQ-47 | R4 lowest artery + vein share of the lung |
| PQ-73 | R6 highest dense residual (method C parenchyma above −500 HU; possible under-segmentation, or dense lung) |

Coverage of the brief's criteria: LAA levels (high, median, low); reconstruction (sharp and soft kernels; the 3 mm scan); vessel fraction (high and low); possible over- and under-segmentation; the PQ-71 lobar crossing. Eight scans: the minimum of the 8–10 target was met without filling.

**Overlays to check in Level 2**, per scan, with method C and then D selected: airway lumen, airway wall, pulmonary arteries, pulmonary veins, combined exclusion ("Not measured by this method"), remaining parenchyma ("Measured parenchyma"). Items: the nine Phase 2 checklist items (`12` §3). For PQ-71, look specifically at the right middle lobe edges and fissures (`21` §3).

## 4. How to record

1. Open the page in Chrome or Edge on the study workstation. Do not send, upload or paste any image.
2. Fill the row: Level 1 items for every scan; the nine Level 2 items too for the 8 scans; the overall outcome (acceptable / minor issues / major issues / cannot assess); initials; date; status `DONE`.
3. Do not mark a row done without looking at the images. Do not change measurements because of a QA finding. Report it, and the lead decides.

## 5. Status

| | Status |
|---|---|
| Pages built (v1.12, 33 QC) | done; lossless round trip and numbers equal to the PQ2 run on every page (automated) |
| Register extended; Level 2 selected | done (automated) |
| Level 1 review, 38 scans (33 + 5 addendum) | **pending: human** |
| Level 2 review, 8 scans + 4 addendum scans | **pending: human** |
| Addendum scans | 5 rows added; Level 1 for all 5, Level 2 for 4 (PQ-46, PQ-61, PQ-94: metal within 50 mm of the lung; PQ-75: laterality confirmation). **Pending: human** |
