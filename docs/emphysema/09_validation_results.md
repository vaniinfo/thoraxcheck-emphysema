# Emphysema extension: results so far

## Phase 1 pilot: quantitative engine on 11 local scans (2026-12-21)

Run: `runs/EM1_quant_pilot11_20261221_101538` (cases `runs/test_logs/cases_em_pilot11.json`; config
`configs/emphysema_quant_v1.json`). Earlier runs `EM1_quant_pilot11_20261221_100121` and `..._100822` are superseded
(made before two quality-check fixes, listed below; their LAA / Perc15 values are identical).

**What this pilot is:** a technical check that the engine runs, that its numbers agree with the existing measurement,
and that the quality checks fire for the right reasons. **What it is not:** an accuracy study. Reference labels are
shown for orientation only; 11 scans and 1 physician-positive scan support no accuracy statement.

Scans chosen before any Phase 1 output was seen: all 4 physician-graded scans, 3 report-positive scans (clean,
noisy / sharp, low LAA), one patient with a sharp and a soft reconstruction of the same study, and 2 report-negative
"challenging" scans (high LAA; poor breath-in).

| Scan | Kernel | Noise (HU) | Lung (mL) | LAA-950 % | LAA-950 % (<=) | LAA-910 % | Perc15 (HU) | Upper / lower LAA-950 % | Report label | Reader | Limitations |
|---|---|---|---|---|---|---|---|---|---|---|---|
| *11 individual-scan row(s) withheld (D5)* |

Report label: CT-RATE, derived from report text (1 = emphysema mentioned). Reader: one physician, not blinded (graded on open review pages that showed the tool answers);
names not recorded here.

### Checks

- **Agreement with the existing measurement:** one pilot scan's LAA-950 and Perc15 equal evidence row
  E31 and run E20 (same region and definitions). 11 of 11 measured, 0 failed.
- **Unit tests:** 13 new (strict vs "<=" threshold, voxel-weighted whole lung, anisotropic volumes, Perc15, groups,
  missing / empty lobes, airway exclusion accounting, lobe overlap, mask shape mismatch, every suitability state,
  thickness parsing, kernel class, outside-air and coverage helpers, -1024 floor vs padding). Full suite: 419 passed,
  4 expected failures.
- **Exclusions:** edge erosion + airway exclusion removed 3.6 to 9.1 % of the lung outline (limit 25 %). LAA-950
  without exclusions differs by at most 0.13 percentage points on these scans.
- **Time:** 17 to 94 s per scan on the CPU (the 768x768 and 1024x1024 scans are the slowest).

### Observations (descriptive, not conclusions)

1. **Kernel effect on the same lungs:** in one pilot pair, sharp 38 % vs soft 27 %, with about five times the noise. Direction and size
   match the literature (Gierada 2010: 33 % with B30f vs 41 % with B50f). Sharp-kernel values are not comparable with
   soft-kernel values.
2. **Every CT-RATE scan in the pilot fails QIBA's slice condition** (<= 1.0 mm) or has no thickness on record. All are
   therefore "suitable with limitations"; none is "suitable" in the QIBA sense.
3. **Minimal disease is not visible to a density threshold:** the one physician-positive scan ("minimal", upper lobe)
   has LAA-950 0.015 %. Expected: Fleischner "trace" and "mild" grades cover under 5 % of a lung zone.
4. **A report-negative scan with LAA-950 above 4 %** (clean soft kernel, good breath-in) and report-positive
   scans near 0 %: discordances for physician review, not errors of either source.
5. **Poor breath-in** (two scans, under 2 L) drives LAA towards 0;
   these scans cannot show low attenuation reliably.
6. **Threshold sensitivity:** in two soft-kernel scans, LAA rises six- to eleven-fold between -970 and -910. LAA-910 is dominated by normal lung on soft kernels here; it is a sensitivity value only.

### Changes made after the first pilot run (engineering fixes, label-independent)

- The "padding in lung" check fired on case077_a_1 and case009_a_2. Inspection: no padding had been replaced and
  no value below -1024 exists; the scanner stores values clipped at -1024. Now a separate note
  (`floor_at_minus_1024`) that does not change the status; "padding in lung" needs recorded padding.
- Older QC records lack the kernel note; the kernel is now inferred from the dataset metadata with the fetch step's
  soft-kernel list and marked "(inferred)".
- Slice-thickness limit set to QIBA's 1.0 mm (the first draft had a 1.5 mm placeholder), from the literature review.

## Phase 2 (2026-12-21): audit, cohort, CLIP prompts, reconstruction pairs, minimal case

All results are exploratory. None is an accuracy claim. The reference for every AUROC below is the CT-RATE
report-derived label.

| Item | Result | Detail |
|---|---|---|
| EM2 technical audit (11 pilot scans) | 11 checks PASS on all scans. Source voxel-by-voxel: 5 identical, 6 not checkable. Airway lumen check WARN on 9 (expectation too strict; mask includes wall). QIBA 1.0 mm: FLAG on 11 | 13 |
| Legacy 6 % rule | isolated as `legacy_checklist_laa950_ge_6pct`; no longer in the emphysema engine; tests added | 12 |
| EM3 physician cohort | 60 unique patients in 5 strata of 12; 278 development; 60 reserve; 70 excluded | 14 |
| PX04 presence AUROC (development, 278 / 32 positive) | COLIPRI 0.827, CT-CLIP 0.751; densitometry LAA-950 0.704 (soft only 0.755) | PX04 RESULT |
| PX04 subtype prompts | < 10 positives each; scores track the presence score (Spearman 0.83–0.99) | PX04 RESULT |
| EM4 reconstruction pairs (15) | sharp − soft LAA-950 median +8.6 points, 15/15 positive. CLIP scores shift by 0.1 (CT-CLIP) and 0.5 (COLIPRI) development SD | 16 |
| EM5 minimal case | whole-lung LAA-950 0.015 %; no regional focus at −950; neither CLIP model flags it | 15 |
| PX05 LVLM probe | NV-Reason-CT readable; P2 yes on 3/4 report-positive and 0/4 report-negative development scans; same answer on sharp and soft in 15/15 pairs. MedGemma: Yes to every direct question. P7 grade uninformative in both | PX05 RESULT |
| EM6 statistical audit (development, 278 / 32) | AUROC (95 % CI): COLIPRI 0.827 (0.750–0.895), CT-CLIP 0.751 (0.657–0.837), LAA-950 0.704 (0.606–0.790). COLIPRI − LAA-950 +0.123 (+0.009 to +0.234), exploratory. Out-of-fold: adding COLIPRI to LAA-950 +0.142 (CI +0.049 to +0.254); adding LAA-950 to COLIPRI +0.007 (CI includes 0). Zero-shot subtype scores uninformative | 19 |

## Phase 3 (2026-12-21): statistics, robustness, structured LVLM tests, minimal-case follow-up

All exploratory; development scans only; reference = report label unless stated. **These are not clinical diagnostic
performance figures.** COLIPRI is not shown to be superior to quantitative CT for clinical use; the paired difference below is an
exploratory report-label result. Consistency across reconstructions is not correctness. Zero-shot subtype prompts do not work.

| Item | Result | Detail |
|---|---|---|
| COLIPRI score scale | Our PX04 script multiplied by the temperature; the package divides. Fixed; re-scored from stored embeddings. Ranks and every AUROC unchanged (ρ = 1.000); ens_mean 0.829 → 0.826 | PX04 RESULT, 19 |
| EM7 reconstruction robustness (15 pairs) | ICC sharp vs soft: LAA-950 0.11, COLIPRI 0.93, CT-CLIP 0.98; operating-point agreement 3/15, 15/15, 15/15 (mostly agreement on negative). The kernel difference survives model preprocessing (ratio 1.3–1.6 after resampling); "preprocessing removes it" not supported | 20 |
| EM2 source check | after authorized download: voxel-identical source on 11 / 11 pilot scans | 13 |
| EM5b minimal case, sharp reconstruction | Same acquisition probable (identical grid, 41/44 metadata fields). LAA-950 0.015 % (soft Br40f) vs 16.7 % (sharp Bl56f), evenly in all lobes; not a location; not evidence of emphysema | 15 §8 |
| PX07 MedGemma conditioning | Answer set by wording: N / QPOS / CTXP present 12/12; QNEG / CTXN / FC absent 12/12; black images give the same answers 12/12 and lucency descriptions. **Removed from the primary pipeline** (rule §12.4) | PX07 RESULT |
| PX08 / PX08b NV-Reason-CT structured | Format not followed (0/42 JSON, 0/42 lines). Across PX05 prompts: P7 grade "mild" on 38/42 incl. 34 scans where P2 says no (81 % raw cross-prompt contradiction). Presence stable across kernels 15/15; changes with wording on 3/42. Severity / subtype not shown on any page | PX08 RESULT |
| PX06 slice selection pilot (MedGemma, dev12, 288 answers) | Q1 "present" on all 144 inputs; slice choice and evidence shown changed 0 answers; rule for a larger PX06 not met. Q2 (low attenuation, post-hoc reading) depends on the scan but not on the reference: most on 2 reader-absent scans, never on the minimal case; the −950 overlay raised descriptions (S1A 2 → S1B 4, S2A 3 → S2B 6 of 12). S6 not run (no physician marks). Negative / uninformative for this model | PX06 RESULT |
| v3_14 re-scores | RS01 46: no status change; emph15: one scan present → cannot tell | 12 §6 |

## Phase 4 (2026-12-21): coverage, preprocessing, texture, Cohort B (checkpoint doc 28)

All exploratory, development data only; consistency results are not accuracy.

| Experiment | Main result | Doc |
|---|---|---|
| EM16 coverage (527 scored scans) | 229 with masks: COLIPRI / CT-CLIP partial on 3 chest-and-abdomen scans (each under half of the lung), NV-Reason-CT on 1 (94.7 %); 298 unknown | 20 §4.5b |
| EM15 | case068_a_3: two stacked acquisitions (class E); case059_a_2: suspected spacing problem, unresolved; both flagged unreliable | 30 |
| EM18 feasibility (12 scans) | B and C feasible (11 / 12, 0 failures); both restore coverage on case004_a_2 but shift margins on fully covered scans (CT-CLIP C +0.65 SD median) | 32 |
| EM17 texture (6 pairs) | COLIPRI margin rises with unsharp masking (+0.09 / +0.22 / +0.57 SD), not with noise; CT-CLIP changes within ±0.16 SD; COLIPRI's 2 mm grid keeps texture ratio 1.39 of the real 2.29 | 32 |
| EM12 Cohort B (60 pairs) | LAA-950 +9.06 points sharp − soft in arms A / B / C alike (60 / 60 higher); dev-SD shift LAA-950 +2.76, COLIPRI +0.22, CT-CLIP +0.01; ICC 0.12 / 0.94 / 0.98; classifier 59 / 60 same; NV-Reason-CT presence 56 / 60 same, P2–P7 contradiction 46–48 / 60 | 33 |

## Phase 5 (2026-12-22): geometry, coverage audit, D3 preprocessing, pilot readiness

All exploratory, development data only; consistency results are not accuracy.

| Item | Main result | Doc |
|---|---|---|
| D4 geometry | case068_a_3 and case059_a_2 excluded (configs/scan_quality_flags_v2.json; label-independent evidence). The case059_a_2 exclusion changes EM6 AUROCs by at most 0.0005 (COLIPRI 0.8267 → 0.8270, CT-CLIP 0.7506 → 0.7501, LAA-950 0.7036 → 0.7034) | 34 |
| D2 coverage (EM21) | 298 unknown scans: 247 eligible, 51 EM3 reserve excluded, 0 Cohort C. Segmentation 247 / 247 ok; 0 unreliable masks; COLIPRI and NV-Reason-CT 247 fully covered; CT-CLIP 244 fully + 3 near complete (lowest lobe 99.70–99.89 %); 2 acquisition cuts. Development set: 278 / 278 now with masks | 39 |
| D3 A vs B (EM24, frozen protocol) | 277 paired scans per model, 0 failures. Under B 0 partially covered (A: COLIPRI 1, CT-CLIP 4). Change B − A median absolute COLIPRI 0.174, CT-CLIP 0.272 dev SD, signed ≈ 0. AUROC B − A COLIPRI −0.007 (−0.031 to 0.020), CT-CLIP −0.005 (−0.035 to 0.026). Classifier calls changed 10 / 277 | 40 |
| Cohort B post hoc (§2) | Reviewer's by-label numbers reproduced locally; COLIPRI sharp-higher shift mainly in report-negative (40 / 48) | 33 §7–8 |
| Pilot readiness (D5) | EM19 pack: 16 / 16 pages pass; stage A 19 / 19, stage C 18 / 18 checks; 0 disclosure findings; nothing sent | 38 |
