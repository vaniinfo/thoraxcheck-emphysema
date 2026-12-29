# Scripts by component

*The scripts stay in one flat folder (decision D3: moving them would break the path bootstraps and the frozen hashes). This index groups them. Scripts listed under the D4 block of `.gitignore` are present locally but not committed. Commands that segment, run a model or download need the lead's approval.*

## DICOM ingestion
Setup and safety: `check_setup.py`, `privacy_audit.py`, `link_external_data.py`, `_paths.py`, `_case_ids.py`

Modules: src/lung_ct/ingest/dicom_series.py (module; tests/test_dicom_series.py)
- `dicom_dcmtk_check.py` (second independent reader; docs/parenchyma/68)

## Preprocessing and geometry
Modules: src/lung_ct/qc, src/lung_ct/ingest/nifti_loader.py, src/lung_ct/parenchyma/hu.py

- `anatomy_contrast_check.py`
- `emphysema_d3.py`
- `emphysema_preproc_experiments.py`
- `model_input_windows.py`
- `parenchyma_hu_cast_audit.py`

## Segmentation (existing masks; running it needs approval)
- `compare_nvsegment_totalseg.py`
- `evaluate_segmentation.py`
- `inspect_demo_segmentation.py`
- `run_nvsegment.py`
- `segment_extra_task.py`
- `segment_totalseg.py`

## Quantitative CT (historical EM1 engine, QCT engine 1.0.0)
Modules: src/lung_ct/emphysema, src/lung_ct/qct

- `dev_audit_reconcile.py`
- `emphysema_audit.py`
- `emphysema_quant.py`
- `emphysema_stats.py`
- `emphysema_stats_multiplicity.py`
- `qct_engine_regression.py`
- Engine 1.1.0: `src/lung_ct/qct/engine_v1_1.py`, `criterion.py`, `configs/research_criterion_v1.json`
- `software_comparison.py`, `software_comparison_slicer.py` (same mask in 3D Slicer and CIP; docs/parenchyma/67)

## Parenchymal analysis (methods A-D; PQ1, PQ2 33 scans, PQ3A 5-scan addendum)
Modules: src/lung_ct/parenchyma

- `parenchyma_compression_benchmark.py`
- `parenchyma_demo_selection.py`
- `parenchyma_exclusion_review.py`
- `parenchyma_feasibility.py`
- `parenchyma_phase2.py`
- `parenchyma_phase2_summarise.py`
- `parenchyma_phase3_addendum.py`
- `parenchyma_qa_register_v113.py`
- `parenchyma_qc_register.py`
- `parenchyma_summarise.py`
- `parenchyma_visual_qa_plan.py`
- `build_qa_review_index.py` (local index and working register for the human QA)
- `edge_boundary_experiment.py`, `edge_boundary_report.py` (synthetic lung edge; docs/parenchyma/66)

## Reconstruction sensitivity
- `emphysema_cohortB_manifest.py`
- `emphysema_cohortB_robustness.py`
- `emphysema_recon_compare.py`
- `emphysema_recon_robustness.py`

## Software and mask comparison (SC1, SC2)
Modules: src/lung_ct/qct/segcompare.py

- `software_comparison.py`, `software_comparison_slicer.py`
- `sc2_segment.py` (model environments; inference needs approval)
- `sc2_compare.py`
- `build_sc2_viewer.py`, `sc2_viewer_assets.py`, `test_sc2_viewer.py`

## VLM experiments (inference needs approval)
Modules: src/lung_ct/vlm, src/lung_ct/evaluation

- `agent_classify.py`
- `ctclip_fetch.py`
- `ctclip_runner_check.py`
- `emphysema_clip_scores.py`
- `emphysema_coverage_audit.py`
- `emphysema_coverage_unknown.py`
- `emphysema_lvlm_phase3.py`
- `emphysema_lvlm_phase3_analyse.py`
- `emphysema_lvlm_probe.py`
- `emphysema_model_coverage.py`
- `prompt_test_colipri.py`
- `prompt_test_nvreason.py`
- `prompt_test_yesno.py`
- `run_ctclip.py`
- `run_hulumed.py`
- `run_medgemma.py`
- `run_nvreason.py`
- `score_vlm_runs.py`

## Evidence assessment
Modules: src/lung_ct/emphysema/active.py, src/lung_ct/agent/evidence.py (no script; see HANDOFF unresolved references)


## Physician pilot and cohorts
- `audit_build_inventory.py`
- `audit_reader_pages.py`
- `cohortC_exposure_audit.py`
- `collect_grades.py`
- `emphysema_case_study.py`
- `emphysema_cohort.py`
- `emphysema_pilot_analysis.py`
- `emphysema_pilot_pack.py`
- `emphysema_pilot_pack_v2.py`
- `emphysema_pilot_pack_v4.py`
- `emphysema_pilot_staging.py`
- `pilot_response_intake.py`
- `study_page.py`
- `study_page_synthetic_screens.py`
- `study_page_v2.py`

## Clinical viewer generation (v1.15 frozen; earlier versions frozen)
- `build_parenchyma_viewer.py`
- `build_qct_demo.py`
- `build_qct_demo_page.py`
- `parenchyma_offline_package_prototype.py`
- `parenchyma_viewer_assets.py`
- `parenchyma_viewer_assets_v1_10.py`
- `parenchyma_viewer_assets_v1_11.py`
- `parenchyma_viewer_assets_v1_12.py`
- `parenchyma_viewer_assets_v1_13.py`
- `parenchyma_viewer_assets_v1_14.py`
- `parenchyma_viewer_assets_v1_15.py`
- `parenchyma_viewer_quality.py`
- `build_parenchyma_viewer_v1_16.py` (candidate v1.16)
- `parenchyma_viewer_assets_v1_16.py` (replacements over the frozen v1.15)
- `build_parenchyma_viewer_v1_17.py`, `parenchyma_viewer_assets_v1_17.py` (candidate v1.17, over v1.16; docs/parenchyma/73)
- `build_parenchyma_viewer_v1_18.py`, `parenchyma_viewer_assets_v1_18.py` (proposed candidate v1.18, converts finished v1.17 pages; docs/parenchyma/88)
- `build_one_case_review.py` (local START_HERE for the one-case review; docs/parenchyma/74)
- `build_one_case_review_v1_18.py` (the same for v1.17 beside v1.18; docs/parenchyma/89)
- `borderline_feasibility.py` (docs/parenchyma/76), `kernel_exclusion_pairs.py` (77), `phantom_size_check.py` (78)
- `high_hu_audit.py` (82; uses the design `src/lung_ct/prospective/high_hu_qc.py`, 81, which no production code may import)
- `nifti_scaling_provenance.py` (86; reads headers only, no voxels)

## Frozen blinded physician viewer and reader-page chain (separate from the measurement viewer)
- `agent_render_checklist.py`
- `build_blinded_viewer_v2s1.py` (successor of the frozen `build_blinded_viewer.py`, same code; `docs/BLINDED_VIEWER_VERSIONS.md`)
- `build_viewer_page.py`
- `viewer_grading.py`
- `viewer_grading_v2.py`
- `viewer_measurements.py`
- `viewer_v10.py`
- `viewer_v2.py`
- `viewer_v3.py`
- `viewer_v4.py`
- `viewer_v5.py`
- `viewer_v6.py`
- `viewer_v7.py`
- `viewer_v8.py`
- `viewer_v9.py`

## Packaging (text-only checkpoint packages)
- `build_parenchyma_phase2_package.py`
- `build_parenchyma_phase3_package.py`
- `build_parenchyma_readiness_package.py`
- `build_review_package_phase5.py`

## Validation: browser and page tests
- `test_b0_workflow.py`
- `test_canvas_viewer.py`
- `test_mip_viewer.py`
- `test_parenchyma_projection.py`
- `test_parenchyma_regions.py`
- `test_parenchyma_roi.py`
- `test_parenchyma_v115.py`
- `test_parenchyma_v116.py` (viewer v1.16; docs/parenchyma/65)
- `test_parenchyma_v117.py` (viewer v1.17, synthetic and real pages; docs/parenchyma/73)
- `run_parenchyma_v117_suites.py` (all earlier viewer suites on v1.17, with the expected differences)
- `test_parenchyma_v118.py` (viewer v1.18, synthetic and real pages, comparison with v1.17; docs/parenchyma/88)
- `run_parenchyma_v118_suites.py` (all earlier viewer suites on v1.18, with the expected differences)
- `test_parenchyma_viewer.py`
- `test_parenchyma_viewer_display.py`
- `test_physician_zip.py`
- `test_qct_demo_page.py`
- `test_reading_page.py`
- `test_roi_viewer.py`
- `test_seg_viewer.py`
- `test_slab_viewer.py`
- `test_study_page.py`
- `test_study_page_v2.py`
- `test_viewer_page.py`

## Repository tools (new)
Modules: tools/migration/ (copy, snapshot, isolation, guarded runner)

- `_paths.py`
- `link_external_data.py`
- `privacy_audit.py`

## Data fetch (downloads need approval)
- `ctrate_fetch.py`

## Other dependencies
