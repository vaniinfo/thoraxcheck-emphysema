# The 15 extra report-positive scans (2026-12-21)

**Scope:** 16 CT-RATE validation scans whose report-derived label is emphysema-positive.
- **One scan is kept excluded:** QC found left/right not verified (inconsistent organ positions), so it was not run.
- **The other 15 scans come from 12 patients:** three patients contribute two reconstructions each.
- **The report label is not a confirmed positive.** No reader has seen these pages, and nothing was sent.

**Runs:**

| Item | Location |
|---|---|
| QC | `runs/P1_qc_verified_emph15_20261221_094933` |
| Pipeline steps 3–8 | `bash run_full_pipeline.sh ... emph15 M19 3 8`; logs in `runs/test_logs/pipeline_emph15/`. Step 1 skipped (masks existed); lung_nodules run for the 6 scans without them |
| A1 pages | `runs/test_logs/pages_emph15.txt` |
| NV-Reason-CT (pipeline) | `runs/P3_nvreason_15cases_20261221_131303`: 15/15 ok, 0 failures |
| Checklist v3_13 rescore | `runs/E19_nodule_rows_emph15/rescore_v3_13.json` (plus v3_11 from step 8) |
| Emphysema engine | `runs/EM1_quant_emph15_20261221_134734`: 15/15 measured, 0 failed |

## Results

| Scan | Kernel | EM1 LAA-950 % | Perc15 HU | EM1 limitations | Checklist v3_13 answer | NV-Reason-CT yes/no | NV-Reason-CT report mentions emphysema |
|---|---|---|---|---|---|---|---|
| *15 individual-scan row(s) withheld (D5)* |

"Floor" = values clipped at −1024 HU. This is a limitation, not padding (13).

## Observations (descriptive)

**Densitometry**
- Only 1 of 9 soft scans reaches the 6 % legacy limit. The other soft values are below 2 %.
- On these report-positive scans, soft LAA-950 is mostly in the range of report-negative scans. This matches EM5 and the EM3 tertile cuts (report-positive median about 1 %).
- The checklist answer is "present" for one scan only, and only through the legacy 6 % rule. Every other scan is "cannot tell".

**NV-Reason-CT**
- The yes/no question gives "present" on 9/15 scans; the model's free-text report mentions emphysema on 10/15.
- **Its two outputs disagree on 3 scans:**
  - one scan: yes/no present, model report silent;
  - both reconstructions of one patient: yes/no absent, model report mentions emphysema.
- Both reconstructions of a patient got the same answer in all 3 pairs.
- **The minimal case (EM5):** absent on the yes/no question, and no mention in the free report.

**Caution**
- The model was trained on CT-RATE training-split reports from the same hospital.
- The reference here is the report label, not a reading.
