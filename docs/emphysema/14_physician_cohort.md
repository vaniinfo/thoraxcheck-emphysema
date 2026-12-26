# Cohort A — Exploratory physician characterization cohort (EM3, 2026-12-21; proposed, not sent)

Label set by the Phase 3 brief (2026-12-21). Exposure detail and Cohorts B and C: `21_cohorts.md`.

**Run:** `runs/EM3_cohort_20261221_130429`. Pool measurement: `runs/EM3_cohort_pool_20261221_120948`. Script: `scripts/emphysema_cohort.py`. Seed: 20261221.

**This is an enriched exploratory cohort.** It cannot establish prevalence, population sensitivity or specificity, or
generalisable predictive values. No sample-size analysis was done, and it is not a powered validation cohort.

## 1. Files

| File | For | Contains |
|---|---|---|
| `cohort_manifest_NOT_FOR_READERS.csv` | study team only | de-identified patient id (CT-RATE patient number), scan id, reading id, report-derived label, quantitative proxy values, acquisition, stratum, selection reason, prior experiment exposure, physician annotation availability |
| `reading_list_blinded.csv` | page building | reading id EMR01–EMR60 → scan id only. No label, value or stratum. The page itself shows only the reading id |
| `reserve_model_error_enrichment.csv` | held back | 60 further unique patients (seeded random). Not for prompt development or tuning; kept for later model-error enrichment |
| `development_set.csv` | Phase 2 development | 278 patients. The only patients PX04 / PX05 may use for prompt choice |
| `excluded.csv`, `selection.json` | audit | every exclusion with its reason; the rule, cuts, pool sizes and composition |

## 2. Pool and exclusions

- **Pool:** 483 CT-RATE validation scans on disk with lobe masks and a QC record: calib400 (fast-mode masks, trachea as the airway) and local scans (full-mode masks, lung airways). 478 were measured; 5 failed QC (HU or laterality not established), listed, not dropped.
- **One scan per patient:** the local full-mode scan if there is one, otherwise a seeded random choice.
- **Exclusions:**

  | Reason | Patients |
  |---|---|
  | Readers already saw the patient's pages, which showed tool answers (RS01 and the 4 development cases): not blinded | 50 |
  | Used in this phase's model or densitometry experiments (EM1 pilot, EM4 reconstruction pairs, EM5): kept out so model outputs cannot inform the cohort | 15 |
  | case047 (kept excluded as approved) | excluded by rule |
  | QC failed | 5 scans |

- **No CT-CLIP, COLIPRI or LVLM output was read by the selection.**

## 3. Strata

- **How they were built:** sampling only, not clinical thresholds. Tertiles of the sampling proxy (whole-lung LAA-950) were taken within each report-label group of the eligible pool.

  | Group | Eligible patients | Tertile cuts |
  |---|---|---|
  | Report-positive | 67 | 0.28 % and 1.81 % |
  | Report-negative | 331 | 0.045 % and 0.285 % |

- **Draw:** seeded random, 12 from the top tertile and 12 from the bottom tertile of each label group, then 12 at random from the rest.

| Stratum | n | Proxy LAA-950 (min / median / max, %) |
|---|---|---|
| Report-positive, proxy high | 12 | 1.81 / 3.38 / 19.25 |
| Report-positive, proxy low (subtle or discordant) | 12 | 0.013 / 0.089 / 0.28 |
| Report-negative, proxy high (discordant) | 12 | 0.33 / 1.03 / 6.72 |
| Report-negative, proxy low | 12 | 0.007 / 0.026 / 0.045 |
| Random | 12 | 0.011 / 0.20 / 4.41 |

**Feasibility:** the 12 / 12 / 12 / 12 / 12 allocation was met. Report-positive patients are scarce (67 eligible), so
the report-positive strata used about a third of them each.

## 4. Composition and acquisition

- **Unique patients:** 60, with 60 scans; no duplicates. 26 report-positive and 34 report-negative (the random stratum added 2 positives).
- **Kernel:** 55 soft, 5 sharp. **Sharp kernels are under-represented**, because the calib400 fetch preferred soft reconstructions. A kernel-balanced reading would need extra sharp scans; that is a decision for the lead.
- **Slice thickness:** inferred 1.5 mm in 15 scans, unknown in 45 (no SliceThickness field in CT-RATE). No scan is known to meet the QIBA 1.0 mm criterion; this is a flag, not an exclusion.
- **Manufacturer:** Philips 40, Siemens 15, PNMS 5.
- **Flagged poor inflation:** 18 of 60 (lung volume < 3000 mL or median lung HU > −780, the checklist_v3_13 inflation check). Many calib400 values come from fast-mode masks; reported and stratified, not excluded.
- **Prior exposure:** 52 of 60 are calib400 patients (TR02: NV-Reason-CT and COLIPRI were run, and cut-offs for other conditions were fitted on the fit half). 8 are local patients with earlier A1 pipeline runs. No patient was shown to a reader.
- **Physician annotation:** none available for any cohort patient.

## 5. Caveats

1. **The proxy mixes two segmentation modes.** Fast-mode masks with trachea-only airway exclusion (calib400) are not interchangeable with full-mode values. The proxy is used only to sort into strata. The reported measurement for cohort scans will be the EM1 engine on full-mode masks, which needs a GPU segmentation run on the 52 calib400 scans.
2. **Report labels are text-derived.** "Report-negative, proxy high" scans are discordant by construction. They are not known false negatives.
3. **Which reference this cohort supports:** a blinded R1 reading of these 60 scans is the reference for Phase 2 accuracy claims. It still cannot support population estimates.
