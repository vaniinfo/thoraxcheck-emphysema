# P01 protocol

> **DRAFT / PROPOSED — NOT FROZEN OR AUTHORIZED FOR EXECUTION**
> Version 0.2, 2026-12-27 (S08, S09). Version 0.1 is in Git history (`f1c9c8d`). Not registered. No patient has been selected.

**Title:** Impact of Anatomical Exclusion and CT Reconstruction on Quantitative Emphysema Assessment

## 1. Questions

| ID | Level | Question |
|---|---|---|
| **P1-RQ1** | Primary | What is the mean paired change in whole-lung LAA-950 when segmented airways and vessels are excluded (C minus A)? |
| **P1-RQ1b** | Key supporting | How large is the change in the single patient, regardless of direction, and in how many patients does it exceed a clinically meaningful margin δ? |
| **P1-RQ2** | Key secondary | How often does a scan change sides of the 5 % research reference because of the region alone, and in which direction? |
| **P1-RQ3** | Secondary | Does exclusion change the sharp-minus-soft difference within one confirmed acquisition? |
| **P1-RQ4** | Secondary | How does each method relate to independent visual assessment? |
| **P1-RQ5** | Exploratory | How do lobes, sides and single components contribute? |
| **P1-RQ6** | Key supporting (new) | How much of the change comes from **mistakes in the masks**: lung wrongly removed, or airway and vessel wrongly kept? |

**Why P1-RQ1b.** A mean near zero can hide large changes in opposite directions. The signed mean stays primary. *For faculty, before the freeze:* the share of patients with a change above δ could become the primary outcome instead. It would replace the mean, not be added as a second primary outcome.

**Where the contribution lies.** Not in showing that a smaller denominator changes a percentage; that is arithmetic (section 5). It lies in human-reviewed segmentation errors, their effect on meaningful absolute changes, the relation to the reference, and confirmed reconstruction pairs.

## 2. Measurement regions

Checked in the code on 2026-12-27: [methods.py](../../../src/lung_ct/parenchyma/methods.py), [engine 1.0.0](../../../src/lung_ct/qct/engine.py), [settings](../../../configs/qct_engine_v1.json). Engines 1.1.0 and 1.2.0 keep these regions.

| Method | Measured region | Role |
|---|---|---|
| **A** | The five segmented lobes joined | Comparator **without** exclusion. Not a universal vendor definition |
| **C** | A minus airway lumen, airway wall, pulmonary arteries, pulmonary veins, trachea, aorta and heart, as segmented | Experimental region. **No edge trimming** |
| **B** | A after one voxel is trimmed from its surface, minus the airway lumen grown by one voxel | Secondary |
| **D** | B minus the structures listed for C | Secondary |

- B and D are not proposed as alternatives. Trimming can remove real edge disease: paraseptal emphysema, bullae and scar.
- No voxel is removed because of its density. No method removes *all* vessels and airways.
- No new method, mask or engine change is part of this protocol.

**Missing and empty masks**

| Situation | What engine 1.0.0 does today | Planned rule |
|---|---|---|
| Structure file missing | Method is "not measurable" | Same |
| Structure file present but **empty** | Counts as "nothing to remove"; **no warning** | Listed for human review; not eligible for Method C until a person confirms it |
| Older feasibility code ([methods.py](../../../src/lung_ct/parenchyma/methods.py)) | Skips a missing structure **without a message** | Not to be used for the study; engine only |

The planned rules are a protocol step by people. They are not a code change.

## 3. Measurement

- **LAA-950 = 100 × (voxels at or below −950 HU) ÷ (all measured voxels)**, on the original density values.
- **Side of the reference:** 100 × n_low ≥ 5 × n_measured, in whole numbers. The 5 % value is a descriptive reference for the whole lung. It is not a diagnosis and was never validated for Method C. It is not used for lobes or drawn regions.
- **A low LAA-950 does not prove a healthy lung.**
- **Counting rule.** "At or below" is primary. "Below" is a sensitivity analysis, with the 5 % reference unchanged. In the 33 pilot scans the rule alone changed LAA-950 by a median of 0.015 points (Method A). The median C minus A was −0.009 points ([60](../../parenchyma/60_criterion_5pct_results.md) §4, §6). **The rule can matter as much as the exclusion,** so it is stated with every number.
- Kept for every scan and method: numerator, denominator, volumes, technical check, anatomical review, acquisition state. These states stay separate.

## 4. Components

**The set of components depends on the comparison:**

| Comparison | Components | Edge layer |
|---|---|---|
| **C minus A** (this study) | Airway lumen as segmented, airway wall, arteries, veins; trachea, aorta and heart if they touch the lobes | **No** |
| D minus A (earlier report) | The same, plus the edge layer and the ring around the lumen | Yes |

The table in [60](../../parenchyma/60_criterion_5pct_results.md) §6 averages over all orders of removal for **D minus A**. Its component values are not a decomposition of C minus A and must not be quoted as such. A separate table for C minus A exists in [11](../../parenchyma/11_component_operations.md) §4 (exploratory, "below −950 HU").

For C minus A, two results are reported:
1. Each structure removed alone from A, with its volume and its low voxels.
2. The average over all orders of removal. The parts add up exactly, and voxels in overlapping masks count once.

In the pilot scans, vessel removal raised the value in 33 of 33 and lumen removal lowered it in 30 of 33. These are results for single components. They do not show a clinically meaningful difference.

## 5. Arithmetic

*This section is algebra. It is no finding, and it says nothing about anatomy. All examples are invented.*

Lung in Method A: *N* voxels, *L* of them low. Exclusion removes *n* voxels, *l* of them low. Valid when N > 0, 0 ≤ n < N, 0 ≤ l ≤ min(n, L) and L − l ≤ N − n.

A = 100 L ÷ N and C = 100 (L − l) ÷ (N − n), both in percent. The difference, in **percentage points**:

$$C-A=100\left[\frac{L}{N-n}-\frac{L}{N}\right]-\frac{100\,l}{N-n}$$

*(Correction: version 0.1 left out the factor 100.)* If n = 0, nothing changes.

**Prediction without low voxels.** With f = n ÷ N, removing only dense tissue gives C_pred = A ÷ (1 − f). Then

$$C-C_{\mathrm{pred}}=-\frac{100\,l}{N-n}$$

This is an **identity**. The residual is only another way to write the number of removed low voxels. Those voxels may be normal air in an airway, or lung removed by mistake. **Only a person looking at the anatomy can tell which.**

**Exact conditions for changing sides, in whole counts**

| Direction | Condition | Needs |
|---|---|---|
| Up (A below 5 %, C at or above) | N − n + 20 l ≤ 20 L < N | n > 20 l: less than 5 % of the removed voxels are low |
| Down (A at or above 5 %, C below) | N ≤ 20 L < N − n + 20 l | 20 l > n: more than 5 % of the removed voxels are low |

In percent, the limit lies at **A\* = 5 (1 − f) + 100 l ÷ N**. Up: A\* ≤ A < 5. Down: 5 ≤ A < A\*.

- With f = 5–6 % and no low voxels removed, A\* is 4.75–4.70 %. Low voxels move it upward.
- A\* reaches 5.3 % when low voxels worth 0.55–0.60 % of the lung are removed (f = 5–6 %).
- 5–6 % is the median share of the **vessels alone** in the pilot scans. All structures of Method C together remove more (median 315 mL against 247 mL). It is an illustration, **not an upper limit**. Each study scan uses its own f and l.
- A fixed interval around 5 % does not contain every possible change of side.

**Worked examples, N = 1,000,000 (invented)**

| L | n | l | A | C | C_pred | C − A | Change of side |
|---:|---:|---:|---:|---:|---:|---:|---|
| 48,000 | 55,000 | 0 | 4.800 | 5.079 | 5.079 | +0.279 | up |
| 48,000 | 55,000 | 3,000 | 4.800 | 4.762 | 5.079 | −0.038 | none |
| 50,100 | 55,000 | 3,000 | 5.010 | 4.984 | 5.302 | −0.026 | **down** |
| 50,100 | 55,000 | 0 | 5.010 | 5.302 | 5.302 | +0.292 | none |
| 10,000 | 55,000 | 1,500 | 1.000 | 0.899 | 1.058 | −0.101 | none |
| 48,000 | 0 | 0 | 4.800 | 4.800 | 4.800 | 0 | none |

By hand, row 2: +0.279 from the smaller denominator, −0.317 from the removed low voxels, together −0.038. The conditions were also checked against direct comparison in 200,000 random invented cases.

## 6. Population

**Earlier scans are pilot data only.** The 33 + 5 scans and the 60/45 pairs are never part of the new cohort. Cohorts A, B and C and the reserves are not used.

**Three separate groups:** screening list, feasibility group, final cohort. Feasibility patients do not enter the final cohort.

**Eligible for the primary analysis:** one scan per patient, soft kernel, suitable by the frozen rules, Method A measurable.

**Strata, by Method A only** (illustration, not frozen):

| Method A, % | <1 | 1–<3 | 3–<4 | **4–<4.7** | **4.7–<5** | **5–<5.3** | **5.3–<6** | 6–<10 | ≥10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Patients | 15 | 15 | 15 | 20 | 25 | 25 | 20 | 15 | 15 |

Total 165. The strata follow section 5: patients just below 5 % can move up, and patients just above can move down. The limits are adapted once, after feasibility, to the measured shares f and l ÷ N, and then frozen. Earlier illustrations (120–200 patients; 140 in six strata) are kept as history.

**Selection rules**
- Random within each stratum, from a complete list, **before** anyone sees C, D, a change, a model score or a reading.
- Counted: attempted, refused, unknown, unsuitable, eligible, drawn, and the drawing probability per stratum.
- If no complete list exists, fixed weights describe an **artificial target mix**. The text then makes no statement about prevalence or a source population.

**Screening is the bottleneck.** The narrow strata need many screened patients (hypothetical shares):

| Share of suitable patients in one narrow stratum | Suitable patients to measure for 25 in it |
|---|---:|
| 2 % | 1,250 |
| 1 % | 2,500 |
| 0.5 % | 5,000 |

If the source cannot supply this, the narrow strata are merged before the freeze, and P1-RQ2 becomes descriptive.

## 7. Reconstruction pairs (P1-RQ3)

- **One confirmed acquisition.** Proof: the same acquisition identifier or time and the same raw data source in the records. The same patient, day or series name is not enough.
- **Pure kernel comparison:** the same grid, thickness, spacing, dose and field of view. One common mask for both images as the control.
- **Mixed reconstruction:** a different thickness or grid. Reported as a separate group and never called a kernel effect. Including it does not break the rules, because it answers a different, broader question.
- Both images show the same lung at the same moment. A difference between them is a **measurement** difference, not biology.

The pilot results (+9.06 points in 60 pairs; +0.29 points in 45 of them) use different methods, counting rules and subsets, and unconfirmed acquisition. They are not one causal comparison.

## 8. Anatomical reference (P1-RQ6)

**Looking at an overlay is a check. It is not a quantitative reference.** The reference is a corrected or newly drawn mask.

| Element | Proposal |
|---|---|
| Reviewers | Two qualified people, independent, trained on separate cases; a third settles relevant differences |
| Core subset | Random within strata, for example 5–7 patients per stratum (about 45–60) |
| Challenging set | Chosen for edge emphysema, scar, bullae or overlapping masks. **Reported separately, never pooled** |
| Independence | At least part of the core is drawn from scratch. Corrected program masks tend to stay close to the program's result |
| Uncertain voxels | Own label. Results are given with uncertain voxels counted as lung and as not lung |
| Same person as interpretation reader | Only after the interpretation is locked |
| Dark voxels | A dark voxel alone does not tell lumen, bulla or emphysema. The reviewer decides from the anatomy |

**Measures**

| Measure | Meaning |
|---|---|
| False exclusion | True lung that the program removed: mL, share of lung, and low-density mL |
| Retained structures | Segmentable airway or vessel left in the lung: mL |
| Overlap and boundary | Dice, sensitivity, precision, mean surface distance and 95th percentile, per structure |
| Structure absent in the reference | No Dice value. The falsely marked volume is reported, with the count of such cases |
| **Effect on the result** | LAA-950 with the program mask minus LAA-950 with the reference mask, for A and for C |
| Human uncertainty | The same measures between the two reviewers |

**Workload (assumption: 2–4 hours per case and reviewer):** 60 cases need 240–480 hours. This may exceed the reading time of the whole study. The published segmentation study S35 mentions up to 40 hours for one detailed emphysema annotation. **The size of this subset is a main cost decision.** Drawing only selected slices is a possible reduction.

**How review results enter the analysis**

| State | Meaning | All-measurable analysis | Anatomy-reviewed analysis |
|---|---|---|---|
| Technically invalid | No valid number exists | Counted, not analyzed | Counted, not analyzed |
| Measurable, anatomy doubtful or failed | The number exists, the region is wrong | **Included** and flagged | Left out |
| Measurable, passed | – | Included | Included |
| Measurable, not reviewed | – | Included | Not part of this group |

The reviewed subset is not called representative of the whole cohort, except for the random core with its weights.

The existing 38 review rows and 31 usability items are still pending and are not evidence.

## 9. Suitability

| Item | Present provisional rule | Before a freeze |
|---|---|---|
| Kernel | Soft | Faculty confirms the list |
| Slice thickness and spacing | 3 mm or less. **Engineering limit of this project.** QIBA asks for 1.0 mm or less | Faculty decides |
| Breath, contrast | Full inspiration, no contrast, recorded | Faculty confirms |
| Values above 4095 HU | Refused | Unchanged |
| Something not recorded | "Incomplete"; the continuous value is kept | Unchanged |

## 10. Feasibility stage and go / no-go

Needs its own approval. The limits are fixed **before** it starts. Up to 15 institutional cases test the workflow only. Even 0 failures in 15 would allow a true failure rate of up to 22 % (exact 95 % limit).

| Question | Go | No-go or change |
|---|---|---|
| Masks usable? | Share with relevant errors below a limit set by faculty | Stop until better masks are approved |
| Patients near 5 %? | Narrow strata can be filled | Merge the strata; P1-RQ2 descriptive |
| Size of the change against δ? | Interval still allows a change of δ or more in some patients | Technical note |
| More than arithmetic? | Mask errors change LAA-950 by a relevant amount | Technical note, or a section of a validation paper |
| Confirmed pairs? | 50 or more | Drop or postpone P1-RQ3 |
| Readers and reference available? | Written commitment by role | Postpone |

## 11. Three separate validations

1. **Calculation:** independent decoder and program, same image, same mask. Shows equal counts only.
2. **Anatomy:** section 8.
3. **Clinical comparison:** two blinded readers and adjudication ([shared plan](../01_shared_reader_reference_plan.md)). Shows agreement with visual assessment, not a diagnosis.

Lung function is a secondary comparison, if approved and available.

## 12. What would speak against our expectations

- The interval for C minus A, and the upper end of the individual changes, stay below δ. Then exclusion does not matter in practice.
- Mask errors explain most of the residual. Then Method C is not a valid region.
- Changes of side occur in both directions at similar rates. Then exclusion adds uncertainty near 5 % without a systematic shift.

Each of these is a result and would be reported.
