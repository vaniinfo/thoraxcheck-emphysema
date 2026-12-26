# Phase 2: methods A–D on every eligible scan with existing vessel and airway masks

*Run `runs/PQ2_parenchyma_existing_masks_20261225_074000` (config `configs/parenchyma_phase2_v1.json`, frozen before screening). Exploratory technical comparison of measurement masks on CT-RATE development scans: **not clinical validation; no value is a diagnosis.** Existing CT volumes and saved TotalSegmentator 2.18.0 masks only; no segmentation, no model, no Cohort C. Phase 1 run `PQ1_parenchyma_feasibility_20261224_231704` is unchanged. Per-scan values (research codes) are in the run folder and the package's `local_only/`, not in this document.*

## 1. Reconciliation: 42 patients → 30 Phase 1-eligible → 33 measured

| Step | Scans |
|---|---|
| CT-RATE scans with the full saved mask set (five lobes, airway lumen, airway wall, arteries, veins, trachea, aorta, heart) | 229 |
| Removed: protected patients (Cohort C, Cohorts A / B, reserve, reader-seen, grades, pilot, demonstration; 956 protected patients) | 187 |
| Frame: non-protected, one scan per patient | **42** (42 patients) |

Where the 42 come from, and why Phase 1 used only 30:

| Origin | Scans | Why not in the Phase 1 frame |
|---|---|---|
| EM3 pool row measured on full-mode masks (the Phase 1 frame) | 30 | — (all 30 were Phase 1-eligible) |
| EM3 pool row measured on **fast-mode** masks; full masks added on 2026-12-21 for the EM18 preprocessing study | 10 | Phase 1 filtered on the pool's segmentation mode, which was stale for these scans |
| Not in the EM3 pool (no anatomical QC record when the pool was built) | 2 | not in the frame |

Eligibility requirements E1–E9 were checked in order. The first failure is recorded.

| Requirement | Excluded | From which origin |
|---|---|---|
| E1 QC record with laterality verified | 2 | both "not in the pool": their only QC record has laterality "pending anatomical check after segmentation" |
| E2 scan quality flags (v2) | 1 | EM18 scan (a flagged scan; whole-lung geometry excluded since 2026-12-21) |
| E3 CT identity, E5 geometry, E6 masks on grid, E7 lung-mask plausibility, E9 structures present | 0 | — |
| **E4 native HU range** (min ≥ −2048, max ≤ 4095) | **5** | **4 of the 30 Phase 1-eligible scans** + 1 EM18 scan. Maxima 5,893, 11,068, 12,690, 12,946 and 32,761 HU; minima −1024 to −1999 |
| E8 coverage (lung on the first or last image) | 1 | EM18 scan |
| **Measured** | **33** | 26 of the Phase 1 30 + 7 EM18 scans |

Failed: 0. All four Phase 1 scans were re-measured: **every value is identical to PQ1** (`pq1_reproducibility.json`). Method B equals the frozen `densitometry.measure` on all 33 scans.

**Protocol finding (E4):** the predefined upper HU bound was too strict.
- Maxima of 5,900–32,800 HU are typical of metal (wires, valves, ports) or extended-range reconstructions. They say nothing about the lung HU, which the QC records mark as valid.
- The rule removed 5 of 42 scans, including 4 that Phase 1 treated as eligible. It was not applied after seeing any measurement and is not outcome-driven, but it narrows the sample.
- Decision Q-P2-1 (`17`): amend to a lower-bound-only rule and measure the 5 as an addendum.

## 2. The measured sample

| Characteristic | Counts (n = 33) |
|---|---|
| Kernel class | soft 24, sharp 9 |
| Head-foot spacing | ≤ 1.0 mm 18; > 1.0 mm 15 |
| In-plane matrix | 512² 24; 768² 6; 1024² 3 |
| Manufacturer | Philips 22, PNMS 6, Siemens 5 |
| Whole-lung LAA-950, method B | median 0.26 %, IQR 0.002–0.65 %, range 0.00–12.84 % |
| HU floor clipping at −1024 suspected | 5 scans (0.16–2.86 % of lung voxels) |

The sample has **predominantly low LAA-950 values** (LAA-950 alone does not show that a lung is normal):
- 26 of 33 scans have LAA-950 below 1 % with method A.
- Six of the 7 scans at ≥ 1 % are sharp-kernel scans. The three highest (10.9–12.7 % with A) are the three 1024² sharp-kernel scans. Sharp kernels are known to raise LAA-950 (Cohort B: +9 points), so kernel and disease are confounded here.

## 3. Whole-lung LAA-950 by method (n = 33)

| Method | Median (IQR) | Range | Measured volume, mL, median (range) | Removed, % of lung, median (range) | Mean HU, median |
|---|---|---|---|---|---|
| A lung | 0.276 (0.018–0.734) | 0.000–12.666 | 4,386 (1,461–7,389) | 0 | −777 |
| B frozen | 0.264 (0.002–0.651) | 0.000–12.836 | 4,176 (1,352–7,025) | 5.84 (4.30–7.44) | −790 |
| C vessels + airways out | 0.268 (0.002–0.672) | 0.000–13.163 | 4,070 (1,341–6,855) | 7.51 (4.32–8.85) | −803 |
| D frozen + vessels + airways out | 0.280 (0.003–0.698) | 0.000–13.390 | 3,897 (1,244–6,565) | 11.90 (9.66–14.87) | −814 |

Perc15 hardly moves: median −880 HU (A) to −882 HU (D).

## 4. Paired differences (percentage points of LAA-950; scan = unit)

95 % CI of the mean by t-distribution; median CI by percentile bootstrap (10,000 resamples, seed 20261225). The Wilcoxon p-values are descriptive only.

| Comparison | Median (IQR) | Range | Mean (95 % CI) | Up / down / same | Relative change, median (scans with reference > 0) |
|---|---|---|---|---|---|
| B − A | −0.016 (−0.034 to 0.000) | −0.691 to +0.170 | −0.025 (−0.072 to +0.023) | 8 / 23 / 2 | −11.3 % (n = 31) |
| **C − A** | −0.009 (−0.022 to +0.026) | −0.071 to +0.508 | +0.044 (−0.010 to +0.098) | 11 / 20 / 2 | −8.4 % (n = 31) |
| D − A | −0.009 (−0.022 to +0.024) | −0.188 to +0.724 | +0.052 (−0.016 to +0.120) | 11 / 19 / 3 | −4.9 % (n = 31) |
| **D − B** | +0.017 (0.000 to +0.047); median CI +0.001 to +0.027 | 0.000 to +0.584 | +0.077 (+0.021 to +0.133) | **24 / 0 / 9** | **+5.6 %** (IQR 4.3–6.7 %; n = 28) |
| C − B | +0.002 (0.000 to +0.021) | −0.022 to +1.199 | +0.069 (−0.009 to +0.146) | 19 / 2 / 12 | +2.3 % |
| D − C | +0.002 (0.000 to +0.024) | −0.696 to +0.246 | +0.008 (−0.042 to +0.058) | 20 / 4 / 9 | +2.5 % |

Relative changes at very low LAA are unstable (for example 0.002 → 0.001 = −50 %). They are reported, but should be read only for scans with LAA ≥ 1 %.

### The direction depends on the LAA level (new in Phase 2)

| Whole-lung LAA-950 with method A | Scans | C − A up / down | C − A median (range) | D − B up / same | D − B median (range) |
|---|---|---|---|---|---|
| < 0.1 % | 14 | 1 / 11 (2 same) | −0.011 (−0.035 to +0.001) | 5 / 9 | 0.000 (0.000 to +0.004) |
| 0.1 – 1 % | 12 | 3 / 9 | −0.018 (−0.071 to +0.032) | 12 / 0 | +0.022 (+0.010 to +0.057) |
| **≥ 1 %** | **7** | **7 / 0** | **+0.144 (+0.065 to +0.508)** | **7 / 0** | **+0.174 (+0.116 to +0.584)** |

Why:
- In lungs with very low LAA-950, most of the few voxels below −950 are **air inside the airway lumen**. Removing the lumen (method C; already in B) lowers LAA-950.
- In lungs with more low-attenuation parenchyma, removing dense vessel tissue shrinks the denominator, which dominates: LAA-950 rises.
- D − B never falls, because B already removes the lumen; D additionally removes wall and vessels, which are mostly dense.

The four Phase 1 scans were all ≥ 2 %, which is why Phase 1 saw only increases. `11` separates every operation.

### Lobes

The same pattern holds in each lobe:
- D − B: medians +0.007 to +0.023 points; never negative in any lobe of any scan.
- C − A: lobar medians −0.003 to −0.011, maxima +0.45 to +0.85.

Per-lobe tables: `aggregate/paired_differences.csv`.

## 5. Research criterion: whole-lung LAA-950 > 15 %

| | A | B | C | D |
|---|---|---|---|---|
| Scans above 15 % (whole lung) | 0 | 0 | 0 | 0 |
| Agreement between any two methods | 33 / 33 (100 %); kappa not defined (one class only) | | | |

- **Near-threshold scans** (13–17 % under any method; band fixed before measurement): **one scan**. It is below 13 % with A and B and 13.2–13.4 % with C and D, i.e. still below 15 %.
- **Lobes** (supplementary; the criterion is a proposed whole-lung research criterion and is not assumed to apply to single lobes; lobar values are compared with 15 % only to show where a method change moves a value across that number):
  - 7 lobes of 3 scans lie in the 13–17 % band;
  - one lobe is above 15 % under all four methods;
  - **one lobe (PQ-71, right middle lobe) crosses 15 % between methods: above with A, C and D, not above with B**. In that scan the frozen edge erosion removes low-attenuation boundary voxels. It is a visual-QA priority and is described separately in `21`. It is a lobar crossing, not a whole-lung classification change.
- **Projection, not an observation:**
  - for scans with B ≥ 1 % (n = 7), D was 3.9–6.6 % higher than B (relative);
  - by that arithmetic, a whole-lung B value of roughly **14.1–14.4 %** would cross 15 % under D;
  - by the largest absolute D − B seen (+0.58 points), the band is 14.4–15.0 %;
  - no scan in this sample lies in either band.

**Conclusion:** within this sample the choice of method does not change any whole-lung research classification (whole-lung agreement 33 / 33). Separately, one lobar value crosses 15 % between methods (PQ-71). Neither result can be extrapolated to lungs with more extensive emphysema, which this sample does not contain. The sample cannot test the region that matters: there are no eligible scans between about 13.5 % and 17 % under the frozen method. The cohort was not expanded to find such scans (brief).

## 6. Acquisition and reconstruction subgroups (descriptive; groups with n ≥ 5)

| Group | n | D − B median (IQR) | C − A median (IQR) | B LAA-950 median |
|---|---|---|---|---|
| Soft kernel | 24 | +0.002 (0.000 to +0.019) | −0.012 (−0.034 to 0.000) | 0.03 % |
| Sharp kernel | 9 | +0.140 (+0.029 to +0.503) | +0.116 (−0.009 to +0.475) | 2.40 % |
| z ≤ 1.0 mm | 18 | +0.001 (0.000 to +0.018) | −0.017 (−0.036 to −0.010) | 0.02 % |
| z > 1.0 mm | 15 | +0.027 (+0.016 to +0.145) | +0.012 (−0.008 to +0.130) | 0.54 % |
| Philips | 22 | +0.001 (0.000 to +0.025) | −0.010 (−0.021 to +0.001) | 0.02 % |
| PNMS | 6 | +0.073 (+0.025 to +0.134) | +0.028 (−0.010 to +0.103) | 1.20 % |
| 512² | 24 | +0.002 | −0.012 | 0.03 % |
| 768² | 6 | +0.073 | +0.028 | 1.20 % |

Siemens (5, in two name spellings) and 1024² (3) are below n = 5 and not summarised.

The subgroup differences follow the LAA level, which follows the kernel, so **kernel, spacing, vendor and LAA level are confounded** in 33 scans. No independent effect of any acquisition factor can be claimed.

## 7. Automated segmentation QC (n = 33)

| Check | Result |
|---|---|
| Arteries / veins inside the lung, % of lung | 2.7 % / 2.9 % (medians; ranges 1.7–3.6 % and 1.7–3.9 %) |
| Median HU of artery / vein mask voxels inside the lung | −447 / −460 (range −631 to −92). The masks include many partial-volume edge voxels and are not a tight lumen. |
| Artery / vein mask voxels below −950 HU | median 0.001 % / 0.003 %; maximum 2.8 % / 3.4 % |
| Airway lumen voxels below −950 HU | median 7.6 % (0.02–35.6 %); median lumen HU −771. Small airways are partial-volume, so few lumen voxels read as pure air. |
| Airway–vessel mask overlap inside the lung | 0 mL in every scan |
| Trachea, aorta, heart inside the lobe masks | 0 mL in every scan: method C / D's "mediastinal" exclusion never acts |
| Dense residual: method C parenchyma above −500 HU, % (description only) | median 2.3 % (IQR 1.8–4.8 %; range 1.1–56.3 %) |

The 56 % scan has a lung median of −390 HU and a 2.6 L lung: dense or poorly inflated lung, where LAA-950 says little. The residual voxels may be unsegmented vessels, partial volume, atelectasis, disease or poor inspiration. They are **not** treated as missed vessels and nothing is removed by HU.

**Visual QA has not been done** (`12`).

## 8. Limitations

- Sample with predominantly low LAA-950 values; no eligible scan near 15 % under the frozen method; kernel confounded with LAA level; results not extrapolated to more extensive emphysema.
- E4 rule excluded 5 scans (§1).
- Two scans await a laterality check.
- One measured scan has a 3.0 mm head-foot spacing.
- Vessel and airway masks are automatic, loose at edges and incomplete for small structures: methods C and D do not exclude all vessels or airways.
- Visual QA pending.
- Exploratory: several comparisons, no multiplicity correction, no hypothesis tested.

## Correction note (2026-12-25, Phase 3)

Wording corrected on instruction of the project lead; no number changed. "Near-normal" was replaced by "predominantly low LAA-950 values": LAA-950 alone does not show that a lung is normal. Whole-lung classification agreement is now kept apart from lobar threshold crossings; the 15 % criterion is a proposed whole-lung research criterion and is not assumed to apply to single lobes. The lobar crossing in PQ-71 is described separately in `21`. Effects seen here are not extrapolated to more extensive emphysema.
