# P02 protocol

> **DRAFT / PROPOSED — NOT FROZEN OR AUTHORIZED FOR EXECUTION**
> Version 0.1, 2026-12-27. Not registered. No model run, fitting or data access is authorized.

**Title:** Complementary Assessment of Emphysema Using 3D Vision-Language Models and Quantitative Chest CT

## 1. Questions

| ID | Level | Question |
|---|---|---|
| **P2-RQ1** | Primary | Does a prespecified combined QCT + 3D VLM model discriminate physician-assessed emphysema better than the strongest single comparator, chosen on development data only? |
| **P2-RQ2** | Secondary | Does the VLM score add evidence in patients with physician-positive disease and low LAA-950? |
| **P2-RQ3** | Secondary | Does QCT add evidence when the VLM score is low? |
| **P2-RQ4** | Secondary | How stable are scores **and** physician-referenced accuracy across reconstructions of one acquisition? |
| **P2-RQ5** | Exploratory | Regions, subtypes, grades, and review of discordant cases after locking |

**Statements this study may not make**
- that a method finds minimal emphysema because its score is stable;
- that the combination is better than a single method, before the locked test shows it;
- that any output is a diagnosis.

## 2. Comparators

| ID | Input | Role |
|---|---|---|
| **P2-E1** | Whole-lung LAA-950 | Baseline |
| **P2-E2** | Small fixed set of QCT measures | QCT model |
| **P2-E3** | CT-CLIP score | VLM |
| **P2-E4** | COLIPRI score | VLM, leading candidate; confirm shortly before the freeze |
| **P2-E5** | QCT + COLIPRI | **Leading combination** |
| **P2-E6** | QCT + CT-CLIP | Secondary combination |
| **P2-E7** | Regional QCT | Exploratory |
| **P2-E8** | E1–E6 on paired reconstructions | Robustness and accuracy |
| **P2-E9** | Blinded review of discordant cases | After locking |

**Not included:** MedGemma and NV-Reason-CT. In our probes their answers depended on the prompt, broke the requested format or contradicted themselves. No further generative experiment is planned.

**Missing comparator, to be decided:** a supervised network trained on visual grades ([novelty matrix](01_novelty_matrix.md)).

## 3. Frozen on development data, before the test

| Item | Proposal |
|---|---|
| QCT region | Method A as the main choice, because published values are closest to an unmodified or lightly cleaned lung; Method C as the sensitivity analysis. **This is decided now or by faculty, never from P01 test results** |
| QCT features (at most five) | LAA-950, Perc15, mean lung density, lung volume, upper minus lower LAA-950. LAA is transformed by log(1 + x) |
| VLM input | Published preprocessing of each model; one fixed rule for the input box; share of the lung covered is recorded |
| Prompts | One fixed positive and one fixed negative set per model, chosen on development data |
| VLM output | Difference between positive and negative similarity. **It is a raw score, not a probability** |
| Versions | Model weights, code, mask model, engine, settings |
| Failures | Unreadable, values above 4095 HU, box cuts off lung, failed mask: each has a fixed code |

## 4. Combined model

- Logistic regression with L2 penalty and few fixed features. No deep training, no fine-tuning.
- Fitted **only** on physician-labeled development patients.
- Scaling, transformation and penalty choice happen inside each training fold.
- **All images of a patient stay in one fold,** including reconstructions, duplicates and bootstrap copies. The earlier analysis failed at this point ([49](../../emphysema/49_cv_complementarity_audit.md)).
- The single methods get the same treatment, so that the comparison is fair.
- The strongest single method is chosen by its development AUROC with a fixed tie rule (simpler method wins if the difference is below 0.01). The choice is written down before the test.
- Development performance is reported as development performance, never as an independent result.

This fitting is a **future** experiment. It is not authorized.

## 5. Exposure audit

*From public papers and model cards; details and sources in [06b](../../emphysema/06b_model_capability_overlap_matrix.md), [26](../../emphysema/26_cohortC_exposure_audit.md), [27](../../emphysema/27_model_disposition.md).*

| Data | CT-CLIP | COLIPRI | Can it be an unseen test? |
|---|---|---|---|
| CT-RATE training part | Images and reports used for training | Images and reports used for training | **No** |
| CT-RATE validation part | Used by the authors to choose prompts and to report results | Published test set | **No.** Not used by *us* does not mean unseen |
| NLST | Not reported as used | **Images used for pretraining** | **No** for COLIPRI |
| RAD-ChestCT | Published external test | Published external test | Weak: results already known |
| COPDGene | Not reported | Not reported | **Unknown.** Ask the authors, state as unknown |
| New institutional CT | Not possible if never published | Not possible if never published | Best candidate |

Five things are audited separately for each candidate source: images in training, reports in training, use for tuning, use for prompt choice, use in a published test. **"Unknown" stays "unknown".**

**Licenses:** CT-CLIP is CC BY-NC-SA 4.0. COLIPRI is MIT with a research-only statement. Both must be read again before use. Nothing is downloaded now.

## 6. Population (provisional)

| Part | Patients | Purpose |
|---|---|---|
| Feasibility | 15–30 | Reading form, time, agreement between readers |
| Development | about 100–150, physician-labeled | Fitting, choice of the strongest single method |
| **Locked test** | about 200–300, independent and exposure-audited | P2-RQ1 to P2-RQ3 |
| Paired reconstructions | 50–100 confirmed pairs | P2-RQ4 |

- Illustration for the test: 80–100 physician-positive and as many negative patients. **This is probably too few to show a gain of 0.05** ([statistics](03_statistical_analysis_plan_DRAFT.md) §7).
- Patients are selected without knowledge of scores or test labels. Allowed for enrichment: clinical COPD status or existing grades of the data holder. Not allowed: LAA-950 or model scores, because both are under test.
- Development and test share no patient, and if possible no hospital.
- Reported: source, sampling, spectrum, scanner makers, refusals, missing data.

**Not used:** Cohorts A, B and C, the reserves, and the 278 development patients as a test.

## 7. Reference

Two blinded physicians and a third for disagreements, as in the [shared plan](../01_shared_reader_reference_plan.md). Readers see no QCT, model output, report or other reading. Model outputs are locked **before** they are joined with the reference. No language model takes part in adjudication.

## 8. Discordant cases (P2-E9)

After everything is locked, a blinded reader sees a mix of discordant and concordant cases and answers fixed questions: cyst, bulla, air trapping, motion, noise, missing lung, apical changes, edge disease. The results describe possible reasons. They change neither the reference nor any model.

## 9. What would speak against our expectations

- The interval for the gain excludes +0.05: a relevant gain is unlikely.
- QCT alone matches the VLM: no reason to use the VLM for this task.
- Scores are stable, but accuracy differs between reconstructions.

All of these would be reported.
