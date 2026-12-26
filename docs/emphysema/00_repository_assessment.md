# Emphysema extension: repository assessment (Phase 0)

Date: 2026-12-21. Scope: what the repository already has for emphysema work, what can be reused, what is missing, and the
risks. Research use only; nothing here is a diagnosis or a clinical claim.

Companion documents: `01_literature_review.md` and `02_evidence_register.csv` (clinical and quantitative literature),
`06_model_selection.md` and `02b_model_dataset_register.csv` (models and datasets), `05_quantitative_measurements.md`
(Phase 1 definitions), `11_implementation_status.md` (progress).

## 1. Summary

- A quantitative baseline already exists: LAA-950 on the whole lung and per lobe (evidence rows E31 / E32), cluster
  counts (E33), Perc15 and LAA-950 per lobe (`src/lung_ct/agent/lobe_density.py`, run E20 on 46 scans), noise (E69),
  breath-in check (E95 / E96), contrast check (E70), and an LAA-950 outline in viewer v8.
- Two contrastive 3D models are installed and have been run: CT-CLIP (pilot E21, frozen, not adopted) and COLIPRI (used
  as the "classifier" score). Three generative or answer-producing models are installed: NV-Reason-CT (3D), MedGemma 1.5 4B
  (multi-slice 2D), plus Hulu-Med / Qwen / HoloCT runners. CT-CHAT is not installed.
- Missing: LAA-910, threshold sweep, absolute LAV per region, right / left and upper / lower groups, a per-scan
  suitability status, spatial / subpleural / morphology features, subtype prompts, structured emphysema LVLM output,
  claim-level evidence assessment, and a physician emphysema form.
- **The largest gap is the reference standard.** Physician grades exist for 4 scans from 1 reader (1 graded "present,
  minimal, upper lobe predominance"; 3 "absent"). No subtype, severity or distribution annotations exist. Every
  accuracy question (RQ1 to RQ5) is blocked on physician reading, not on code.

## 2. Existing capabilities and reuse

| Area | Exists | Where | Reuse for emphysema |
|---|---|---|---|
| NIfTI HU check | range-based `assess_hu`; `hu_valid`, `hu_reason` per scan | `src/lung_ct/ingest/nifti_loader.py:43-66` | yes, as the HU gate |
| CT-RATE HU conversion | slope / intercept from the metadata (first value only); padding <= -2000 HU set to -1024 | `scripts/ctrate_fetch.py:136-160` | yes; padding inside the lung is now checked (Phase 1) |
| DICOM HU | SimpleITK series reader (LIDC, PLETHORA); pydicom audit sorts by position and checks headers are constant | `scripts/lidc_prepare.py`, `scripts/plethora_source_audit.py` | for future DICOM sources; per-frame scaling only in `plethora_fetch_gtv.py` |
| Laterality | organ-centroid check, required before any left / right output | `src/lung_ct/qc/laterality.py` | yes (blocking in Phase 1) |
| Kernel choice | soft kernel preferred when the study has one; choice recorded | `scripts/ctrate_fetch.py:80-102` | yes; "sharp only" becomes a limitation |
| Noise | robust SD of blood in the eroded aorta (E69); emphysema not reported above 45 HU | `conditions.py:201-239`, `configs/checklist_v3_13.json` | yes, reused unchanged |
| Breath-in | lung volume < 3000 mL or median lung HU > -780 = poor (E95 / E96) | `conditions.py:478-486` | yes, limits read from the checklist config (not copied) |
| Contrast | median HU of the eroded aorta (E70) | `conditions.py:368-381` | yes |
| Segmentation | TotalSegmentator 2.18: 5 lobes, trachea, heart, liver, aorta; `lung_vessels` (airways, vessels); effusion; nodules | `scripts/segment_totalseg.py`, `data/derived/<case>/segmentation/` | yes, no new segmentation |
| Mask alignment | shape and affine must match the CT (no resampling) | `conditions._load` | yes |
| LAA-950 | strict `<`, lung eroded 1 voxel minus airways dilated 1 voxel; per lobe; 26-connected clusters >= 10 voxels | `conditions.py:251-274` | definitions kept; Phase 1 adds the rest |
| Lobe density | mean / median / SD per lobe; Perc15 (numpy linear) and LAA-950 on the core | `src/lung_ct/agent/lobe_density.py`; run E20 | superseded for research by `src/lung_ct/emphysema/densitometry.py` (same region) |
| CT-CLIP | base / VocabFine / ClassFine checkpoints, zero-shot runner | `scripts/run_ctclip.py`, `environments/ct_clip`, runs `E21_ctclip_*` | yes, for Phase 2 (prompt pairs need adding) |
| COLIPRI | one prompt pair per finding ("Emphysema present" / "No emphysema present"); softmax share, uncalibrated | `scripts/agent_classify.py`, `configs/colipri_ct_v1.json`, PT01 | yes, for Phase 2 |
| NV-Reason-CT | 3D input (LPS, 2 mm, 192^3 crop, -1000..1000 HU); report + yes / no per condition | `scripts/run_nvreason.py`, `configs/nvreason_ct_v1.json` | candidate generative model for Phase 3 |
| MedGemma 1.5 4B | up to 85 axial slices, 3 windows as RGB, JSON checklist | `scripts/run_medgemma.py`, `src/lung_ct/vlm/ct_representation.py` | candidate for Phase 3 (2D multi-slice) |
| Viewer | canvas viewer v4 to v8 (reader standard); NiiVue 0.69 still used by older page builds | `scripts/viewer_v*.py`, `scripts/build_viewer_page.py`, `docs/REVIEW_PAGE_FORMAT.md` | overlays go into the v8 viewer; format changes need the lead's approval |
| Tracking | `runs/<ID>_<desc>_<time>/run_manifest.json` (git commit, versions, input hashes); frozen-plan template | `docs/PROMPT_TEST_TEMPLATE.md`, `docs/PENDING_EXPERIMENTS.md` | yes; prompt and threshold work follows the frozen-plan template |
| Tests | 40 files, 406 passed before this work | `tests/` | yes |

## 3. Local emphysema annotations (inventory, 2026-12-21)

| Source | Scans | Patients | Emphysema-positive | Notes |
|---|---|---|---|---|
| CT-RATE validation (whole split, labels only) | 3,039 | 1,304 | 600 scans (263 patients) | labels are produced from report text by the dataset authors (`valid_predicted_labels.csv`), not by image review; 40 patients have different labels on different scans |
| Local CT-RATE volumes (all) | 485 | 470 | 89 scans (86 patients) | |
| ... with lobe and airway masks | 131 | | 29 scans | RS01 46 (13 positive) and 16 earlier test-set scans |
| calib400 (TR02) | 400 (395 QC ok) | 400 (one scan each) | 73 (fit 38 / confirm 35); 64 of them with a soft kernel | patient-level fit / confirm split, label-blind selection; not yet segmented except RS01 |
| Physician grades (authenticated exports) | 4 | 4 | 1 ("present", "minimal", comment "upper lobe predominance") | one reader; 3 graded "absent" (one marked unsure) |
| RS01 reading pages (46 scans) | 46 | | | not yet sent; no grades |

- No subtype, visual severity (Fleischner), or distribution annotations exist anywhere locally.
- Missing annotations are not negatives. A report that does not mention emphysema gives label 0 in CT-RATE; that is
  "not mentioned", not "absent".
- No longitudinal pairs locally (no patient with both an "a" and a "b" study). Several patients have two reconstructions
  of the same study (for example `case066_a_1` sharp and `case066_a_2` soft); they must stay in the same split.

## 4. Gaps (to build)

Phase 1 (built in this round): LAA-910, threshold sweep -970..-910, LAV per region, right / left / upper / lower /
middle groups, histogram, exclusion accounting (edge, airway), value checks (padding at -1024, values below -1100),
coverage and outside-air checks, suitability status with reasons, overlay NIfTI, pilot runner.

Later phases: subpleural distance bands, cluster size distribution with connectivity sensitivity, regional asymmetry
(Phase 4); subtype / distribution prompt sets for CT-CLIP and COLIPRI with saved raw similarities (Phase 2); a structured
emphysema output for a generative model and the A to E conditions (Phase 3 / 5); claim-level evidence assessment
(Phase 5); a physician emphysema form using the Fleischner visual grades (Phase 6).

## 5. Risks, conflicts and decisions needed

1. **Reference standard.** With 1 physician-positive scan, no accuracy, threshold or prompt choice can be made from
   physician data. Report-derived CT-RATE labels can serve only as a development signal, with the caveats above.
2. **Training-data overlap.** CT-CLIP (and CT-CHAT, which reuses its encoder), COLIPRI (CT-RATE train split + NLST) and
   NV-Reason-CT (encoder initialised from COLIPRI; CT-RATE training data) were trained on CT-RATE. Our scans are CT-RATE
   validation scans: held out from training for these models, but from the same hospital and the same report-derived
   labelling pipeline, and COLIPRI's paper used this split as its test set. Results on them are an internal test, never
   independent external validation. Shared data and encoders mean their errors are likely correlated. MedGemma 1.5's
   technical report states CT-RATE was not used in development (not independently verified). Details: `06_model_selection.md`.
3. **Held-out data already used.** The calib400 "confirm" half was used once for TR02 and "cannot confirm anything
   again" (TR02 plan). A new held-out cohort needs new patients (CT-RATE validation has 1,304 patients; about 830 are
   unused locally).
4. **Existing checklist rule vs guardrail 3.** `checklist_v3_13` calls emphysema "present" at LAA-950 >= 6 %. That
   is an LAA cut-off of the kind the brief rules out for clinical severity; it is a presence rule, labelled
   provisional, in reader pages. Not changed here (the brief says not to change other findings' behaviour); flagged for
   the lead.
5. **Wording.** The checklist text says "% of total lung", but the denominator is the eroded lung minus airways. To be
   corrected in the checklist text when the lead approves a new version.
6. **Kernel and slice thickness.** CT-RATE mixes kernels; some studies have only a sharp kernel. CT-RATE metadata has
   no slice-thickness field; thickness can only be inferred from the series description.
7. **Padding.** The CT-RATE fetch step sets scanner padding to -1024 HU. If a lung reaches outside the reconstruction
   circle, padding would count as low attenuation. Phase 1 counts a spike of exactly -1024 HU inside the lung.
8. **NiiVue.** The brief assumes NiiVue integration. Reader pages dropped NiiVue at viewer v4 (laptop performance) and
   the canvas viewer is the reader standard (`docs/REVIEW_PAGE_FORMAT.md`). Emphysema overlays should go into the
   canvas viewer; Phase 1 also writes overlay NIfTI files that NiiVue or any viewer can open.
9. **GPU sharing.** On 2026-12-21 the GPU was in use by another project (24 GB in use). GPU phases (2, 3) must be
   scheduled; Phase 1 runs on the CPU.
10. **Output location.** The brief proposes `results/emphysema/`. The repository keeps all outputs in `runs/` (not in
    Git); emphysema runs use `runs/EM<n>_...` instead.

## 6. Adapted structure

| Brief | This repository |
|---|---|
| `emphysema/quantitative/` | `src/lung_ct/emphysema/densitometry.py`, `quality.py` (Phase 1); `regional.py`, `spatial.py` (Phase 4) |
| `emphysema/models/` | existing runners (`scripts/run_ctclip.py`, `scripts/agent_classify.py`, `scripts/run_nvreason.py`, `scripts/run_medgemma.py`) with emphysema prompt configs in `configs/` |
| `emphysema/evidence/` | `src/lung_ct/emphysema/evidence.py` (Phase 5) |
| `emphysema/visualization/` | viewer v8 overlays (needs approval) + overlay NIfTI files in the run folder |
| `emphysema/evaluation/` | `scripts/emphysema_*.py`, run manifests |
| `emphysema/configs/` | `configs/emphysema_quant_v1.json` and later `configs/emphysema_*` |
| `results/emphysema/` | `runs/EM<n>_<desc>_<time>/` |
| `docs/emphysema/` | as proposed |
