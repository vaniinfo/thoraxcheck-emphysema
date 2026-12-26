# 39 — D2: coverage audit of the 298 previously unknown scans (EM21)

Phase 5 brief §5. Status: **complete**. Observed results only; interpretation is in §5.

## 1. What was done

| Step | Run | Result |
|---|---|---|
| Manifest before segmentation (rules R1–R5, frozen) | runs/EM21_coverage_unknown_manifest_20261222_000405 | 298 scans: development 194, Cohort A 52, EM3 reserve 51, other 1. Cohort C overlap 0. All CT hashes matched. |
| Eligibility | same | 247 eligible; 51 excluded (EM3 reserve: "excluded unless approved") |
| Segmentation (TotalSegmentator lobes; lung_vessels skipped) | runs/P2_seg_247cases_20261222_000535 | 247 ok, 0 failed |
| Model input windows (the models' own preprocessing, original = strategy A) | win_colipri / win_ctclip / win_nvreason.json in the manifest run | 247 × 3, 0 errors |
| Coverage audit | runs/EM21_coverage_audit_20261222_021611 | 247 audited, 247 with masks, 0 unreliable masks |

No labels or model scores were read in any of these steps.

## 2. Coverage of the 247 audited scans

"Fully covered" means whole lung and every lobe ≥ 99.9 % (protocol definition). Bands use the lowest of whole lung and the five lobes.

*Clarification (2026-12-22, Phase 6 review):* coverage is measured against the TotalSegmentator lung **within the acquired CT volume**. "Fully covered" does not mean the patient's complete anatomical lung was scanned; acquisition truncation is flagged separately. The 99.9 % / 99.0 % bands are operational engineering QA definitions, kept unchanged, and are not clinically validated thresholds.

| Model | Fully covered (≥ 99.9 %) | Near complete (99.0–99.9 %) | Partially covered (< 99.0 %) | Whole-lung coverage, minimum |
|---|---|---|---|---|
| COLIPRI | 247 | 0 | 0 | 100.0 % |
| CT-CLIP | 244 | 3 | 0 | 99.91 % |
| NV-Reason-CT | 247 | 0 | 0 | 100.0 % |

The 3 CT-CLIP near-complete scans are all development scans. Their lowest lobe coverage is 99.70–99.89 % (left upper lobe), and the lung left outside the input is 2.1–6.0 mL.

## 3. Mask reliability and acquisition truncation

| Check | Count | Scans (role) |
|---|---|---|
| Unreliable mask (screen: two lung sets > 50 mm apart, extent > 400 mm, volume outside 1–10 L, missing lobe) | 0 | — |
| Lung touches the head–foot edge of the original scan | 1 | Cohort A scan (lung extent 284 mm in a 314 mm scan) |
| Lung touches an in-plane edge of the original scan | 1 | development scan (lung extent 258 mm in a 301.5 mm scan) |

Both are acquisition limits (the lung reaches the edge of what was scanned), not preprocessing loss. Their status is "incomplete_acquisition". Coverage for these scans refers only to the lung that was imaged.

## 4. By cohort role (strategy A, original preprocessing)

| Role | Audited | COLIPRI adequate / incomplete acq. | CT-CLIP adequate (complete + near) / incomplete acq. | NV-Reason-CT adequate / incomplete acq. |
|---|---|---|---|---|
| EM6 development | 194 | 193 / 1 | 193 (190 + 3) / 1 | 193 / 1 |
| Cohort A | 52 | 51 / 1 | 51 / 1 | 51 / 1 |
| Other (the minimal case of doc 15) | 1 | 1 / 0 | 1 / 0 | 1 / 0 |
| EM3 reserve | 51 | not audited (excluded) | — | — |

## 5. Combined picture with the historical EM16 audit (kept as is)

The EM16 audit (runs/EM16_coverage_audit_20261221_220452) covered 527 scored scans. 229 of them had masks and 298 were "unknown". It is not changed by this run.

| | Scans |
|---|---|
| Scored scans in EM16 | 527 |
| With masks in EM16 | 229 |
| Added by EM21 | 247 |
| With masks now | 476 |
| Still unknown | 51 (the EM3 reserve, pending the lead's decision) |
| EM6 development scans with masks | 278 of 278 (84 from EM16 + 194 from EM21) |

All partially covered inputs come from EM16: 3 scans for COLIPRI and CT-CLIP, and 1 for NV-Reason-CT. One of these is a development scan; the other two were excluded from the development set earlier. Its whole-lung coverage is 22.8 % for COLIPRI, 14.1 % for CT-CLIP and 94.7 % for NV-Reason-CT. The 2 EM16 invalid masks are the two scans with geometry defects excluded in D4 (doc 34).

## 6. Interpretation (conclusion, not a new result)

- Under the original preprocessing, none of the 247 newly audited scans lost more than 1 % of any lobe to preprocessing. Partial input coverage therefore stays rare in this dataset. In the development set, 1 of 278 scans misses most of the lung (COLIPRI and CT-CLIP). Under the stricter D3 definition (every lobe ≥ 99.9 %), CT-CLIP has 3 more partially covered scans (lowest lobe 99.70–99.89 %); see doc 40.
- This does **not** show that partial input is harmless. It only shows that partial input is uncommon here. D1 still applies: never present partial input as whole-lung.
- Coverage is measured against TotalSegmentator lung masks, which are predictions and not reference masks. The reliability screen is a heuristic.

## 7. Limitations

- The 51 EM3 reserve scans remain unaudited until the lead decides.
- Cohort A was audited because its scans were already in the frozen manifest and are needed for page-level coverage flags. This inclusion is listed as a decision for the lead.
- The audit uses strategy A (original preprocessing) only; strategy B is in D3 (doc 40).
