# Cohorts A, B and C (Phase 3 brief §8, 2026-12-21)

Exploratory research. No cohort here supports a clinical claim. Patient ids are CT-RATE validation patient numbers (public,
de-identified). Reader names are never written here.

## Cohort A — Exploratory physician characterization cohort

60 patients, 55 soft / 5 sharp kernel, enriched by report label and a quantitative proxy (`14_physician_cohort.md`,
run `runs/EM3_cohort_20261221_130429`). It is kept as approved. It cannot give prevalence, sensitivity, specificity or
predictive values.

### Exact prior exposure (counted from `cohort_manifest_NOT_FOR_READERS.csv`)

| Source | Patients | Report label + / − | What was already done with them |
|---|---|---|---|
| TR02 calib400 **fit half** | 33 | 14 / 19 | Downloaded; HU and orientation QC; NV-Reason-CT answers and COLIPRI scores for all conditions. **Their report labels were used to fit TR02 COLIPRI cut-offs, including the emphysema cut-off 0.9890.** TR02 found that no source may decide "present" for emphysema, so no emphysema rule came from that fit. |
| TR02 calib400 **confirm half** | 19 | 7 / 12 | Same model runs; labels used only to check the fit-half cut-offs (the confirm half is "used up" for TR02). |
| Local CT-RATE set (A1 pipeline) | 8 | 5 / 3 | A1 pipeline runs (checklist including the legacy 6 % rule), E21 CT-CLIP 85-case run, sets test20 / test20b / test20c. |
| Shown to a reader | 0 | — | No Cohort A patient has been on a reader page. |
| In the EM6 development set (278) | 0 | — | EM6 statistics, PX04 scores used for the audit and the EM5 work do not overlap Cohort A. |

PX04 (COLIPRI and CT-CLIP emphysema prompts) ran on the 480-scan list, which contains all 60 Cohort A patients; TR02 holds
NV-Reason-CT emphysema answers for the 52 calib400 patients. PX05 (LVLM prompts) ran only on the dev12 and reconstruction
scans. These outputs have been looked at in aggregate; no PX04 prompt or cut-off was chosen with Cohort A excluded. Consequence: **any model-versus-physician number on Cohort A is
exploratory and optimistic-biased for the 33 fit-half patients**; results should be shown separately for fit-half,
confirm-half and local patients.

## Cohort B — Reconstruction pairs

Patients with the same acquisition reconstructed with a sharp and a soft kernel. Phase 2 pairs: `16_reconstruction_pairs.md`.
Phase 3 robustness analysis, the new candidate list and the proposed additions: `20_reconstruction_robustness.md`
(run `runs/EM7_recon_robustness_20261221_163645`, `cohort_B_candidates.csv`). The candidate table was built from metadata
and the report label only; new candidates are not downloaded until the lead authorizes the fetch.

| Item | Value |
|---|---|
| Existing pairs | 15 patients, one sharp + one soft each (30 scans); overlap with Cohort A: none; shown to a reader: none |
| Report-positive among them | 3 of 15: **too few positives** for presence agreement; the EM7 candidate list has 204 eligible report-positive patients with pairs, each needing at least one authorized download |
| Repeated observations | each patient contributes two scans; every pair statistic is per patient (15 units), never per scan |
| Physician paired reading (§7.4) | blinded order prepared: `runs/EM9_recon_reading_list_20261221_170628` (EMB01–EMB30, seed 20261221, the two reconstructions of a patient ≥ 5 readings apart, median 11). Stage A = independent reading with pairing hidden; stage C = side by side, only after stage A is locked. Pages not built; a two-volume side-by-side page (stage C) is not implemented yet |
| Known limitation | reader recall: a reader may recognise the second reconstruction of a patient (same anatomy) even with the gap; stage A answers for the second-read reconstruction are not fully independent |
| Proposal | draw new pairs from development patients first (EM7), so the never-imaged pool stays for Cohort C |

## Cohort C — Future held-out cohort (proposal; not drawn, not touched)

### What is still untouched

Built from file lists and metadata `VolumeName` only, without reading any label, report or score
(`runs/test_logs/cohortC_pool_unimaged.json`):

| Step | Patients |
|---|---|
| CT-RATE validation patients | 1,304 |
| Image already downloaded, on disk, or on any fetch / selection list (local 116, calib400 400, PatchChestCT 161 list, follow-up 5, PX04 list) | 578 |
| **Never imaged or listed** | **726** |
| of these, one report passage used as a COLIPRI "native" prompt anchor in PT01 (set D) | 542 |
| never imaged and report text not used in PT01 | 184 |

Exposure that **cannot** be undone: the CT-RATE emphysema report label of almost every validation patient has been read
in aggregate tables (EM3 pool, PX04 lists, EM7 Cohort B candidate table, which lists the emphysema label for 1,188
patients). No threshold or prompt was tuned on the never-imaged patients, but the label distribution of the whole
validation set is known to the study team. The CT-RATE training set is not usable as held-out data, because CT-CLIP and
COLIPRI were trained on it.

### Sample size (prevalence 11.5 % as in EM6; Hanley–McNeil standard error)

| Positives | Negatives | Patients | 95 % CI half-width, AUROC 0.80 | 95 % CI half-width, sensitivity 0.80 |
|---|---|---|---|---|
| 21 | 162 | 183 | ±0.12 | ±0.17 |
| 40 | 308 | 348 | ±0.09 | ±0.12 |
| 60 | 462 | 522 | ±0.07 | ±0.10 |
| 80 | 616 | 696 | ±0.06 | ±0.09 |

For comparison, the EM6 paired difference COLIPRI − LAA-950 was +0.12 with a 95 % CI of 0.01–0.23 at 32 positives.

### Proposal (the lead decides)

1. Hold the 726 never-imaged patients out now: no download, no model run, no report reading beyond what is already done.
   Cohort B additions are taken from them only if the lead accepts the loss (each pair taken leaves the pool).
2. A held-out evaluation needs about **60 report-positive patients (≈ 520 patients at the natural prevalence)** for an AUROC
   CI of about ±0.07. The 184-patient clean subset gives only about ±0.12, so it is suitable for a check, not a test.
   Options: (a) use all 726 and report the PT01 report-text exposure (text, not image) as a limitation; (b) use 184 for a
   small check only; (c) an external dataset with a different source (none on disk; access needed).
3. Freeze the full analysis plan (scores, prompts, parser px05_reader_v3, checklist version, metrics) **before** any
   Cohort C image is downloaded. The final evaluation needs the lead's approval (Phase 3 brief: no final held-out
   evaluation now).
