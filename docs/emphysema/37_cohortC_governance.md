# 37 Cohort C governance: exposure assessment and draft evaluation protocol

Phase 5 brief §13.
- **Name:** the 184 patients are a **candidate internal evaluation reserve**. They are not an untouched held-out set.
- **Access:** nothing in Cohort C was downloaded, segmented, run through a model or used for any threshold in Phase 5.
- **Status:** this document is a proposal. The final evaluation is **not started** and needs the lead's approval.

Sources:
- `docs/emphysema/21_cohorts.md` (definition);
- `runs/EM13_cohortC_exposure_20261221_192410/` (per-patient exposure audit, `scripts/cohortC_exposure_audit.py`);
- `docs/prompt_tests/PT01_colipri_prompts_RESULT.md`;
- `docs/emphysema/06_model_selection.md`.

## 1. How the recorded labels were generated

- The CT-RATE emphysema labels are **text-derived**. The dataset authors produced them with a RadBERT-RoBERTa classifier, fine-tuned on 1,000 manually labelled reports and applied to the report text (`valid_predicted_labels.csv`).
- They are not image annotations. They have no subtype or extent. "Not mentioned" is not "absent", and report-negative is not disease-free.
- They are the same type of label as in the development set, from the same hospital and the same pipeline. A Cohort C result would therefore be an **internal** test (same source), not an external one.

## 2. Exposure assessment (EM13 counts)

| Item | Patients |
|---|---|
| Cohort C pool (CT-RATE validation patients never imaged or listed) | 726 |
| Candidate reserve: never imaged, report text not used in PT01 | 184 |
| Pool patients with an image on disk / any model prediction / any measurement | **0 / 0 / 0** |
| Pool patients whose report text was read programmatically (PT01 set D prompt anchors) | 542 |
| Pool patients whose report label appears in a study file (aggregate tables) | 667 |
| Of the 184: label appears in a study file | 170 |
| Of the 184: no mention beyond the pool membership list | 14 |

## 3. Did labels influence sampling, model, prompt, threshold or other decisions?

| Decision | Influence of Cohort C labels or text | Evidence |
|---|---|---|
| Sampling (Cohort B, pilot, development) | **Indirect.** Aggregate label counts in the EM7 candidate table supported the decision to draw Cohort B from development patients and keep the never-imaged pool aside. No Cohort C patient was sampled. | EM13 `aggregate_influence`; doc 21 |
| Model selection | None within the project. **Outside the project:** the CT-RATE validation split is COLIPRI's published test set, and the CT-CLIP authors used it for prompt choice. | doc 06; EM13 |
| Prompt selection | **No change.** PT01 set D used report passages of 542 pool patients as text prompts. Set D was not adopted; set A stayed. The 184 exclude those 542. | PT01 RESULT "Decision" |
| Thresholds | None. The TR02 cut-off was fitted on the calib400 fit half (imaged patients, not in the pool). No PX04 or D3 threshold exists or was tuned. | doc 21; doc 35 |
| Parser (NV-Reason-CT px05_reader_v3) | None: built on imaged development scans. | EM13 |
| Other decisions | The study team knows the label distribution of the whole validation split (prevalence around 11–12 %). This cannot be undone. | doc 21 |

**Conclusion (assessment):**
- Within the project, no image, prediction, measurement, prompt choice or threshold came from Cohort C patients.
  *(Wording clarified 2026-12-22, Phase 7 review: the supported statement is "No documented use of individual Cohort C labels for model or threshold selection was identified in the exposure audit"; see doc 47 §2.)*
- The remaining exposure is:
  - (a) aggregate knowledge of the label distribution;
  - (b) report-text reading for 542 pool patients, which the 184 avoid;
  - (c) external exposure of the validation split through the model developers.
- **(c) means the CT-RATE validation split is not unseen** by COLIPRI or CT-CLIP development choices. Any Cohort C result is an internal, partly exposed evaluation and must be described as such.

## 4. Draft evaluation protocol (proposal; to be frozen before any Cohort C image is downloaded)

1. **Population:** the 184, or all 726 with the PT01 text exposure reported (the lead decides; doc 21 §Proposal).
   - Expected positives are about 21 for the 184 (AUROC CI about ±0.12) and about 84 for the 726.
   - The 184 support a check, not a test.
2. **Frozen before download:**
   - model revisions;
   - the prompt config (`configs/emphysema_clip_prompts_v1.json`, PX04 ens_embed);
   - the TR02 cut-off 0.9890375;
   - the NV-Reason-CT parser px05_reader_v3 (presence only; severity excluded);
   - the preprocessing (original A plus coverage flags, D1);
   - QC and exclusion rules (HU, laterality, geometry, coverage), all label-independent;
   - metrics;
   - the analysis code, by hash.
3. **Metrics:**
   - report-label AUROC per method, with bootstrap CI;
   - sensitivity and specificity at the frozen TR02 cut-off only;
   - LAA-950 as a quantitative comparator.
   - No method ranking claim beyond CIs, and no superiority claim.
   - Consistency, accuracy and usefulness are kept separate.
4. **Procedure:**
   - download (only after approval);
   - QC;
   - segmentation;
   - one scripted run;
   - no re-runs after labels are joined, except documented failures.
   - Labels are joined only after all model outputs are written and hashed.
5. **Reporting:**
   - every exclusion and failure;
   - the exposure statement of §3;
   - "internal, partly exposed evaluation; report-derived labels".

## 5. Not done

- No Cohort C download, inference, segmentation or optimisation.
- The protocol is not frozen.
- The final evaluation is not started.
