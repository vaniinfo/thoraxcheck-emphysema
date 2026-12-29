# Quantitative lung parenchyma research workstream

Started 2026-12-24 after the clinical lead's feedback on the QCT demonstration. This is exploratory research. **The frozen emphysema methodology, frozen model protocols, blinded physician viewer and protected cohorts are unchanged.**

| Doc | Content |
|---|---|
| `01_volumetric_measurement_audit.md` | audit of the existing full-volume measurements |
| `02_segmentation_inventory.md` | vessel and airway segmentation capability and saved masks |
| `03_comparative_methodology.md` | methods A–D, mask operations, research criterion, selection rule |
| `04_pacs_data_requirements.md` | DICOM export requirements (physicians, PACS administrators) |
| `05_segmentation_quality.md` | automated mask QC; local visual review checklist |
| `06_feasibility_results.md` | PQ1 results (aggregates) |
| `07_viewer_proposal.md` | proposed clinical viewer and delivery size |
| `08_open_questions.md` | clinical and technical questions |
| `09_executive_checkpoint.md` | Phase 1 summary |
| **Phase 2 (2026-12-25)** | |
| `10_phase2_existing_mask_evaluation.md` | methods A–D on all 33 eligible scans with existing masks; reconciliation of the 42 |
| `11_component_operations.md` | separate effects of airway lumen, airway wall, vessels and boundary erosion (exact, Shapley) |
| `12_visual_qa_workflow.md` | local QC pages, automated QA, visual QA register (pending) |
| `13_native_hu_precision_audit.md` | decimal-HU casting issue, historical audit, correction, tests |
| `14_quantitative_viewer.md` | new viewer page type v1.10 and browser test results |
| `15_compression_benchmark.md` | lossless CT delivery: sizes, decode, memory, responsiveness |
| `16_institutional_dicom_readiness.md` | how the software will process de-identified DICOM |
| `17_phase2_open_questions.md` | decisions needed |
| `18_phase2_executive_checkpoint.md` | Phase 2 summary |
| `19_viewer_quality_checkpoint.md` | viewer quality: grainy image and layout; page type v1.11 |
| `20_viewer_v112_checkpoint.md` | Phase 3: viewer v1.12 (display defaults by mode), slab edge rule, automated checks, version manifest |
| `21_phase2_interpretation_corrections.md` | Phase 3: wording corrections; whole-lung agreement vs lobar crossings; PQ-71 lobar crossing |
| `22_image_noise_methodology.md` | Phase 3: acquisition noise, kernel, display interpolation, slab averaging and LAA-950 |
| `23_qct_engine.md` | Phase 3: versioned QCT engine 1.0.0, tests, regression against Phase 2 |
| `24_dicom_readiness.md` | Phase 3: DICOM series loader, synthetic tests, supported and unsupported formats |
| `25_exclusion_review_addendum.md` | Phase 3: HU-range and laterality exclusion audit; frozen rules; separate addendum |
| `26_visual_qa_plan.md` | Phase 3: Level 1 / Level 2 visual QA (prepared, not performed) |
| `27_manual_usability_checklist.md` | Phase 3: manual usability checklist (to be done by a person) |
| `28_offline_delivery_and_demo.md` | Phase 3: offline folder package vs standalone HTML; demonstration package (prepared, not sent) |
| `29_institutional_research_readiness.md` | Phase 3: institutional research readiness checklist |
| `30_phase3_open_questions.md` | Phase 3: decisions needed |
| `31_phase3_executive_checkpoint.md` | Phase 3 summary |

## Code and config

- `src/lung_ct/parenchyma/` (methods, eligibility; Phase 2: `components.py` mask operations, `hu.py` native HU and geometry)
- Phase 1: `scripts/parenchyma_feasibility.py`, `scripts/parenchyma_summarise.py`, `configs/parenchyma_feasibility_v1.json`
- Phase 2: `configs/parenchyma_phase2_v1.json`; `scripts/parenchyma_phase2.py` (measurement), `scripts/parenchyma_phase2_summarise.py` (statistics),
  `scripts/parenchyma_qc_register.py` (QA records), `scripts/build_parenchyma_viewer.py` + `scripts/parenchyma_viewer_assets.py` (viewer pages),
  `scripts/test_parenchyma_viewer.py` (browser checks), `scripts/parenchyma_compression_benchmark.py`, `scripts/parenchyma_hu_cast_audit.py`,
  `scripts/build_parenchyma_phase2_package.py`
- `tests/test_parenchyma.py`, `tests/test_parenchyma_phase2.py`

## Run

```
.venv/Scripts/python.exe scripts/parenchyma_feasibility.py
.venv/Scripts/python.exe scripts/parenchyma_summarise.py runs/PQ1_parenchyma_feasibility_<time>
```

Phase 2:

```
.venv/Scripts/python.exe scripts/parenchyma_phase2.py --workers 4
.venv/Scripts/python.exe scripts/parenchyma_phase2_summarise.py runs/PQ2_parenchyma_existing_masks_<time>
.venv/Scripts/python.exe scripts/build_parenchyma_viewer.py --run runs/PQ2_... --mode clinical|qc --codes PQ-xx ...
.venv/Scripts/python.exe scripts/test_parenchyma_viewer.py --page runs/PV1_.../PQ-xx_clinical.html
.venv/Scripts/python.exe scripts/parenchyma_compression_benchmark.py --run runs/PQ2_...
.venv/Scripts/python.exe scripts/parenchyma_qc_register.py --run runs/PQ2_... --pages runs/PV1_.../qc
```

Runs are CPU only. They use saved masks only. Patient ids are written only to `<run>/_study_team_only/`.

Phase 3:

```
.venv/Scripts/python.exe -m pytest tests/test_qct_engine.py tests/test_dicom_series.py
.venv/Scripts/python.exe scripts/qct_engine_regression.py --workers 2
.venv/Scripts/python.exe scripts/parenchyma_exclusion_review.py --pq2 runs/PQ2_parenchyma_existing_masks_20261225_074000
.venv/Scripts/python.exe scripts/parenchyma_phase3_addendum.py --review runs/PQ3_exclusion_review_<time> [--audit-only]
.venv/Scripts/python.exe scripts/build_parenchyma_viewer.py --run runs/PQ2_... --mode clinical|qc --codes PQ-xx ... [--page-version v1.10|v1.11|v1.12|v1.13]
.venv/Scripts/python.exe scripts/test_parenchyma_viewer_display.py --page <v1.12 page> [--size 1366x768@1]
.venv/Scripts/python.exe scripts/parenchyma_visual_qa_plan.py --pages runs/PV4_.../qc [--addendum-codes ... --addendum-pages ...]
.venv/Scripts/python.exe scripts/parenchyma_demo_selection.py --out runs/PD1_...
.venv/Scripts/python.exe scripts/parenchyma_offline_package_prototype.py --pages <v1.12 page> ...
.venv/Scripts/python.exe scripts/build_parenchyma_phase3_package.py --results ... --local ...
```


Final clinical readiness (2026-12-25; docs 32-40):

```
.venv/Scripts/python.exe -m pytest tests/test_parenchyma_roi_core.py
.venv/Scripts/python.exe scripts/build_parenchyma_viewer.py --run runs/PQ2_... --mode clinical|qc --codes PQ-xx ...   # v1.13 default
.venv/Scripts/python.exe scripts/test_parenchyma_roi.py [--pages <v1.13 page> ...]
.venv/Scripts/python.exe scripts/parenchyma_qa_register_v113.py --pages runs/PV7_parenchyma_viewer_v113_<time>
.venv/Scripts/python.exe scripts/build_parenchyma_readiness_package.py --results ... --local ...
```

| # | Document |
|---|---|
| 32 | Phase 3 decisions recorded |
| 33 | START HERE: visual QA for the study team (38 pages, 12 detailed) |
| 34 | Usability checklist for the three demonstration pages |
| 35 | Viewer v1.13: method names, headline, histogram, ROI tool |
| 36 | Public DICOM validation: candidate datasets and protocol (nothing downloaded) |
| 37 | Vessel and airway reference datasets: inventory (nothing downloaded) |
| 38 | Institutional acquisition requirements: what changed |
| 39 | Physician demonstration README draft |
| 40 | Final readiness checkpoint |
| 41 | Control parity audit: original QCT demo pages vs v1.13 (audit only) |
| 42 | Viewer v1.14: MIP 10 mm restored, MinIP 10 mm added (display only) |
| 43 | Viewer v1.15: final physician controls (ten regions, highlight, drag window, cross-hair, scale bar, ROI lobe location, scan information, CSV export, layout); control parity matrix; tests |
| 44 | First demonstration, PQ-05: file, checks, sharing permission, short instructions |
| 45 | Anatomical QA guide with the local index (replaces the recording steps of 33) |
| 46 | Usability walkthrough, all 31 items (replaces the recording steps of 34) |
| 47 | Real-DICOM validation: recommended 20 series (replaces 36 §3), loader gaps |
| 48 | Research-readiness report, 2026-12-26 |
| 49 | Clinical direction update: feedback and what it changes; 5 % replaces 15 % as proposed research criterion |
| 50 | Literature review: LAA-950, thresholds, region, software |
| 51 | Literature evidence matrix (CSV) |
| 52 | Commercial and open-source software, compared with ThoraxCheck |
| 53 | Where the software comes from: own code, third-party parts, models |
| 54 | Measured lung region: review of Methods A–D, proposal for the lung edge (not implemented) |
| 55 | Frozen protocol for the 5 % criterion (run; results in 60); design in `configs/criterion_5pct_analysis_v1.json` |
| 56 | Validation plan, stages A–G |
| 57 | Student project workflow |
| 58 | PACS integration: architecture proposal |
| 59 | Backlog and decisions requested |
| 60 | **Results:** 5 % criterion on development scans |
| 61 | **Results:** real DICOM and numerical validation |
| 62 | Specification for the next viewer version (built: 65) |
| 63 | Comparison with other software: Kirby 2020 explained, readiness, protocol |
| 64 | Lung-edge experiment: protocol (stage 1 run: 66) |
| 65 | Viewer v1.16 and engine 1.1.0: build and test record (candidate, human QA pending) |
| 66 | **Results:** lung-edge experiment, stage 1, synthetic (targeted method not accepted) |
| 67 | **Results:** same CT and same mask in 3D Slicer and CIP |
| 68 | DICOM limitations: GE padding, second independent reader, public phantoms |
| 69 | Protocol proposal: scans near 5 % (not started) |
| 70 | The QIBA / Kirby benchmark: what is available (nothing requested) |
| 71 | Amendments after the independent scientific review |
| 72 | **Checkpoint 2026-12-26** for the reviewer |
| 73 | Viewer v1.17 and engine 1.2.0: stricter acquisition check (candidate, human QA pending) |
| 74 | One-case human review of PQ-05: v1.15 beside v1.17, checklists (nobody has done it yet) |
| 75 | Questions for the clinical lead (draft, not sent) |
| 76 | **Results:** existing scans near 5 %, and amendment to protocol 69 (not enough scans) |
| 77 | **Results:** vessel and airway exclusion does not reduce the kernel effect (45 pairs) |
| 78 | **Results:** physical size check with one phantom (3 of 5 limits passed) |
| 79 | Drafts: benchmark inquiry and COPDGene access (not sent) |
| 80 | **Second checkpoint 2026-12-26** for the reviewer |
| 81 | How the limit of 4095 HU works; proposed check with synthetic tests (**design only, not in force**) |
| 82 | **Results:** position and records of the very high values in the 21 refused scans (all stay refused) |
| 83 | Talking sheet for the physician meeting (one page) |
| 84 | Faculty proposal and access to COPDGene and the QIBA benchmark (draft, not sent) |
| 85 | **Third checkpoint 2026-12-26** for the reviewer, with the corrected wording of `76`–`80` |
| 86 | Engineering note: corrected rule for unused DICOM bits (design version 2) and recheck of NIfTI scaling |
| 87 | **Fourth checkpoint 2026-12-26: waiting for human review** |
| 88 | Viewer v1.18, proposed candidate: 5 % research reference shown for comparison only |
| 89 | Viewer v1.18: short explanation and checklist for the review (nobody has done it yet) |
| 90 | **Checkpoint 2026-12-27: waiting for human review** |
| 91 | SC2: which other lung segmentation programs can run here; versions, licences, training data |
| 92 | SC2 protocol, **frozen 2026-12-29** |
| 93 | **SC2 results and checkpoint 2026-12-29: stopped for review** |
| 94 | SC2 page for comparing two masks (proposal, study team only) |
