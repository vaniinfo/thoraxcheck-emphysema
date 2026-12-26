# 48 Cohort C resource estimates and reference-label verification

Phase 7. **Planning document; nothing was run, downloaded or opened for Cohort C.** Inputs are development run manifests, file sizes and timestamps. The only Cohort C input is the patient count (726) from `runs/test_logs/cohortC_pool_unimaged.json` (patient keys, no labels). Aggregates only.

## Part 1 — Resources for 726 patients, one scan each

### 1.1 Input measurements (development)

| Input | Value | Source |
|---|---|---|
| Download size per volume (CT-RATE `valid_fixed` `.nii.gz`) | mean 129.8 MB, median 125.6, p90 175.9, max 350.6; SD 60.8 (n = 453) | `fetch_records.jsonl` `source_bytes` of calib400, cohortB and em_followup (`<datasets>/ct_rate/`) |
| Converted volume written by the fetcher | mean 133.2 MB (the original is also kept in `hf_cache/`) | same, `bytes` |
| Voxels per volume (int16 on disk) | mean 110.3 M, max 284.2 M | same, `shape`; header dtype int16 checked on 30 calib400 volumes |
| Download throughput (includes the fetcher's HU conversion) | 29 GB/h (calib400: 47.5 GB, 400 files in 98 min) to 93 GB/h (cohortB: 10.3 GB in 6.6 min) | `hf_cache` blob timestamps, first to last file |
| TotalSegmentator `total` task, lobes + trachea (6 ROI) | mean 31.6 s, median 31.1, p90 38.4, max 54.5; 247/247 ok; wall time 2 h 10 min | `runs/P2_seg_247cases_20261222_000535` |
| `total` task, 9 ROI (adds heart, liver, aorta) + `lung_vessels` | 47.5 + 43.1 s mean (p90 61.8 + 54.3); 88/88 ok; wall time 2 h 14 min | `runs/P2_seg_88cases_20261221_192528` (similar: 11-case and 36-case runs) |
| Segmentation peak GPU memory (allocated by torch) | `total` up to 2.4 GB; `lung_vessels` up to 5.9 GB | the same manifests |
| Segmentation output per case | 6 ROI: 3.4 MB; 9 ROI + `lung_vessels`: 6.8 + 3.2 MB | `data/derived/<case>/segmentation` sizes |
| COLIPRI encode, original preprocessing | 2.48 s per scan (EM24 arm A, 277 ok); wall 2.8 s (TR02, 395 scans in 18.3 min); 7.3 s (46-scan run, model load included) | `runs/EM24_D3_20261222_022621/encode_colipri.json`; `runs/TR02_colipri_calib400_20261127_051541`; `runs/PX04_colipri_emphysema_20261221_220345` |
| COLIPRI peak GPU memory | 1.85 GB | `runs/P3_colipri_15cases_20261221_122200`; `PX04_colipri.log` |
| CT-CLIP encode | 1.42 s per scan (EM24 arm A); wall 2.63 s (PX04, 480 scans in 21 min); 3.8 s (46 scans) | `encode_ctclip.json`; `runs/PX04_ctclip_emphysema_20261221_124916`, `…_220935` |
| CT-CLIP peak GPU memory | 3.98 GB | PX04 CT-CLIP manifests |
| QCT (EM1 engine), CPU | soft-kernel runs: 36 s per scan (n 15 + 11); reconstruction pairs, incl. sharp/1024²: 86 s (n 30), max 187 s; peak Python heap 7.7 GB | `runs/EM1_quant_*` `scans/*.json` (`timing_s`, `peak_python_heap_mb`) |
| EM1 overlay output | 2.1 MB per scan | `runs/EM1_quant_emph15_20261221_134734/overlays` |
| Coverage computation (CPU) | 247 scans in 15 min (3.6 s per scan) | `runs/EM21_coverage_audit_20261222_021611` (directory and output timestamps) |

**Missing inputs:** (a) peak system RAM of TotalSegmentator and CT-CLIP was never recorded; (b) future download throughput is unknown; (c) HU/laterality QC has no separate timing (HU is checked inside the fetch; laterality uses the segmentation's heart and liver masks); (d) the Cohort C kernel/matrix mix is unknown: a random draw over all volumes may include more sharp or 1024² reconstructions than calib400, which preferred soft ones. The conservative case covers (b) and (d) with explicit factors.

### 1.2 A segmentation scope decision is needed first

The stage list given for Phase 7 skips `lung_vessels`, as the 247-scan coverage run did. The EM1 engine that the protocol freezes needs more than that:
- **airway exclusion** from `lung_vessels/lung_airways`. Without it, `densitometry.measure` falls back silently to the eroded lung without the airway step (`airway_mask: false`);
- **noise** from `total/aorta`. Without it, noise is recorded as "aorta mask missing";
- **laterality** QC (exclusion rule 3) from the heart and liver masks.

So two profiles are costed:
- **S1** = 6 ROI only, as stated in the stage list. This would be a deviation from the frozen EM1 definition.
- **S2** = 9 ROI + `lung_vessels`. This matches EM1 as developed. **Recommended.**

Neither profile reproduces the development LAA-950 of EM6, which was a fast-mode proxy with trachea-only airway exclusion (docs 19, 49).

### 1.3 Estimates

Assumptions:
- **Optimistic:** median file size; cohortB throughput; fastest observed per-scan times.
- **Expected:** mean file size; calib400 throughput; wall time per scan from the largest comparable run; QCT time = weighted mean of the soft and pair runs (69.6 s).
- **Conservative:** upper 95 % bound of the mean size ×1.10 for kernel/matrix mix; half the calib400 throughput; p90 segmentation times ×1.10 for reruns; the slowest observed encode rate; QCT 86 s ×1.10; coverage ×2.

| Item | Optimistic | Expected | Conservative |
|---|---|---|---|
| Download volume | 91 GB | **94 GB** | 108 GB |
| Stored, as the fetcher keeps them (`hf_cache` original + converted copy) | 185 GB | **191 GB** | 219 GB |
| Converted volumes only (if `hf_cache` is deleted after hash check) | 94 GB | 97 GB | 111 GB |
| Uncompressed equivalent (int16; never written to disk) | 160 GB | 160 GB | ~176 GB |
| Segmentation outputs (S1 / S2) | 2.5 / 7.2 GB | 2.5 / 7.2 GB | 5 / 15 GB |
| EM1 overlays + JSON | 1.5 GB | 1.6 GB | 3 GB |
| Embeddings, scores, analysis | < 0.1 GB | < 0.1 GB | < 0.1 GB |
| Download time | 1.0 h | 3.3 h | 7.5 h |
| Segmentation GPU, S1 | 6.3 h | 6.4 h | 8.5 h |
| Segmentation GPU, **S2** | 16.3 h | **18.3 h** | 25.8 h |
| COLIPRI GPU | 0.5 h | **0.6 h** | 1.5 h |
| CT-CLIP GPU | 0.3 h | **0.5 h** | 0.8 h |
| QCT (EM1, CPU, one process) | 7.3 h | **14.0 h** | 19.1 h |
| Coverage computation (CPU) | 0.7 h | 0.7 h | 1.5 h |
| Analysis | 0.1 h | 0.3 h | 0.5 h |
| **GPU hours, S2 (S1)** | 17.1 (7.1) | **19.4 (7.5)** | 28.0 (10.8) |
| **Total, strictly serial, S2 (S1)** | 26 h (16 h) | **38 h (26 h)** | 57 h (39 h) |

- Running the CPU stages (QCT, coverage) alongside the GPU stages would cut up to 15 h (expected case). Doc 45 §12 serialises GPU stages only.
- **Peak GPU memory:** 5.9 GB allocated by torch (`lung_vessels`); 2.4 GB (`total`); 4.0 GB (CT-CLIP); 1.9 GB (COLIPRI). Allowing for CUDA context and reserved memory, < 8 GB of the 24 GB. Stages run serially.
- **Peak system RAM:** EM1 7.7 GB Python heap, measured. Segmentation and CT-CLIP were not measured. A derived bound: the largest volume is 0.57 GB as int16 and 1.14 GB as float32, so a few working copies plus the nnU-Net workers stay well under 32 GB. No out-of-memory event occurred in the 247-, 88- and 36-scan runs on the 128 GB machine. The BLAS thread cap in `segment_totalseg.py` must stay in place.
- **Free disk (checked 2026-12-22, `df -h /d`):** D: 6.0 TB free of 7.3 TB. Requirement: about 250 GB conservative (219 + 15 + 3 GB plus a 10 % margin). Plan for **≥ 300 GB free on D:**.
- **C: (system TEMP): 65 GB free (94 % used).** TotalSegmentator writes intermediate files to the system temp directory, and `TMP`/`TEMP` currently point to C:. Set `TMP`/`TEMP` to a folder on D: for the run.

### 1.4 Failure recovery and resumability (current code)

| Stage / script | Per-case record | Skips completed cases? | Note for Cohort C |
|---|---|---|---|
| Fetch, `scripts/ctrate_fetch.py` | `fetch_records.jsonl`; QC run | Partly: the Hugging Face cache does not re-download finished blobs; conversion is redone | **Writes per-scan report text and labels into `cases.json` at fetch time.** That breaks the label-join separation of protocol §10. A label-free fetch mode (volume name, hash, geometry only) is required. |
| Segmentation, `scripts/segment_totalseg.py` | `data/derived/<case>/segmentation/seg_manifest.json` after each case | **No.** It reruns every eligible case and deletes earlier outputs first. `run_manifest.json` is written only at the end. | To resume, give it a QC list that holds only the unfinished cases, or add a skip for a valid `seg_manifest.json` with matching CT hash |
| COLIPRI, `scripts/emphysema_clip_scores.py colipri` | none per case; npz at the end | Yes, at run level: `--embeddings <npz> --encode-missing` reuses stored embeddings | A crash loses only the current run (≤ 1.5 h) |
| CT-CLIP, same script, `ctclip` | per-case seconds and GPU memory in the manifest, written at the end | No | A rerun costs ≤ 0.8 h |
| QCT, `scripts/emphysema_quant.py` | `scans/<case>.json` per scan, as each finishes | **No.** Each call makes a new run directory. | **It reads `valid_predicted_labels.csv` and reader exports and copies the label into every per-scan record** (`reference_context_not_used_in_calculation`). For Cohort C this must be switched off before freeze (blinding). |
| Coverage, `scripts/emphysema_coverage_audit.py` | whole-run outputs | No | 0.7–1.5 h; rerun the whole stage |

Recommendation: before freeze, add (1) a label-free fetch mode, (2) skip-if-complete with hash check in segmentation and QCT, (3) a switch that stops EM1 reading labels; test on development cases. No code was changed here.

## Part 2 — Reference-label verification (documentation and development artifacts only)

### 2.1 Source

| Item | Recorded value | Where |
|---|---|---|
| Dataset | CT-RATE, Hugging Face `ibrahimhamamci/CT-RATE`, validation split, volumes from `dataset/valid_fixed` | `<datasets>/ct_rate/*/PROVENANCE.md` |
| Label file | `dataset/multi_abnormality_labels/valid_predicted_labels.csv`, column `Emphysema`, keyed by `VolumeName` | `scripts/ctrate_fetch.py`, `scripts/emphysema_quant.py` (`ctrate_tables`); doc 00 §3; doc 37 §1 |
| Revision of the label file | local snapshot `546640db…` (git blob `1f653aae…`, by file name only; not opened) | `data/raw/ct_rate/hf_cache`; `02b_model_dataset_register.csv` row D01 |
| Revision used for the volumes | snapshot `7d13bc33…` (calib400, cohortB, em_followup) | `hf_cache/…/snapshots/` |
| Licence | CC BY-NC-SA 4.0; gated | PROVENANCE files |

Two snapshot revisions exist locally. At freeze, pin **one** revision for volumes and labels. Record the label file's hash and whether it differs between the two revisions; the file listing is enough for that check, and the content need not be read.

### 2.2 How the labels were generated (as documented)

- The dataset authors' RadBERT-RoBERTa text classifier, fine-tuned on 1,000 manually labelled reports and applied to each report (doc 37 §1; doc 06 dataset table).
- Text-derived, not image annotations. No subtype or extent. "0" means "not mentioned", not "absent" (doc 03 table; doc 07 R0).
- Same hospital and same pipeline as development, so Cohort C is an internal test (doc 37 §1; doc 45 §2).

### 2.3 Patient-to-volume linkage

- Volume name `valid_<patient>_<letter>_<n>`: `<letter>` = acquisition, `<n>` = reconstruction. Labels are **per volume**; the patient key is the `valid_<patient>` prefix (doc 47 §3).
- **Development handling (EM3, `scripts/emphysema_cohort.py`):**
  - one scan per patient: the local full-mode scan first, otherwise a seeded random choice;
  - the patient flag `report_label_conflict_across_scans` is set when the patient's scans in the measured pool carry different labels;
  - the label of the chosen scan is used.
- The airway pilot code (`src/lung_ct/airway/cohort.py::patient_labels`) instead **excluded** conflicting patients.

### 2.4 Conflict counts (aggregates, development only)

| Data | Scans | Patients | Patients with ≥ 2 scans | Conflicting emphysema labels |
|---|---|---|---|---|
| EM3 measured pool (`runs/EM3_cohort_pool_…/pool_measurements.csv`) | 483 | 468 | 15 | **0** |
| EM3 development set / Cohort A / reserve (`report_label_conflict_across_scans`) | 278 / 60 / 60 | same | — | **0 / 0 / 0** |
| All development scans on disk (`cases.json` of data/raw, calib400, cohortB, em_followup; overlap with the Cohort C pool checked to be empty) | 532 | 470 | 61 (123 scans; 60 of them reconstructions of one acquisition, 1 with two acquisitions); 13 report-positive | **0** |
| Whole validation split, as already recorded in doc 00 §3 (not recomputed) | 3,039 | 1,304 | — | **40 patients** (3.1 %) |

**Interpretation (hypothesis):**
- The development data hold almost only reconstruction pairs of one acquisition. These show no conflict, which fits one shared report per acquisition.
- The 40 conflicts in the whole split probably sit in patients with more than one acquisition. The development data cannot test this (only 1 such patient).
- At the whole-split rate, about 20–25 of 726 patients could have conflicting labels (projection from an existing aggregate, not a measurement).

### 2.5 Handling missing or conflicting labels — options

| Option | Label-independent before unblinding? | Effect |
|---|---|---|
| **A. Drawn-scan label** (the volume chosen by the seeded draw before download) | Yes | Matches development (EM3). The model sees the same volume the label describes. **Recommended as primary.** |
| B. Patient-level "any positive" | No | Can attach another acquisition's label to an image that does not show it |
| C. Exclude conflicting patients | No | Removes ambiguous cases; likely optimistic. **Sensitivity analysis only.** |
| D. Majority vote | No | Undefined for two volumes |

**Recommendation** (consistent with doc 47 §3):
1. **Primary:** option A.
2. **Missing or non-0/1 label on the drawn volume:** exclude from label-dependent analyses, count and report; no imputation and no substitution from another volume.
3. **After unblinding:** the label-join stage reads the other volumes' labels only to report the **number** of conflicting patients (split by same vs different acquisition), then runs the prespecified sensitivity analysis that excludes them (option C).
4. **Duplicate rows for one volume:** use one row if they are identical; otherwise treat the label as missing.
