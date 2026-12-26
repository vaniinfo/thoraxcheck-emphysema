# Parenchyma workstream: feasibility results (PQ1, 4 scans)

Status: 2026-12-24. **This is an exploratory technical feasibility comparison, not clinical validation.** Run: `runs/PQ1_parenchyma_feasibility_20261224_231704`; config `configs/parenchyma_feasibility_v1.json`; aggregates from `scripts/parenchyma_summarise.py` (`<run>/aggregate/`).

This document gives **aggregates over the 4 scans** (median, with the range in brackets). Per-scan whole-lung and lobar tables, by research code, are in `<run>/laa950_comparison.csv` and `<run>/results_long.csv`. They are not reproduced in the repository or in shareable packages, because sharing permission for patient-level derived values has not been established.

## 1. Selection outcome (frozen rule)

| Step | Count |
|---|---|
| EM3 pool rows | 483 |
| measured with full-mode masks and lumen exclusion | 129 |
| QC ok, HU valid, laterality verified, full coverage, all lobes | 128 |
| removed as protected (Cohort C, A, B, reserve, reader-seen, pilot, demo) | 98 |
| missing saved masks | 0 |
| **eligible** | **30 scans / 30 patients** |
| eligible by stratum: low (< 5 %) / intermediate (5–15 %) / high (≥ 15 %) | **27 / 3 / 0** |
| **selected** | **4**: 2 low (1 soft, 1 sharp kernel), 2 intermediate (both sharp) |
| replaced after the reliability check | 0 |
| failed during measurement | 0 |

**Only 4 of a possible 6 scans were selected, and none in the high stratum,** because no eligible scan in the frozen frame had a saved frozen-method LAA-950 of 15 % or more. The rule was not widened after seeing this.

The frame was small because the EM3 pool marks 52 calib400 scans as fast-mode. Those scans have since received full-mode `lung_vessels` masks (2026-12-21), but the pool's measurements predate them. Extending the frame needs a new, pre-specified rule, which is decision Q-D1 in `08_open_questions.md`.

Acquisition of the 4 scans: 3 sharp-kernel at 1.5 mm z spacing (2 Philips, 1 PNMS), 1 soft-kernel at 1.0 mm (Siemens). In-plane pixels 0.29–0.74 mm.

## 2. Integrity checks (all passed)

| Check | Result |
|---|---|
| Method B equals the frozen `densitometry.measure()` (mask, voxels, volumes, mean, median, Perc15, all LAA thresholds; every region) | 4/4 identical |
| Measured + removed voxels = segmented voxels, per region and per method | 4/4 |
| Removed-voxel attribution adds up exactly | 4/4 |
| Lobe values add up to the whole lung (voxels and voxels below −950) | 4/4 |
| CT file equals the one the masks were made from (sha256) | 4/4 |

## 3. Whole-lung results by method (median, range over 4 scans)

| Method | Measured volume (mL) | Removed (% of segmented lung) | LAA-950 (%) | Perc15 (HU) |
|---|---|---|---|---|
| A whole lung | 4,668 (3,972–7,389) | 0 | 6.84 (2.34–12.67) | −930.0 (−941 to −894) |
| B frozen (erosion + dilated lumen) | 4,411 (3,801–7,025) | 5.07 (4.30–5.84): erosion 4.12, airway 0.70 | 6.87 (2.40–12.84) | −930.5 (−942 to −895) |
| C minus airways and vessels | 4,325 (3,734–6,855) | 6.98 (6.00–7.86): airway 1.50, vessel 5.47, mediastinal 0 | 7.12 (2.45–13.16) | −931.5 (−943 to −896) |
| D = B minus airways and vessels | 4,116 (3,589–6,565) | 11.49 (9.66–11.84): erosion 4.12, airway 1.49, vessel 5.33 | 7.25 (2.54–13.39) | −932.5 (−944 to −897) |

## 4. Change in whole-lung LAA-950 (percentage points; relative % in brackets)

| Comparison | Median | Range | Relative, median (range) |
|---|---|---|---|
| B − A (frozen vs whole lung) | +0.10 | −0.08 to +0.17 | +1.3 % (−2.9 to +2.6) |
| **C − A** (vessels and airways removed, no erosion) | **+0.30** | +0.07 to +0.50 | +4.1 % (+2.7 to +5.0) |
| **D − B** (vessels and airway wall added to the frozen method) | **+0.36** | +0.14 to +0.58 | +5.5 % (+4.3 to +6.6) |
| D − A | +0.46 | +0.10 to +0.72 | +6.1 % (+3.6 to +8.6) |
| C − B | +0.24 | +0.06 to +0.34 | +2.8 % (+2.3 to +5.7) |

**Observed.** In all 4 scans, removing segmented vessels and airways **raised** whole-lung LAA-950 (C vs A, D vs B).
- By lobe, D vs B rose in **20 of 20** lobes (+3.7 % to +7.0 % relative).
- C vs A rose in **19 of 20** lobes. In one lobe of a low-LAA scan it fell by 0.03 points.

Source: `<run>/laa950_comparison.csv`.

**Explanation (arithmetic, not a finding about disease).** The removed voxels are mostly denser than −950 HU, so the denominator shrinks more than the count of voxels below −950. LAV-950 (mL) went **down** slightly, because the airway lumen contains low-attenuation voxels. Mean lung HU fell by 30–38 HU (A→D). Perc15 moved by −2 to −3 HU (A→D).

## 5. Lobar results (LAA-950 %, median and range over 4 scans)

| Lobe | A | B | C | D |
|---|---|---|---|---|
| RUL | 7.33 (2.16–13.53) | 7.44 (2.10–13.67) | 7.60 (2.21–14.06) | 7.74 (2.23–14.30) |
| RML | 9.81 (3.95–15.82) | 9.95 (4.06–16.02) | 10.20 (4.14–16.48) | 10.44 (4.26–16.69) |
| RLL | 5.14 (1.01–13.14) | 5.09 (1.00–13.27) | 5.31 (1.04–13.68) | 5.39 (1.07–13.89) |
| LUL | 8.84 (3.54–13.88) | 8.99 (3.65–14.12) | 9.24 (3.71–14.35) | 9.46 (3.84–14.65) |
| LLL | 4.60 (1.23–10.65) | 4.60 (1.14–10.80) | 4.77 (1.25–11.10) | 4.88 (1.22–11.32) |

The relative effect of vessel exclusion was larger in the lower lobes, matching their larger vessel share (`05` §1).

## 6. Research criterion LAA-950 > 15 % (research classification, not diagnosis)

| | A | B | C | D |
|---|---|---|---|---|
| Whole lung above 15 % | 0/4 | 0/4 | 0/4 | 0/4 |
| Lobes above 15 % (of 20) | 1 | 1 | 1 | 1 (the same lobe in every method) |
| Scans or lobes changing class between methods | **0 / 0** | | | |

**No case crossed the 15 % criterion when the mask changed.** This is mainly because **no eligible scan near or above 15 % was available**: the highest whole-lung value was 13.4 % (method D). The closest lobe was 14.95 % (D). **The sample cannot show whether reclassification happens.**

*Hypothesis, not tested:* with the observed relative increase of +4.3 % to +6.6 % (D vs B), a scan with a frozen-method value of about 14.1–14.4 % or more would exceed 15 % under method D. Testing this needs scans in that range (decision Q-D1).

## 7. Interpretation (kept apart)

| Category | Statement |
|---|---|
| Observed | Vessel and airway exclusion raised whole-lung LAA-950 by 0.07–0.58 points (2.7–6.6 % relative; C vs A and D vs B). Vessels were about 5 % of lung volume and airways (lumen + wall) about 1.5 %. |
| Supported | The direction of change is expected arithmetically. It was consistent in 4/4 scans, in 20/20 lobes for D vs B, and in 19/20 lobes for C vs A. |
| Not shown | Any effect on classification at 15 %; any kernel effect (confounded); any clinical meaning; whether vessel exclusion makes LAA-950 more accurate (there is no reference). |
| Limitations | 4 scans, 1 centre; no high stratum; automated mask QC only (visual review pending); vessel masks are not tight (`05`); HU floor clipping in 3 scans (`01` L7; LAA unaffected). |
