# P01 protocol

> **DRAFT / PROPOSED — NOT FROZEN OR AUTHORIZED FOR EXECUTION**
> Version 0.1, 2026-12-27. Not registered. No patient has been selected.

**Title:** Impact of Anatomical Exclusion and CT Reconstruction on Quantitative Emphysema Assessment

## 1. Questions

| ID | Level | Question |
|---|---|---|
| **P1-RQ1** | Primary | What is the paired change in whole-lung LAA-950 when segmented airways and vessels are excluded (C minus A)? |
| **P1-RQ2** | Key secondary | How often, and in which direction, does a scan cross the 5 % research reference because of the region alone? |
| **P1-RQ3** | Secondary | Does exclusion change the sharp-minus-soft difference within the same acquisition? |
| **P1-RQ4** | Secondary | How does each method relate to independent visual assessment, and do differences between readers change the conclusion? |
| **P1-RQ5** | Exploratory | How do lobes, sides, upper and lower lung, and the single components contribute? |

No direction is assumed for P1-RQ1. For P1-RQ3 the pilot data suggest a small increase of the gap, not a benefit.

## 2. Measurement regions

Checked in the code on 2026-12-27: [methods.py](../../../src/lung_ct/parenchyma/methods.py) (last changed 2026-12-25), [engine 1.0.0](../../../src/lung_ct/qct/engine.py), [settings](../../../configs/qct_engine_v1.json). Engines 1.1.0 and 1.2.0 add outputs and checks; they keep these regions.

| Method | Measured region | Role |
|---|---|---|
| **A** | The five segmented lobes joined | Comparator **without** exclusion. Not a universal vendor definition |
| **C** | A minus airway lumen, airway wall, pulmonary arteries, pulmonary veins, trachea, aorta and heart, as segmented | Experimental region |
| **B** | A after one voxel is trimmed from its surface, minus the airway lumen grown by one voxel | Secondary |
| **D** | B minus the structures listed for C | Secondary |

- Trachea, aorta and heart never overlapped the lobes in the 33 pilot scans, so they had no effect there ([11](../../parenchyma/11_component_operations.md)).
- **B and D are secondary.** Trimming can remove real edge disease: paraseptal emphysema, bullae and scar. One voxel is also a different distance in each direction.
- No voxel is removed because of its density.
- No method removes *all* vessels and airways. Text and figures must say "segmented airways and vessels".
- If a mask is missing or failed, the scan is "not measurable" for that method. A missing mask is never read as "no airway there".
- No new edge method, mask change or engine change is part of this protocol.

## 3. Measurement

- **LAA-950 = 100 × (voxels at or below −950 HU) ÷ (all measured voxels)**, on the original density values.
- Strictly below −950 HU is reported as a sensitivity analysis. Earlier engine output used it as the main count, so the rule is named with every number.
- **5 % comparison:** 100 × n_low ≥ 5 × n_measured, with whole numbers, never with a rounded percentage. It describes a side of a reference line. It is not a diagnosis, and it was never validated for Method C. It applies to the whole lung only, never to a lobe or a drawn region.
- Kept for every scan and method: numerator, denominator, volumes, technical check, anatomical review, acquisition status. These three states stay separate.

## 4. Splitting the change into components

Each lung voxel is marked with every structure that covers it (artery, vein, airway lumen, ring around the lumen, wall, edge layer, other). Then:

1. **Alone:** each structure removed by itself from A.
2. **Average over all orders:** the contributions add up exactly to the total change, and overlaps are counted once. This was used in [60](../../parenchyma/60_criterion_5pct_results.md).
3. For each structure: volume removed, and how much of it was at or below −950 HU.

## 5. Why the number changes: the arithmetic

Let the lung in Method A have *N* voxels, of which *L* are at or below −950 HU. Exclusion removes *n* voxels, of which *l* are low.

$$C - A \;=\; \underbrace{\left[\frac{L}{N-n}-\frac{L}{N}\right]}_{\text{smaller denominator, never negative}} \;-\; \underbrace{\frac{l}{N-n}}_{\text{low voxels removed, lowers the value or leaves it unchanged}}$$

LAA-950 rises exactly when the removed tissue has a lower share of low voxels than the lung as a whole (*l/n < L/N*).

**Consequences for the design** (arithmetic, not results). Let *f = n/N* be the excluded share. In the pilot scans the median excluded volume was 315 mL, and vessels made up about 5–6 % of the lung.

| Method A value | Largest possible increase, f = 5 % | f = 6 % |
|---|---|---|
| 1 % | 0.05 points | 0.06 points |
| 5 % | 0.26 | 0.32 |
| 15 % | 0.79 | 0.96 |

1. The effect grows with the amount of emphysema. An average over all patients therefore depends on the mix of patients. The target mix must be fixed beforehand.
2. If no low voxel is removed, a scan can cross 5 % upward only from a narrow window: **from 4.75 % (f = 5 %) or 4.70 % (f = 6 %) up to 5 %**. Removing dark airway voxels makes the window narrower and allows downward crossings.
3. The useful question is how far the real change departs from the prediction *A ÷ (1 − f)*. A large departure points to low voxels inside the excluded masks: airway lumen, or emphysema removed by mistake.

## 6. Population

**Existing data are pilot data only.** The 33 + 5 scans and the 60/45 pairs are never pooled with, or described as, the new cohort. Cohorts A and C and the reserves are not used.

**New cohort, provisional: 120–200 patients, one scan each for the main question.** Illustration with 140:

| Method A, soft kernel | <1 % | 1 to <3 % | 3 to <5 % | 5 to <8 % | 8 to <15 % | ≥15 % |
|---|---:|---:|---:|---:|---:|---:|
| Patients | 20 | 20 | 30 | 30 | 20 | 20 |

- Strata include their lower limit. They are formed from **Method A only**. Methods C and D, model scores and disagreement play no part in the selection.
- Within a stratum, patients are drawn at random from a complete screening list.
- Reported: number screened, refused, unsuitable, eligible and drawn per stratum, and the sampling weight.
- **A crossing rate in this enriched sample is not a population rate.** Weighted results are given for the screened source, if the screening list allows it.
- **Design warning:** if values are spread evenly within 3 to <5 %, only about 4 of the 30 patients fall in the upward-crossing window. Consider splitting this stratum at 4 %, with most patients in 4 to <5 % and in 5 to <6 %. The final numbers follow the distribution found in the feasibility stage.

**Reconstruction pairs: 50–100 patients** with both images confirmed from **one acquisition**. Same patient or same day is not enough. Required: acquisition identifiers or acquisition time, the same slice geometry, and recorded kernel, thickness, scanner and dose.

**Possible 15-case institutional exercise.** If separately permitted, it tests workflow, header completeness, failures and reading time. It cannot give accuracy, specificity or prevalence. If all cases are known positives, it also needs negative and doubtful cases before any accuracy question. Even with 0 failures in 15, the true failure rate could be as high as 22 % (exact 95 % upper limit).

## 7. Suitability

| Item | Present provisional rule | Before a freeze |
|---|---|---|
| Kernel | Soft for the 5 % comparison | Faculty confirms the list |
| Slice thickness and spacing | 3 mm or less. **Engineering limit of this project.** The QIBA profile asks for 1.0 mm or less | Faculty decides; report results at 1 mm or less separately |
| Breath | Full inspiration, recorded | Faculty confirms |
| Contrast | None, recorded | Faculty confirms |
| Values above 4095 HU | Refused | Unchanged |
| Something not recorded | "Incomplete"; continuous value kept | Unchanged |

Continuous values are reported even when the 5 % comparison is not suitable.

## 8. Three separate validations

| | Question | Compared with | Can show | Cannot show |
|---|---|---|---|---|
| 1 | Is the calculation right? | Independent reader and software, **same image and same mask** | Equal counts and volumes | Correct anatomy |
| 2 | Are the masks right? | Manually reviewed or drawn lung edge, airway and vessels, in a subset with edge disease and scar | Mask errors and their effect on LAA-950 | Clinical meaning |
| 3 | Does it agree with physicians? | Two blinded readers and adjudication ([shared plan](../01_shared_reader_reference_plan.md)) | Agreement with visual assessment | A diagnosis |

Masks made by a teacher model are never an independent reference. For the manual subset, two people mark the same cases, so that human uncertainty is known. The 38 pending rows and 31 usability items are not evidence until they are done.

Lung function is a secondary clinical comparison, if approved and available. It is not the reference.

## 9. Blinding and order

Selection list → measurements locked → readers lock → adjudication locks → data joined. Details are in the [shared plan](../01_shared_reader_reference_plan.md) §4.

## 10. What would speak against our expectations

- The change follows the prediction *A ÷ (1 − f)* closely in all strata. Then exclusion is only a scale factor.
- The interval for C minus A lies completely inside the clinically unimportant range chosen by faculty.
- Mask review shows that airway or vessel masks contain emphysema in a relevant share of patients. Then Method C is not a valid region.

Each of these is a result and would be reported.
