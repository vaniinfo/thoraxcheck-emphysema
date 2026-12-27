# P02 protocol

> **DRAFT / PROPOSED — NOT FROZEN OR AUTHORIZED FOR EXECUTION**
> Version 0.2, 2026-12-27 (S10, S11). Version 0.1 is in Git history (`f1c9c8d`). Not registered. No model run, fitting or data access is authorized.

**Title:** Complementary Assessment of Emphysema Using 3D Vision-Language Models and Quantitative Chest CT

## 1. Questions

| ID | Level | Question |
|---|---|---|
| **P2-RQ1** | Primary | Does the prespecified combination of QCT and one 3D VLM discriminate physician-assessed emphysema better than the strongest **eligible single method**, both chosen on development data only? |
| **P2-RQ2** | Secondary | What does the VLM score show in patients with low LAA-950? |
| **P2-RQ3** | Secondary | What does QCT show in patients with a low VLM score? |
| **P2-RQ4** | Secondary | How stable are scores **and** physician-referenced accuracy across reconstructions of one acquisition? |
| **P2-RQ5** | Exploratory | Regions, subtypes, grades, and review of discordant cases after locking |

**Statements this study may not make**
- that a method finds minimal emphysema because its score is stable;
- that the combination is better, before the locked test shows it;
- **"best available model", or superiority over supervised emphysema tools,** unless such a tool was tested on the same patients;
- that any output is a diagnosis.

## 2. Methods compared

| ID | Input | Role |
|---|---|---|
| **P2-E1** | Whole-lung LAA-950 | Single method |
| **P2-E2** | Small fixed set of QCT measures | Single method |
| **P2-E3** | CT-CLIP score | Single method, VLM candidate |
| **P2-E4** | COLIPRI score | Single method, VLM candidate |
| **P2-E5** | QCT + COLIPRI | Combination |
| **P2-E6** | QCT + CT-CLIP | Combination |
| **P2-E7** | Regional QCT | Exploratory |
| **P2-E8** | E1–E6 on paired reconstructions | Stability and accuracy |
| **P2-E9** | Blinded review of discordant cases | After locking |
| **P2-E10** | Supervised emphysema model, for example S46 | **Conditional** single method |

**Conditions for P2-E10, all required:**
1. it can be applied to the same test patients;
2. the reference is independent of it;
3. frozen weights with a suitable license, or outputs from their owner;
4. a sufficient exposure audit;
5. its output is defined beforehand.

If one is missing, P2-E10 is left out. The paper then says: "compared with the tested single QCT and VLM methods only". Published numbers from other patients never replace it. Eligibility is decided before the development fitting.

**If no VLM is suitable:** a frozen image model without text output, or a validated QCT algorithm, could take its place. That would be a new protocol version and probably a new title.

**Not included:** MedGemma and NV-Reason-CT. Generative experiments stay postponed.

## 3. Choosing the primary comparison

*This corrects version 0.1, which named E5 as fixed and also spoke of a choice on development data.*

All choices use **development patients only** and cross-validation grouped by patient.

| Step | Rule |
|---|---|
| 1. VLM | COLIPRI or CT-CLIP: the higher AUROC. If they differ by less than 0.01: fewer failures. If still equal: COLIPRI |
| 2. **Combination F\*** | QCT + the chosen VLM: E5 or E6. No other combination can become primary |
| 3. **Single comparator S\*** | The highest AUROC among LAA-950 (E1), QCT model (E2), the chosen VLM, and E10 if eligible. Exactly equal: fewer failures, then the order E1, E2, VLM, E10 |
| 4. Lock | F\*, S\*, all versions and settings are written down and dated |
| 5. Test, once | **One primary comparison: F\* against S\*** |

- S\* takes the highest value without a tolerance, so that a weaker comparator is not chosen for convenience.
- The choice is uncertain in a small group. The share of bootstrap samples that choose each method is reported.
- **After the test nothing is replaced.** If another single method does better on the test, this is reported and the primary comparison stays.
- **Stop instead of replacing:** if F\* or S\* cannot be run on the test as frozen, the primary analysis is not done. A change needs a new version and new test patients.

## 4. Frozen on development data, before the test

| Item | Proposal |
|---|---|
| QCT region | Method A as the main choice, Method C as the sensitivity analysis. **Never chosen from P01 test results** |
| QCT features (at most five) | LAA-950, Perc15, mean lung density, lung volume, upper minus lower LAA-950. LAA is transformed by log(1 + x) |
| VLM input | Published preprocessing; one fixed rule for the input box |
| **Lung coverage** | Share of the lung mask inside the model input. A minimum is set on development data, before the test (number open) |
| Prompts | One positive and one negative set per model |
| VLM output | Difference between positive and negative similarity. **A raw score, not a probability** |
| Versions | Exact model file and revision, code, mask model, engine, settings |

**Combination**
- Logistic regression with L2 penalty and few fixed features. No deep training, no fine-tuning.
- Scaling, transformation and penalty are chosen inside each training fold.
- **All images of a patient stay in one fold,** including reconstructions, duplicates and bootstrap copies. The earlier analysis failed here ([49](../../emphysema/49_cv_complementarity_audit.md)).
- Development performance is never reported as an independent result.

This fitting is a **future** experiment and is not authorized.

## 5. Failures in the test

| Code | Situation | Primary analysis | Sensitivity |
|---|---|---|---|
| **T1** | CT invalid: unreadable, wrong geometry, values above 4095 HU, lung incomplete in the scan | No method gets a score. Counted | Bounds |
| **T2** | CT valid, lung mask missing or failed | No QCT score and no combination. The VLM score may exist, but the patient is not in the paired comparison | Bounds |
| **T3** | CT and mask valid, but the **model input** covers less of the lung than the minimum | VLM not evaluable, no combination | Bounds; also repeated with the raw score |
| **T3-flag** | Coverage incomplete, but above the minimum | **Kept and flagged** | Repeated without these patients |
| **T4** | Program stops or gives no number | No score for this method | Bounds |

- A lung cut off by the *model input* (T3) is not the same as a lung cut off in the *scan* (T1).
- A combination has no score if one of its parts has none. The missing part is not filled in.
- Without a valid lung mask, coverage cannot be calculated. The VLM score is then marked "coverage unknown" and is not treated as reliable.

## 6. Exposure audit

*From public papers and model cards; details in [06b](../../emphysema/06b_model_capability_overlap_matrix.md), [26](../../emphysema/26_cohortC_exposure_audit.md), [27](../../emphysema/27_model_disposition.md) and the [literature update](../04_literature_update_2026-12-27.md).*

| Data | CT-CLIP | COLIPRI | S46 model | As unseen test? |
|---|---|---|---|---|
| CT-RATE training part | Images and reports used | Images and reports used | Not reported | **No** |
| CT-RATE validation part | Prompt choice and published results | Published test | Not reported | **No** |
| NLST | Not reported | **Images used** | Not reported | **No** for COLIPRI |
| RAD-ChestCT | Published test | Published test | Not reported | Weak: results already known |
| COPDGene | Not reported: **unknown** | Not reported: **unknown** | **Used** | **No** for S46; unknown for the others |
| New institutional CT | Unknown until checked | Unknown until checked | Unknown until checked | **Candidate only,** after checks of origin, duplicates and earlier sharing |

*Correction:* version 0.1 said that exposure is "not possible if never published". That is wrong. Data can be shared or licensed without publication.

**Rules**
- The audit is made for the **exact model file**, not for the model name. Five points: images in training, reports in training, tuning, prompt choice, published test.
- States: *exposed*, *documented as not used*, *unknown*. **Unknown is not confirmed unseen.** Another hospital alone proves nothing.
- The primary test source needs documented, acceptable exposure. This is decided before the test.
- If a source is unknown for a method, it is not used for the primary claim. It can serve as a labeled secondary analysis. The words "external" and "unseen" are not used without this label.

**Licenses:** CT-CLIP is CC BY-NC-SA 4.0. COLIPRI is MIT with a research-only statement. The S46 repository is MIT; the terms of its training data are not verified. All must be read again before use.

## 7. Patients (illustration, no fixed size)

| Part | Patients | Purpose |
|---|---|---|
| Feasibility | 15–30 | Form, time, agreement |
| Development | about 100–150, physician-labeled | Fitting and choices |
| **Locked test** | Set after feasibility with a statistician. **150–250 or more positives** and as many negatives are realistic orders of size | P2-RQ1 to P2-RQ3 |
| Paired reconstructions | 50–100 confirmed pairs | P2-RQ4 |

- **Default: new, separate patients for development and test, if feasible from separate hospitals.** One designated scan per patient.
- **No patient of the P01 main cohort is used in P02,** and the reverse. P01 selects by LAA-950, which is under test here. Rules: [shared plan](../02_shared_validation_and_cohort_separation.md) §4.
- Selection does not use LAA-950 or model scores. Allowed for enrichment: clinical COPD status or existing grades of the data holder.
- **Enriched samples:** sensitivity, specificity and AUROC depend on the mix of mild and severe cases. Calibration and predictive values also depend on the share of patients with emphysema. They do not transfer to another population.

**Not used:** Cohorts A, B and C, the reserves, and the 278 development patients as a test.

## 8. Reference

Two blinded physicians and a third, as in the [shared plan](../01_shared_reader_reference_plan.md). Model outputs are locked **before** they are joined with the reference. No language model takes part in adjudication. "Cannot decide" (a result), "not read" (missing) and "image refused" (technical) are three separate states.

## 9. Discordant cases (P2-E9)

After everything is locked, a blinded reader sees a mix of discordant and concordant cases and answers fixed questions: cyst, bulla, air trapping, motion, noise, missing lung, apical changes, edge disease. The results describe possible reasons. They change neither the reference nor any model.

## 10. How results are read

Relevant gain = 0.05 in AUROC. **This is a placeholder;** faculty decides.

| 95 % interval of F\* minus S\* | Meaning |
|---|---|
| Lower limit above 0.05 | Relevant gain shown |
| Lower limit above 0, not above 0.05 | Gain shown, relevance open |
| Contains 0, **upper limit below 0.05** | No gain shown; a relevant gain is unlikely |
| Upper limit below 0 | Combination worse |
| Contains 0 and 0.05 | **Inconclusive** |

*Correction:* version 0.1 said that an interval that "excludes +0.05" speaks against a relevant gain. This holds only if the **upper** limit lies below 0.05. An interval completely above 0.05 also excludes it and means the opposite. If the lower limit is above 0 and the upper limit below 0.05, a gain exists and is smaller than the relevant size.

Also against our expectations: QCT alone matches the VLM; or scores are stable while accuracy differs between reconstructions. All would be reported.

## 11. When to narrow or postpone

- Another paper answers P2-RQ1; no strong comparator is accessible; or no independent reference is feasible.
- Options: postpone, or plan a small **descriptive** secondary analysis without a claim about added value. **This does not happen automatically.** It needs a review and a new version.
