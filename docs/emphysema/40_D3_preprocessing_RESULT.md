# 40 — D3 result: original (A) vs lung-centred (B) model input, development set (EM24)

- **Protocol:** doc 35, FROZEN 2026-12-22T06:14:39Z (runs/EM23_D3_protocol_freeze). All 7 hash-frozen files were unchanged at analysis time.
- **Run:** runs/EM24_D3_20261222_022621 (stats.json, results.csv, addendum_tr02_by_manufacturer.json, run_manifest.json).
- **Status:** exploratory and descriptive, on development data. No method is chosen and no threshold is tuned from these results (protocol §7).

## 1. Population and completeness

| | n |
|---|---|
| Development set | 278 scans / 278 patients |
| Excluded | 1: geometry exclusion D4 (rule 1). It is report-negative. |
| Eligible and paired, COLIPRI | 277 (32 report-positive, 245 report-negative) |
| Eligible and paired, CT-CLIP | 277 (32 / 245) |
| Encode failures | 0 of 554 per model |
| Rules 2–4 (no masks, unreliable mask, affine mismatch) | 0 exclusions |

- **Kernel class (inferred included):** sharp 39, soft 238.
- **Manufacturer group:** Philips 171, Siemens 71, other (PNMS) 35.

**Identity check (protocol §5.7).**
- Arm A margins re-encoded in this run match PX04 within 1.9e-7 (COLIPRI) and 1.8e-7 (CT-CLIP); n = 277 each.
- COLIPRI arm-A classifier p matches the stored p within 5.0e-5 on the 74 scans that have a stored value. The stored values are rounded to 4 decimals.

## 2. Coverage (protocol §5.1)

"Fully covered" = whole lung and every lobe ≥ 99.9 % in the model's actual input.

| Model | Partially covered under A | Partially covered under B | A → B transitions | Whole-lung coverage under A, min | Under B, min |
|---|---|---|---|---|---|
| COLIPRI | 1 | 0 | fully→fully 276, partially→fully 1, fully→partially 0 | 22.78 % | 100.0 % |
| CT-CLIP | 4 | 0 | fully→fully 273, partially→fully 4, fully→partially 0 | 14.14 % | 100.0 % |

- One scan (the same scan for both models) misses most of the lung under A.
- CT-CLIP's other 3 partially covered scans lose only a sliver of the left upper lobe: lowest lobe 99.70–99.89 %, at most 6.0 mL of lung.
- Under B, every input of both models contains 100.0 % of the segmented lung and of every lobe.

## 3. Output change B − A (development-SD units; protocol §5.2)

Constants: COLIPRI 0.1807, CT-CLIP 0.2614. Bootstrap: 5,000 patient resamples, seed 20261221.

| Model | Group | n | Signed median (95 % CI) | IQR (signed) | Median absolute (95 % CI) |
|---|---|---|---|---|---|
| COLIPRI | all | 277 | −0.005 (−0.032 to 0.042) | −0.168 to 0.183 | 0.174 (0.160 to 0.199) |
| COLIPRI | fully covered under A | 276 | −0.006 (−0.031 to 0.042) | −0.168 to 0.177 | 0.173 (0.159 to 0.199) |
| COLIPRI | partially covered under A | 1 | case description only (§6) | | |
| CT-CLIP | all | 277 | +0.018 (−0.021 to 0.062) | −0.263 to 0.285 | 0.272 (0.211 to 0.314) |
| CT-CLIP | fully covered under A | 273 | +0.018 (−0.021 to 0.062) | −0.263 to 0.277 | 0.268 (0.207 to 0.311) |
| CT-CLIP | partially covered under A | 4 | case descriptions only (§6) | | |

Range of the absolute change: COLIPRI 0.005–1.056, CT-CLIP 0.003–1.352.

**Observed.**
- The signed medians are near zero, but the typical absolute change is not: 0.17 SD for COLIPRI and 0.27 SD for CT-CLIP.
- These absolute changes come almost entirely from scans whose lung was already fully inside the input. They measure sensitivity to where the crop and padding fall, not the effect of recovering missing lung (protocol §7).

**Margin sign (descriptive only; the sign is not a validated threshold).**

| Model | A+ B+ | A+ B− | A− B+ | A− B− |
|---|---|---|---|---|
| COLIPRI | 225 | 11 | 8 | 33 |
| CT-CLIP | 96 | 14 | 14 | 153 |

## 4. Report-label AUROC per arm (protocol §5.3)

- Labels are CT-RATE text-derived labels, not a reference standard.
- 32 positives.
- The paired bootstrap uses the same resamples for A and B.

| Model | Group | n (pos) | AUROC A (CI) | AUROC B (CI) | B − A (CI) |
|---|---|---|---|---|---|
| COLIPRI | all | 277 (32) | 0.827 (0.747–0.898) | 0.820 (0.739–0.890) | −0.007 (−0.031 to 0.020) |
| COLIPRI | fully covered under A | 276 (32) | 0.827 (0.746–0.897) | 0.820 (0.738–0.890) | −0.007 (−0.031 to 0.021) |
| CT-CLIP | all | 277 (32) | 0.750 (0.651–0.839) | 0.745 (0.644–0.833) | −0.005 (−0.035 to 0.026) |
| CT-CLIP | fully covered under A | 273 (32) | 0.750 (0.654–0.843) | 0.744 (0.645–0.839) | −0.005 (−0.034 to 0.027) |

- No AUROC is computed for the partially covered groups: all their scans are report-negative (soft kernel, Philips).
- **Invalid-mask sensitivity (§5.6).** Arm-A AUROC on all 278 scans (PX04 margin for the excluded scan) is COLIPRI 0.8267 and CT-CLIP 0.7506, against 0.8270 and 0.7501 on the 277 analysed scans.

## 5. COLIPRI condition classifier at the existing cut-off p ≥ 0.9890375 (protocol §5.4)

| Group | n | A present → B present | A present → B absent | A absent → B present | A absent → B absent | Changed |
|---|---|---|---|---|---|---|
| All | 277 | 58 | 5 | 5 | 209 | 10 (3.6 %) |
| Report-positive | 32 | 20 | 1 | 0 | 11 | 1 |
| Report-negative | 245 | 38 | 4 | 5 | 198 | 9 |
| Excluding the TR02 fit half | 159 | 32 | 2 | 2 | 123 | 4 |

- 6 of the 10 changes are in the TR02 fit half, including the single report-positive change. The cut-off was fitted with the labels of those scans.
- 9 of the 10 changed scans had an arm-A p within 0.012 of the cut-off; one was 0.090 below it. Under A the p values range from 0.899 to 0.995, and under B from 0.962 to 0.998.

## 6. Partially covered scans (case descriptions, not estimates)

Per protocol §7, results for partially covered scans are case descriptions. In the shared package they are given only as counts.

<!-- LOCAL ONLY START -->
| Scan | Model | Whole A → B | Lowest lobe A → B | Change (dev SD) |
|---|---|---|---|---|
| *5 individual-scan row(s) withheld (D5)* |

For the badly cut scan, under A, both models' inputs show the abdomen, with only the lung bases at the top edge (local figures). The CT-CLIP scans with a near-complete lung show changes as large as those of fully covered scans, even though under A they missed less than 0.3 % of one lobe. These changes therefore reflect the moved crop rather than the recovered lung.
<!-- LOCAL ONLY END -->

- The scan that was missing most of the lung moved up under B for both models.
- For CT-CLIP's 3 near-complete scans, the changes (one up, two down: +0.49, −0.17 and −0.87 development SD) are within the range seen on fully covered scans. *(Corrected 2026-12-22: this line previously said "two up, one down"; values from stats.json.)*

## 7. By reconstruction (protocol §5.5)

**Change B − A (dev SD), signed median (CI) | median absolute.**

| Group | n | COLIPRI | CT-CLIP |
|---|---|---|---|
| Kernel sharp | 39 | −0.051 (−0.177 to −0.009) \| 0.177 | −0.057 (−0.189 to 0.070) \| 0.335 |
| Kernel soft | 238 | +0.025 (−0.020 to 0.063) \| 0.172 | +0.031 (−0.015 to 0.077) \| 0.263 |
| Philips | 171 | +0.006 (−0.039 to 0.066) \| 0.172 | −0.015 (−0.081 to 0.033) \| 0.263 |
| Siemens | 71 | +0.030 (−0.053 to 0.082) \| 0.167 | +0.136 (0.066 to 0.235) \| 0.281 |
| Other (PNMS) | 35 | −0.044 (−0.177 to 0.059) \| 0.187 | −0.035 (−0.181 to 0.070) \| 0.335 |

**AUROC B − A (CI).**

| Group | n (pos) | COLIPRI | CT-CLIP |
|---|---|---|---|
| Kernel sharp | 39 (4) | −0.021 (−0.111 to 0.053) | −0.029 (−0.113 to 0.074) |
| Kernel soft | 238 (28) | −0.007 (−0.033 to 0.024) | −0.004 (−0.037 to 0.029) |
| Philips | 171 (17) | +0.014 (−0.025 to 0.071) | −0.016 (−0.054 to 0.024) |
| Siemens | 71 (11) | −0.047 (−0.108 to −0.002) | +0.014 (−0.043 to 0.081) |
| Other (PNMS) | 35 (4) | −0.008 (−0.091 to 0.062) | −0.040 (−0.136 to 0.065) |

**Classifier changes (COLIPRI).**
- By kernel: sharp 0 of 39, soft 10 of 238.
- By manufacturer (addendum, deviation 2): Philips 6 of 171 (4 present→absent, 2 absent→present), Siemens 4 of 71 (1 / 3), other 0 of 35.

**Observed, with multiplicity in mind.**
- These are 5 groups × 2 models × several outcomes, with no multiplicity adjustment (protocol §5).
- Three intervals exclude zero:
  - COLIPRI sharp-kernel signed change;
  - CT-CLIP Siemens signed change;
  - COLIPRI Siemens AUROC difference, whose upper limit is −0.002.
- With this many comparisons, a few such intervals are expected by chance. The subgroups are small (4 positives in two of them), and none was prespecified as a hypothesis. They are recorded as observations, not findings.

## 8. Rendering of the actual model inputs (protocol §6; local only)

**Location and contents.**
- runs/EM24_D3_20261222_022621/local_only/model_inputs/.
- 7 scans (4 partially covered under A for either model, plus the 3 lowest-id fully covered scans) × 2 models.
- Each figure shows the mid axial, coronal and sagittal planes of the final tensor for A and B, with the mask outline.

**Visual check.**
- The mask outline lies on the lung in every panel I checked, which confirms the input geometry.
- The scan that misses most of the lung under A shows the abdomen in both models' A input.
- These images contain CT data and are not shared.

## 9. Deviations from the frozen protocol

1. **Coverage detail (§5.1).** The analysis stage tabulates whole lung, lowest lobe and excluded mL per arm. It does not tabulate left/right or superior/inferior halves. These are computed inside the coverage function but not saved. Every scan under B has 100 % whole and every-lobe coverage, so the missing columns cannot change any class.
2. **Classifier table by manufacturer (§5.5 item 4).** The analysis stage produced the 2 × 2 tables by kernel only. The manufacturer tables were computed afterwards from results.csv (addendum_tr02_by_manufacturer.json) with the same cut-off and no other change.
3. **Render environment and selection (§6, §8).**
   - The protocol put rendering in the core environment, but the final tensors come from each model's own processor, which lives in the model environment. That environment has no matplotlib.
   - The render stage therefore saves the mid planes in the model environment, and a new `plot` stage draws them in the core environment.
   - The first render version selected partially covered scans from COLIPRI only. It failed (no matplotlib) before producing output and was corrected to use either model, as §6 requires.
   - CT-CLIP's coronal and sagittal display aspect was corrected to its 1.5 / 0.75 mm spacing after visual review.
   - No analysis number is affected.

## 10. Interpretation

**Supported, within these conditions:**
- Lung-centring removed the one major and three minor coverage losses for both models.
- On scans that were already fully covered, moving the crop changes the scores by a typical 0.17 (COLIPRI) or 0.27 (CT-CLIP) development SD, with no consistent direction.
- Report-label AUROC did not change materially: B − A was −0.007 and −0.005, with CIs spanning zero.
- 10 of 277 classifier calls changed (5 each way). 9 of the 10 had an arm-A p within 0.012 of the cut-off; one was 0.090 below it. 6 of the 10 are in the 118-scan fit half whose labels set the cut-off; 4 are among the other 159 scans. *(Corrected 2026-12-22, Phase 6 review: this line previously said "all near the cut-off".)*

**Not supported:**
- that B is better or worse than A;
- that either model is accurate;
- any choice between A and B on these numbers (protocol §7).

**Possible explanation (unverified):** the scores are sensitive to the position of the anatomy inside the fixed crop and padding. Descriptively, the placement changes are of a similar size to the reconstruction changes in Cohort B (median absolute sharp − soft change over 60 patient pairs: COLIPRI 0.277, CT-CLIP 0.124 development SD). The two experiments use different cohorts (277 development scans vs 60 patients with paired reconstructions, 45 of whom are also in the development set), different perturbations and different label mixes, so this is a descriptive side-by-side, not a statistical comparison; no ratio between them is a tested quantity. *(Wording clarified 2026-12-22, Phase 6 review.)*

**Coverage meaning.** "Fully covered" means that the TotalSegmentator lung inside the **acquired CT volume** lies inside the model input. It does not mean that the patient's whole anatomical lung was scanned. The 99.9 % threshold is an engineering QA definition, not a clinically validated threshold.

## 11. Limitations

- Development data that was used in earlier work.
- Text-derived report labels.
- One dataset.
- B's lung box and every coverage number come from TotalSegmentator masks (predictions).
- The partially covered group is too small to estimate anything.
- No multiplicity adjustment.
