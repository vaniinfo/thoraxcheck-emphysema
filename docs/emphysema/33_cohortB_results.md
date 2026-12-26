# EM12: Cohort B reconstruction robustness, results (protocol doc 24, frozen 2026-12-21)

**Status:** development cohort B, 60 patients (15 existing + 45 new consecutive), one sharp and one soft reconstruction of the same probable acquisition each. Consistency between reconstructions, **not correctness**: no physician annotation exists for this sample. No Cohort C scan used. No threshold fitted.

**Run:** `runs/EM12_cohortB_20261221_220345/`
- `pairs_measure.jsonl`, `run_manifest_measure.json` (measure stage, CPU);
- `stats_quant.json`, `pairs.csv`, `bland_altman_laa950_arms.png` (quantitative statistics);
- `stats_models.json`, `pairs_models.csv` (model outputs, read from stored runs; no model was re-run by this stage).

Model inputs used:

| Model | Runs |
|---|---|
| COLIPRI PX04 | `PX04_colipri_emphysema_20261221_220345` (527 scans) |
| CT-CLIP PX04 | `PX04_ctclip_emphysema_20261221_124916` (text and 480 scans) + `…_220935` (46 Cohort B scans) |
| COLIPRI condition classifier | `P3_colipri_90cases_20261221_224421` (90 scans), earlier P3 runs for the existing 30 scans (`…20cases_20261117_192152` 12, `…20cases_20261118_072109` 12, `…15cases_20261221_122200` 6); same model revision 892e42ec |
| NV-Reason-CT P2 / P7 | `PX05_nvreason_emphysema_cohortB90_20261221_221259` (90 scans), `PX05_nvreason_emphysema_recon_20261221_144815` (30 scans); reader px05_reader_v3 |

**Correction made during analysis (before results were written):** the stratum rule first matched the manufacturer string "SIEMENS" exactly, so the 21 pairs recorded as "Siemens Healthineers" fell into the Philips stratum (1 vs 59). Fixed to a case-insensitive prefix match; stats and models were rerun. Final strata: **Siemens kernel-only 22, Philips kernel + geometry 38.** Whole-sample results were unaffected.

## 1. Completeness

| | n |
|---|---|
| Pairs | 60 |
| Measured | 60 (0 failed) |
| Mapping validated (body Dice ≥ 0.95 and lung-centroid offset ≤ 3 mm) | 59 |
| Not validated | case005 (centroid offset 7.73 mm, valid-lung Dice 0.942); no arm B / C values |
| Model outputs missing | 0 for COLIPRI, CT-CLIP, classifier and NV-Reason-CT |

Mapping quality (validated pairs): median valid-lung Dice 0.983; median lobe Dice 0.975–0.984; minimum body Dice 0.974.

## 2. Quantitative measures, sharp − soft

### Is the LAA-950 gap explained by segmentation? (arms A / B / C)

| Arm | n | Median difference (points) | 95 % CI (bootstrap) | Bland–Altman bias (limits) | Sharp higher |
|---|---|---|---|---|---|
| A: each scan its own mask | 60 | +9.06 | 6.65 to 11.12 | +9.87 (−4.38 to +24.11) | 60 / 60 |
| B: soft mask in both | 59 | +9.05 | 6.90 to 11.05 | +9.97 (−4.22 to +24.17) | 59 / 59 |
| C: intersection mask | 59 | +9.07 | 6.90 to 11.15 | +9.97 (−4.22 to +24.16) | 59 / 59 |

**Observed:** the gap is the same in all three arms: **the LAA-950 reconstruction gap persists when the lung region is held fixed.** This does not exclude every possible segmentation-related effect (e.g. partial-volume handling at the mask boundary is shared by both reconstructions within an arm). [Wording corrected in Phase 5 per the supervisor's review.]

### By stratum (arm A, LAA-950)

| Stratum | n | Median (CI) | Sharp higher |
|---|---|---|---|
| Siemens kernel-only (same geometry) | 22 | +9.65 (6.65 to 15.95) | 22 / 22 |
| Philips kernel + geometry | 38 | +7.45 (4.90 to 10.86) | 38 / 38 |
| Existing 15 | 15 | +8.58 (4.51 to 10.86) | 15 / 15 |
| New 45 | 45 | +9.15 (5.97 to 12.43) | 45 / 45 |

**Supported:** in the 22 Siemens pairs, kernel is the only recorded difference (same matrix, same slice spacing), so the gap there is attributable to the kernel. The existing-15 row reproduces EM7 exactly (+8.58, CI 4.51 to 10.86).

### Other measures (arm A, n = 60)

| Measure | Soft median | Sharp median | Median difference (CI) | Sharp higher |
|---|---|---|---|---|
| LAA-950 (%) | 0.09 | 9.11 | +9.06 (6.65 to 11.12) | 60 / 60 |
| LAA-910 (%) | | | +14.32 (11.36 to 17.14) | 59 / 60 |
| Perc15 (HU) | | | −45.0 (−47 to −42) | 0 / 60 |
| Mean lung HU | | | −2.08 (−2.31 to −1.88) | 3 / 60 |
| Lung volume (mL) | | | +5.8 (1.5 to 11.9) | 39 / 60 |
| LAV-950 (mL) | | | +329 (229 to 496) | 60 / 60 |

Lobar LAA-950 median differences (arm A): RUL +9.5, RML +11.4, RLL +7.1, LUL +10.2, LLL +6.2.

Threshold curve (arm A, medians): the sharp − soft gap is present at every threshold from −1000 HU (3.09 % vs 0.001 %) to −850 HU (44.6 % vs 34.2 %).

### Factors

| Factor | Soft median | Sharp median | Median difference (CI) |
|---|---|---|---|
| Aorta noise SD (HU, robust) | 16.3 | 83.8 | +66.0 (60.1 to 72.7); sharp higher 60 / 60 |
| Valid lung at ≤ −1024 HU (%) | 0.0 | 1.5 | +1.5 (0.8 to 2.0); 60 / 60 |
| LAA-950, lung eroded a further 2 mm | 0.08 | 8.04 | +7.98 (5.97 to 11.29); 60 / 60 |
| Airway volume inside lung (mL) | 18.0 | 17.1 | −0.79 (−1.06 to −0.52) |

**Possible explanation (not tested here):** the sharp kernel's higher noise pushes lung voxels below −950 HU. Partial volume at the lung edge is not the main cause, because eroding 2 mm leaves most of the gap (7.98 of 9.06 points).

## 3. Model outputs, sharp − soft

Development-SD units: margin difference divided by the between-patient SD of the margin over the 278 development scans (EM7 rule, ddof 0: COLIPRI 0.1804, CT-CLIP 0.2609). LAA-950 uses EM7's rule on log10(LAA + 0.1) (development SD 0.528). **Raw LAA-950 points and raw model scores are never compared directly.**

| Measure | Stratum | n | Median difference (dev SD) | 95 % CI | Spearman sharp vs soft | ICC(A,1) | Sharp higher |
|---|---|---|---|---|---|---|---|
| **LAA-950 (log z)** | all | 60 | **+2.76** | 2.58 to 3.12 | 0.785 | **0.123** | 60 / 60 |
| | Siemens | 22 | +2.42 | 1.85 to 2.72 | 0.823 | 0.207 | |
| | Philips | 38 | +3.10 | 2.70 to 3.34 | 0.692 | 0.079 | |
| **COLIPRI margin** | all | 60 | **+0.22** | 0.11 to 0.31 | 0.961 | **0.937** | 45 / 60 |
| | Siemens | 22 | +0.11 | −0.05 to 0.24 | 0.956 | 0.966 | 14 / 22 |
| | Philips | 38 | +0.30 | 0.18 to 0.51 | 0.950 | 0.910 | 31 / 38 |
| | existing 15 | 15 | +0.52 | 0.48 to 0.65 | 0.968 | 0.930 | 12 / 15 |
| | new 45 | 45 | +0.18 | 0.04 to 0.25 | 0.960 | 0.943 | 33 / 45 |
| **CT-CLIP margin** | all | 60 | **+0.01** | −0.04 to 0.06 | 0.978 | **0.976** | 32 / 60 |
| | Siemens | 22 | +0.04 | −0.03 to 0.14 | 0.975 | 0.989 | 14 / 22 |
| | Philips | 38 | −0.01 | −0.09 to 0.07 | 0.975 | 0.966 | 18 / 38 |

Raw COLIPRI score: median difference +0.022 (sharp higher 45 / 60). Raw CT-CLIP score: +0.002 (32 / 60). Full per-stratum score statistics are in `stats_models.json`.

**Observed:**
- In the same development-SD units, LAA-950 moves about 13 times as far as COLIPRI and more than 100 times as far as CT-CLIP.
- Rank association (Spearman) stays ≥ 0.95 for both models and is 0.785 for LAA-950. Absolute agreement (ICC(A,1)) is 0.94 / 0.98 for the models and 0.12 for LAA-950. Spearman measures rank association; ICC(A,1) measures absolute agreement; both are reported.
- The existing 15 pairs show a larger COLIPRI shift (+0.52) than the new 45 (+0.18). That subgroup was selected differently (doc 21), so this is not a trend.

**Not supported:** "stable" is not "correct". Consistency says nothing about whether either reconstruction's score is right.

### Report-label discrimination per reconstruction (descriptive, 12 report-positive of 60)

| | Sharp | Soft |
|---|---|---|
| COLIPRI margin AUROC | 0.898 | 0.932 |
| CT-CLIP margin AUROC | 0.875 | 0.877 |

No CI, no test: 12 positives, development data, report labels are not a reference standard.

## 4. COLIPRI condition classifier (frozen TR02 cut-off 0.9890375)

| | n |
|---|---|
| Pairs compared | 60 |
| Same class | 59 |
| Present (sharp / soft) | 17 / 16 |
| Changed | 1: sharp present, soft absent (both close to the cut-off) |

p_present is stored to 4 decimals; the cut-off is applied as p ≥ 0.9890375.

## 5. NV-Reason-CT presence (P2), severity not analysed

| | Sharp (n = 60) | Soft (n = 60) |
|---|---|---|
| present | 13 | 11 |
| absent | 47 | 49 |
| indeterminate | 0 | 0 |
| invalid_response (parse failure of P2) | 0 | 0 |
| Raw P2-vs-P7 contradictions | **46** | **48** |
| P7 first line not readable by px05_reader_v3 | 1 | 2 |

Agreement: same presence in 56 / 60 (absent/absent 46, present/present 10). Changed: case060, case019, case040 (present on sharp only), case076 (present on soft only).

**Raw responses (first lines; prompt texts below):**

| Pair | Recon | P2 first line (raw) | P7 first line (raw) |
|---|---|---|---|
| *1 individual-scan row(s) withheld (D5)* |
| | soft | "no" | "mild" |
| *1 individual-scan row(s) withheld (D5)* |
| | soft | "yes. mild emphysematous changes are present in both lungs" | "mild" |
| *1 individual-scan row(s) withheld (D5)* |
| | soft | "no" | "mild. emphysema is identified in both lungs, more prominently in the upper lobes" |
| *1 individual-scan row(s) withheld (D5)* |
| | soft | "no. emphysema is not evident on this ct. the lungs show mosaic attenuation inste…" | "mild; emphysema is present but not severe" |

Prompts:
- P2: "Is emphysema present in this CT? Answer Yes, No or Uncertain on the first line, then give the visual evidence in one or two sentences."
- P7: "Grade centrilobular emphysema using the Fleischner Society categories: none, trace, mild, moderate, confluent, advanced destructive, or uncertain. Give one category on the first line, then the reason."

**Observed:**
- In the 90 new scans, P7 answered "mild" on 85, including 68 scans where P2 said "no" in the same session.
- The P7 answers the reader cannot parse are "severe…" (not a Fleischner category offered), "no emphysematous change" and "no emphysema" (a refusal of the grade wording, not "none"). The frozen parser was not changed.

**Interpretation:** the P7 grade is not a usable severity signal. That is already the pipeline rule (`active.nvreason_presence`: presence only, severity not reported). The contradiction rate is a property of the model and prompt pair, not of reconstruction (46 vs 48).

## 6. Limitations specific to EM12

- Consistency only; no reference standard. 12 report-positive patients.
- Philips pairs change kernel and slice geometry together; only the 22 Siemens pairs isolate the kernel.
- One acquisition per patient; "probable" same acquisition (CT-RATE has no UIDs).
- The existing 15 were not sampled consecutively (doc 21).
- Many outputs over many strata: all results are descriptive, unadjusted for multiplicity (doc 10 item 25).

## 7. Interpretation notes added in Phase 5 (supervisor review)

**Primary analysis unchanged.** The frozen 60-patient analysis above stays the primary result. The Siemens subgroup was a protocol stratum (doc 24 §4), not the prespecified primary analysis. It is emphasised here only because it isolates the kernel.

**Kernel-only interpretation (22 Siemens same-geometry pairs).** Same matrix and slice spacing; only the kernel differs.

| Measure | Signed median (95 % CI) | Median absolute change | Spearman | ICC(A,1) |
|---|---|---|---|---|
| LAA-950 (points) | +9.65 (6.65 to 15.95) | 9.65 (22 / 22 sharp higher) | — | — |
| LAA-950 (log z, dev SD) | +2.42 (1.85 to 2.72) | | 0.823 | 0.207 |
| COLIPRI margin (dev SD) | +0.107 (−0.045 to 0.24) | 0.219 | 0.956 | 0.966 |
| CT-CLIP margin (dev SD) | +0.037 (−0.03 to 0.138) | 0.080 | 0.975 | 0.989 |

The 38 Philips pairs change kernel and slice geometry together (COLIPRI +0.299, absolute 0.354; CT-CLIP −0.007, absolute 0.155). Their differences cannot be attributed to the kernel alone.

**Signed and absolute changes.** Positive and negative changes can cancel in a signed median, so both are given:

| Model | Signed median (all 60) | Median absolute (all 60) |
|---|---|---|
| COLIPRI | +0.218 | 0.277 |
| CT-CLIP | +0.013 | 0.124 |

CT-CLIP's near-zero signed median hides a typical absolute change of 0.12 development SD.

**Terminology.** Spearman = rank association; ICC(A,1) = absolute agreement. Both are reported. Doc 24 (frozen) calls Spearman "rank consistency"; its wording is left unchanged.

## 8. Post-hoc analysis by report label (Phase 5 brief §2; NOT prespecified)

This analysis was first computed by the external reviewer from the packaged CSV and reproduced locally with identical values (`scripts/emphysema_cohortB_robustness.py posthoc`; outputs `stats_posthoc_by_label.json`, `posthoc_margin_by_label.csv`).
- Descriptive only. No new hypothesis, no test.
- **Report-negative does not mean disease-free.** Report labels are not a reference standard.
- 12 report-positive patients: one patient can move the positive-group median.

Margin change, sharp − soft (development-SD units; per-scan values rounded to 3 decimals as in the CSV; bootstrap 95 % CI of the median, 5,000 resamples, seed 20261221):

| Model | Group | n | Signed median (CI) | Median absolute (CI) | Sharp higher |
|---|---|---|---|---|---|
| COLIPRI | report-negative | 48 | +0.277 (0.175 to 0.484) | 0.2855 (0.197 to 0.484) | 40 / 48 |
| COLIPRI | report-positive | 12 | −0.016 (−0.258 to 0.128) | 0.2015 (0.059 to 0.425) | 5 / 12 |
| CT-CLIP | report-negative | 48 | +0.037 (−0.023 to 0.100) | 0.1245 (0.083 to 0.169) | 27 / 48 |
| CT-CLIP | report-positive | 12 | −0.046 (−0.361 to 0.053) | 0.188 (0.049 to 0.416) | 4 / 12 |

On the CSV's 3-decimal values, CT-CLIP "sharp higher" is 31 / 60; on unrounded margins it is 32 / 60. One pair (case003, raw difference +0.000035) rounds to 0.

Classification against report labels (descriptive; not accuracy):

| Method | Reconstruction | TP | FN | FP | TN | Discordant pairs (sharp vs soft) |
|---|---|---|---|---|---|---|
| COLIPRI classifier (TR02 cut-off 0.9890375) | sharp | 10 | 2 | 7 | 41 | 1 (report-negative) |
| | soft | 10 | 2 | 6 | 42 | |
| NV-Reason-CT P2 presence | sharp | 9 | 3 | 4 | 44 | 4 (all report-negative) |
| | soft | 9 | 3 | 2 | 46 | |

NV-Reason-CT:
- report-positive: 9 / 12 present on both reconstructions; 3 / 12 absent on both.
- report-negative: present 4 / 48 (sharp) and 2 / 48 (soft); 1 present on both, 43 absent on both.

**Observed (post hoc):**
- COLIPRI's sharp-higher shift sits mainly in report-negative patients (40 / 48 sharp higher).
- Among report-positive patients the signed median is near zero, while the absolute change (0.20 SD) is not small.
- All reconstruction-dependent classification changes occurred in report-negative patients.

**Not supported:** any conclusion about disease status, or that the shift is a false-positive mechanism. Both would need a reference standard and a prespecified test.
