# P01: Impact of Anatomical Exclusion and CT Reconstruction on Quantitative Emphysema Assessment

> **DRAFT / PROPOSED — NOT FROZEN OR AUTHORIZED FOR EXECUTION**
> Version 0.2, 2026-12-27

## In plain words

Emphysema destroys lung tissue, and the damaged areas look very dark on CT. A computer can report the percentage of the lung that is very dark: **LAA-950**, the share of measured lung voxels at or below −950 HU.

That percentage depends on what counts as "lung". Airways contain air and look dark. Vessels are dense and look bright. Leaving them in or out changes the number. The reconstruction setting of the scanner ("sharp" or "soft" images) changes it too, and by much more.

**The question:** on the same scan, how much does LAA-950 change when the segmented airways and vessels are left out, does this matter near the 5 % research reference, and does it change the effect of a sharp reconstruction?

## Possible contribution

Leaving out airways and vessels is **already standard practice**. The study does not propose a new method. It could add:
1. **how often the masks are wrong** at the lung edge, in scars, bullae, airways and vessels, judged by people, and what this does to LAA-950;
2. how large the change is in the **single patient**, not only on average;
3. how often a scan moves across the 5 % reference;
4. whether the change differs between sharp and soft images of one confirmed acquisition.

A smaller denominator raises a percentage. That is arithmetic and not a contribution.

See the [novelty matrix](01_novelty_matrix.md).

## What we have seen so far

All values are from exposed development scans with automatic masks that nobody has reviewed. None says anything about accuracy.

| Statement | Kind | Population | Source |
|---|---|---|---|
| Median LAA-950 was 0.292 % (A), 0.271 % (B), 0.273 % (C) and 0.285 % (D) | Observation | 33 development scans, engine 1.0.0 | [60](../../parenchyma/60_criterion_5pct_results.md) §3 |
| C minus A: median −0.009 points; 11 up, 22 down | Observation | same 33 | [60](../../parenchyma/60_criterion_5pct_results.md) §6 |
| Removing vessels raised the value in 33 of 33. Removing the airway lumen lowered it in 30 of 33 | Observation | same 33 | [60](../../parenchyma/60_criterion_5pct_results.md) §6 |
| No scan crossed 5 % with any method. **There were no scans close to 5 %, so this does not show that the methods are equivalent** | Observation with a limit | same 33; 3 of 33 at or above 5 %, all sharp kernel, true status unknown | [60](../../parenchyma/60_criterion_5pct_results.md), [71](../../parenchyma/71_scientific_review_amendments.md) |
| No scan of the separate addendum reached 5 % | Observation | 5 scans, never pooled with the 33 | [60](../../parenchyma/60_criterion_5pct_results.md) |
| Sharp images gave higher LAA-950 in 60 of 60 pairs, median +9.06 points | Observation | Cohort B, Method B, below −950 HU | [33](../../emphysema/33_cohortB_results.md) |
| Exclusion did **not** reduce the sharp–soft gap. Median contrast within patients +0.29 points (95 % interval 0.21 to 0.42) | **Negative**, exploratory | 45 of 60 pairs; 15 lost to the 4095 HU rule | [77](../../parenchyma/77_kernel_exclusion_pairs.md), amended |
| In kernel-only pairs the contrast was +0.31 (0.07 to 0.43) | Exploratory, very small group | 8 of those 45 pairs | [77](../../parenchyma/77_kernel_exclusion_pairs.md) |
| 79 of 100 attempted patients were measured; 75 were below 1 %, 4 between 1 and 5 %, none at 5 % or above | Observation | development patients, soft kernel | [76](../../parenchyma/76_borderline_feasibility.md), amended |
| A new edge-cleaning method failed 2 of 5 criteria and was rejected | **Negative** | artificial images | [66](../../parenchyma/66_edge_experiment_stage1_results.md) |
| One phantom: 3 of 5 limits passed, 2 failed | **Negative / unexplained** | one phantom scan | [78](../../parenchyma/78_phantom_size_check.md) |
| Same mask in other software: identical counts in all 14 cases | Computational check only | 4 synthetic and 10 development scans | [67](../../parenchyma/67_software_comparison_stage1_results.md) |
| Masks are anatomically correct | **Pending** | 38 rows not reviewed | [33](../../parenchyma/33_START_HERE_visual_qa.md) |

**About the +0.29:** it is the median of each patient's own contrast. It is *not* the difference between the two median gaps (7.97 for A and 8.28 for C). That earlier reading was corrected. "Same acquisition" is probable in these pairs, not confirmed.

## Limits that remain even if the study succeeds

- "Excluded" always means *segmented* structures. Small vessels and airways stay in every method.
- The 5 % reference is a published convention without a derivation for this lung definition. It is not a diagnosis.
- Agreement with visual reading is not proof of disease; there is no tissue reference.

## Feasibility

| Need | State |
|---|---|
| Measurement program | Exists (engine 1.0.0 definitions, frozen) |
| Reviewed masks | **Missing** |
| Patients near and above 5 % | **Missing** in present data |
| Confirmed same-acquisition pairs | **Missing** |
| Two physicians, a third for disagreements | **Missing** |
| Faculty sponsor and permission | **Missing** |

**Main risks:** the change may be small and harmless; then a short technical note is the honest result. Patients near 5 % are rare, so many must be screened. Drawing reference masks may take 240–480 hours.

Next: [protocol](02_protocol_DRAFT.md) · [statistics](03_statistical_analysis_plan_DRAFT.md) · [experiments](04_experiment_registry.md) · [data](05_dataset_reference_plan.md) · [decisions](06_decision_gates.md)
