# 26 Cohort C: exposure audit and freeze list (2026-12-21)

**Brief:** Phase 4 §10.
**Status:** audit only.
- No Cohort C image was downloaded and no model was run on Cohort C.
- No Cohort C label was inspected to choose anything.
- Cohort C is **not held out yet**. It becomes held out only when the lead approves the frozen evaluation protocol.
- Neither Cohort C nor any other CT-RATE subset is external validation for models already evaluated on CT-RATE.

**Run:** `runs/EM13_cohortC_exposure_20261221_192410`
- Files: `patients.csv` (one row per pool patient, with every file that mentions it) and `summary.json`.
- Script: `scripts/cohortC_exposure_audit.py`. The mention scan is `runs/test_logs/cohortC_discover.py`, which writes `cohortC_mentions_v2.json`.

**Method:**
- Every text file (.csv, .json, .jsonl, .md, .txt, .log, .tsv, .py) and every folder name under `runs/`, `docs/`, `configs/`, `scripts/`, `tests/`, `data/raw/ct_rate/`, `<datasets>/ct_rate` and `<datasets>/patchchestct` was searched for each pool patient id. That is 10,489 files; the three CT-RATE source tables are the dataset itself and are not counted.
- Every image file name (.nii, .nii.gz, .npz, .png) under `runs/`, `data/` and the two dataset folders was checked separately.
- Each file that mentions a pool patient was classified by what it holds.

## 1. Exposure by type

| Exposure type | 726 never-imaged pool | 184 candidate subset | What it is |
|---|---|---|---|
| Images | 0 | 0 | no image file of any pool patient anywhere on disk |
| Report text | 542 | 0 | PT01 set D: one Findings passage per patient, read programmatically and embedded as a COLIPRI "native" prompt anchor; set D was not adopted |
| Report-derived label | 667 written in a study file | 170 | EM7 Cohort B candidate table lists the CT-RATE emphysema label per patient. Its aggregate counts were printed (e.g. "204 eligible report-positive") and used to decide that Cohort B comes from development patients. No label of a pool patient was used to choose a prompt, threshold, parser or sample |
| Model predictions | 0 | 0 | — |
| Quantitative measurements | 0 | 0 | — |
| Patient-level metadata | 667 (EM7) / 667 (EM11) | 170 | CT-RATE acquisition metadata (kernel, spacing, scanner, date) in the EM7 and EM11 pair tables; EM11 lists them as excluded "Cohort C pool" |
| Aggregate statistics that shaped model or protocol choice | all | all | Outside this project: the CT-RATE validation split is COLIPRI's published test set, and the CT-CLIP authors chose their prompt on it. Inside this project: the EM7 counts above; the sample-size table uses the development prevalence (11.5 %), not Cohort C |
| Mentioned nowhere except the pool list | — | 14 | no study file other than the pool list names them |

**False matches, checked by hand and recorded in `patients.csv`:**
- Two old browser logs print a cut-off storage key (a cut-off form of the id of a reader-seen development patient).
- Unit tests use made-up ids with no data behind them.

## 2. What this means

- **The 184 are image-clean and report-text-clean, but not label-clean.** For 170 of them the report-derived emphysema label sits in a study table, and the label distribution of the whole validation set is known to the study team.
- No decision used an individual pool patient's label, but "absence of previously used report passages" does not establish complete independence.
- **Only 14 patients are mentioned nowhere.** That is too few for any evaluation.
- **External-to-project influence cannot be removed.** COLIPRI reported its results on this split, and CT-CLIP chose its prompt on it. Results on Cohort C will be comparable to, not independent of, published numbers.
- **Remaining never-imaged patients:** the other 542 of the pool are a secondary internal resource. Their exposure is additionally one report passage each (PT01).

## 3. Rules from now on (until the lead approves an evaluation protocol)

1. No image download, no model inference, no measurement on any pool patient.
2. No reading of pool patients' labels or reports, individually or in new aggregate tables.
3. The EM7 and EM11 tables are not re-opened for pool patients. They are kept unchanged for provenance.
4. Cohort B and every other sample keep excluding the pool (EM11 rule E4).

## 4. Freeze list: what must be fixed before any Cohort C evaluation (P2, planning)

| Item | Candidate to freeze | Status |
|---|---|---|
| Model versions | COLIPRI microsoft/colipri @ 892e42ec; CT-CLIP CT-CLIP_v2.pt; NV-Reason-CT (configs/nvreason_ct_v1.json revision) | identified; hashes to be listed in the protocol |
| Prompt templates | `configs/emphysema_clip_prompts_v1.json` ens_embed; PX05 prompt P2 (NV-Reason-CT presence) | identified |
| Preprocessing | the published code paths of each model (doc 20 §4.1) | identified |
| Parsers | px05_reader_v3; `lung_ct.emphysema.active.nvreason_presence` | frozen / new (needs review) |
| Quantitative measurements | `configs/emphysema_quant_v1.json` (EM1 engine); kernel stratification rule | identified |
| Fusion methodology | **not defined.** No fusion score exists; any fusion must be specified and fitted on development only, before Cohort C | open |
| Evaluation metrics | AUROC, PR-AUC, sensitivity / specificity at development-frozen thresholds, kernel strata | draft |
| Statistical analysis plan | primary endpoint, comparisons and multiplicity rule fixed in advance (see doc 19 §9: none so far) | open |
| Reference standard | report-derived label only, unless physician reading of Cohort C is approved | open; the lead decides |
| Cohort definition | 184 (clean of report text) vs 726 (includes PT01 text exposure) | the lead chose 184 as candidate; 726 − 184 = 542 secondary |

**Sample-size reminder (doc 21):** at 11.5 % prevalence, the 184 give about 21 report-positive patients, so the AUROC 95 % CI is about ±0.12. That is enough for a check, not for a comparison between methods.
