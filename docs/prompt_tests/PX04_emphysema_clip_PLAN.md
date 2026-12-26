# PX04: CT-CLIP and COLIPRI - zero-shot emphysema prompts - PLAN (frozen 2026-12-21, before any score was computed)

1. **Question:** do paired emphysema prompts, covering presence, centrilobular, paraseptal, panlobular, bullous, and upper- and lower-lobe predominance, rank development scans in line with the report-derived references? Which prompt form is primary?
   **Decision it informs:** the frozen prompt form used later on the physician-review cohort (EM3) and the reconstruction pairs (EM4).
2. **Models:**
   - COLIPRI microsoft/colipri @ 892e42ec (configs/colipri_ct_v1.json). Image embeddings are reused from runs/TR02_colipri_calib400_20261127_051541 and runs/PT01_colipri_prompts_20261126_073924 (same revision; the script refuses others). Missing scans are encoded with the same bf16 path.
   - CT-CLIP base, CT-CLIP_v2.pt, published preprocessing (scripts/run_ctclip.py). The latent-product score is checked against the published two-prompt call on every scan; any difference above 0.001 fails the scan.
   - No sampling and no threshold.
3. **Scans:** the DEVELOPMENT patients of the EM3 cohort run (development_set.csv, one scan per patient). Not used: the 60-patient physician cohort and the 60-patient RESERVE.
   - Earlier use: development. Most are calib400 patients: TR02 ran COLIPRI and NV-Reason-CT on them, and the fit half was used to fit cut-offs for other conditions.
4. **Reference:**
   - Presence: the CT-RATE report-derived label.
   - Subtypes and predominance: mentions in sentences of the report Findings and Impression that contain "emphysem" (regex in the script).
   - Known limits: labels come from report text, not images, and subtype mentions are sparse. Development reports have about 2 centrilobular, 6 paraseptal and 6 bullous mentions, so most subtype targets will fall below 10 positives.
5. **Prompt sets:** configs/emphysema_clip_prompts_v1.json (sha256 ddf050ef6ac77495…).
   - Per target, 3–5 paired sentences.
   - ens_embed (primary, fixed in advance) and ens_mean.
   - No example text from reports.
6. **Main measure:** AUROC per target and prompt, scan level with one scan per patient.
   - Interval: patient bootstrap, 2000 resamples, seed 20261221.
   - At least 10 positive patients are needed to interpret a target.
7. **Rule for "better":** an individual pair or ens_mean replaces ens_embed only if its patient-bootstrap AUROC difference has a 95 % interval entirely above 0. Targets with fewer than 10 positives keep ens_embed and are reported descriptively.
8. **Run commands:**
   - COLIPRI: `environments/colipri/Scripts/python.exe scripts/emphysema_clip_scores.py colipri --embeddings runs/TR02_colipri_calib400_20261127_051541/image_embeddings.npz runs/PT01_colipri_prompts_20261126_073924/image_embeddings.npz --encode-missing <scans>`
   - CT-CLIP: `environments/ct_clip/Scripts/python.exe scripts/emphysema_clip_scores.py ctclip --case-file <list>`
   - Analysis: `.venv/Scripts/python.exe scripts/emphysema_clip_scores.py analyse --scores <run>/scores_long.csv --dev <EM3>/development_set.csv`
   - Output: runs/PX04_*.
9. **Result file:** docs/prompt_tests/PX04_emphysema_clip_RESULT.md
10. **What this test may claim:** ranking agreement with report-derived labels on development scans. The scores are uncalibrated and are not probabilities.
    **What it may not claim:** diagnostic accuracy; agreement with physicians; subtype or distribution ability with fewer than 10 positives; external validity (CT-RATE validation scans are an internal, already-published test split for all of these models; docs/emphysema/06b).
11. **Confirmation planned:** yes, on the physician-review cohort after physician grading, with the prompt form frozen here.

Changes after freezing: none
