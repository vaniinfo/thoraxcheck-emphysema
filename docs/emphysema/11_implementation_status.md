# Emphysema extension: implementation status

| Phase | State (2026-12-21) | Output |
|---|---|---|
| 0 Discovery | done, for review | 00, 01, 02, 02b, 04, 05, 06, 07 (draft), 10 |
| 1 Quantitative baseline | done, pilot on 11 scans, for review | `src/lung_ct/emphysema/`, `scripts/emphysema_quant.py`, `configs/emphysema_quant_v1.json`, `tests/test_emphysema_quant.py`, `runs/EM1_quant_pilot11_20261221_101538`, 09 |
| 2 VLM baseline (CT-CLIP, COLIPRI) | done on 480 scans; analysed on the 278-patient development set only | `scripts/emphysema_clip_scores.py`, `configs/emphysema_clip_prompts_v1.json`, `runs/PX04_*`, `docs/prompt_tests/PX04_emphysema_clip_RESULT.md` |
| 3 Generative LVLM feasibility (NV-Reason-CT, MedGemma) | PX05 done (parser frozen px05_reader_v3, audit `PX05_parser_audit.md`); Phase 3: PX07 MedGemma failure analysis (removed from primary pipeline), PX08 / PX08b NV-Reason-CT structured (format not followed; grade uninformative), PX06 slice-selection pilot | `scripts/emphysema_lvlm_probe.py`, `scripts/emphysema_lvlm_phase3.py`, `scripts/emphysema_lvlm_phase3_analyse.py`, `configs/emphysema_lvlm_phase3_v1.json`, `configs/emphysema_lvlm_px08b_v1.json`, `tests/test_emphysema_lvlm_reader.py`, `tests/test_lvlm_phase3_reading.py` |
| 4 Spatial morphology | case-level only (EM5 regional measures: thirds, 20 mm blocks, clusters) | `scripts/emphysema_case_study.py`, 15 |
| 5 Evidence assessment | follow-up literature done (41 new sources) | 01b, 02, 05b, 03a, 06b |
| 6 Physician validation | Cohort A labelled; form v1 draft (Fleischner quotes, focal/multifocal/diffuse, regions, clear/equivocal, reconstruction limits; paired questions only in stage C; stage M follow-up); blinded study page (viewer v9, region marks, tested); pilot pack EM8 (12 + EMM01 soft + EMM02 sharp) built and tested; paired-reconstruction order EM9; **nothing sent** | `configs/emphysema_review_form_v1_draft.json`, `scripts/study_page.py`, `scripts/viewer_v9.py`, `scripts/test_study_page.py`, `scripts/emphysema_pilot_pack.py`, `runs/EM8_pilot_pack_20261221_164420`, `runs/EM9_recon_reading_list_20261221_170628`, 21 |
| 7 Expanded evaluation | not started (Cohort C proposed, not drawn; final evaluation needs approval) | 21 |
| Phase 3 statistics and robustness | EM6 statistical audit; EM7 reconstruction robustness; COLIPRI score scale fixed | `scripts/emphysema_stats.py`, `scripts/emphysema_recon_robustness.py`, 19, 20 |
| Checklist v3_14 | 6 % rule removed from decisions; measurement shown side by side; M20 pack | `configs/checklist_v3_14.json`, `src/lung_ct/agent/checklist.py`, `tests/test_v3_14.py`, 12 §6 |

Also done on 2026-12-21:
- Technical audit (EM2, 13).
- Legacy 6 % rule isolated (12, `src/lung_ct/emphysema/legacy.py`).
- Reconstruction pairs (EM4, 16).
- Minimal case (EM5, 15).
- Protocol v0.2 with RQ1–RQ6 (07).
- 03 and 08 written.

## Decisions taken without explicit guidance (for the lead to confirm or change)

1. Primary LAA uses strict "<" (as E31 / E32 / E20); the "<=" value at -950 is reported beside it.
2. Valid lung = lobe union eroded 1 voxel minus airways dilated 1 voxel (the existing E31 region).
3. Slice-thickness limit 1.0 mm (QIBA); noise limit 45 HU and breath-in limits reused from checklist_v3_13.
4. Laterality not verified = UNSUITABLE (project rule), not "with limitations".
5. Outputs in `runs/EM<n>_*` (repository convention) instead of `results/emphysema/`.
6. Pilot of 11 scans instead of 5 to 10, to include all 4 physician-graded scans.
7. The checklist's existing 6 % "present" rule and its "% of total lung" wording are left unchanged and flagged.
   Superseded on 2026-12-21: the rule is a named legacy baseline. Removing it from reader pages needs a checklist_v3_14, which is waiting for the lead.
8. Cohort exclusions: patients whose pages readers already saw, and patients used in this phase's experiments.
9. Cohort pool: CT-RATE validation scans already on disk (483), not a new download.
10. The reserve of 60 is drawn at random and held back. Model-error enrichment from it waits until model outputs exist on a separate set.
11. Development set (278) = everything eligible not in the cohort or reserve. It is the only set used for prompt choice.

Phase 3 decisions taken without explicit guidance:

12. Cohort C pool defined as "never imaged or listed" (726); report-label exposure of the whole validation set recorded, not undoable.
13. MedGemma PX07 rule (a)–(d) and PX06's "larger PX06" rule were written by us into the frozen plans (the brief gave the criteria, not the numbers).
14. PX08b (labelled-line prompt) added as a new test after PX08's JSON was not followed; fallback analysis on PX05 answers.
15. Reader corrections after seeing outputs, each as a new version with both readings kept: phase3_reader_v2 (MF first classification line).
16. PX06 mask/selection moved to a core-env prep step (vlm env has no scipy) instead of installing packages in the model env.
17. Laterality of the minimal case's sharp reconstruction carried over from the soft one (identical grid); no new organ segmentation.
18. Token stored in `.venv/hf_token.txt` on the lead's instruction (rule in PROJECT_GUIDELINES updated).
19. EMM02 (sharp minimal case) added to the pilot pack; the pack index now uses relative links.

Phase 4 decisions taken without explicit guidance:

20. **Form v1.1.** Stage C was redefined as the paired comparison of brief §5 (7 fields). Stage M and the minimal-case fields were retired; the field list was kept under "retired". Earlier physician assessments were added to the hidden list. Paired reconstructions are placed at least 4 pages apart by a seeded shuffle.
21. **Reader pages and the page format.** Stage C pages and the form v1.1 page use the existing study-page format through `build_viewer_page.py`. Adding stage C is a change to `docs/REVIEW_PAGE_FORMAT.md`, which needs the lead's approval before the pack is sent.
22. **Disclosure audit allow-list.** `scripts/audit_reader_pages.py` allows these phrases: "the dominant pattern should be scored", "sharp_or_unusual_kernel" (a form option value), "Expected time", and the stage C "same patient" banner.
23. **E27b.** The score wording was changed by a new `--score-wording` flag ("classifier score; uncalibrated, not a probability"), not by editing the old page.
24. **Cohort B rules (EM11).**
    - Confirmed-sharp kernel list: YA, YB, Bl56f, Bl57d, Br60f, Bl64f.
    - "Probable same acquisition" means 16 identical acquisition fields.
    - Development patients are taken first.
    - N_NEW = 45 consecutive pairs, giving 60 in total with the existing 15.
    - The rules were frozen before download (doc 24).
25. **Downloads.** The 46 Cohort B volumes (19.4 GB) were downloaded under the Phase 4 authorisation (§6) to <datasets>/ct_rate/cohortB. Two scans that already had full segmentation were not re-segmented.
26. **Cohort C exposure classes (EM13).** A patient whose label appears in a study file counts as "label exposed" even if nobody looked at the label.
27. **NV-Reason-CT presence schema.** P2 yes / no / uncertain maps to Present / Absent / Indeterminate; anything else is "Invalid response". A contradiction (P2 against P7) is flagged and kept, never resolved.
28. **Multiplicity (EM6b).** The family is the 7 EM6 comparisons. Holm is the primary correction; Bonferroni and BH are shown for comparison.
29. **case039 seg check.** The left/right test sampled the middle axial slice, which on chest + abdomen scans lies below the lungs. It was replaced by a world-coordinate check of the label files plus up to 5 axial slices that contain lung (largest-area slice and 20/40/60/80 % of the lung range); the per-slice rule is unchanged (doc 31 §1).
30. **Crop coverage (EM14).** The finding is documented, and the existing EM6 results were left as reported, with a sensitivity check. No crop rule was applied to the models; that choice is left to the lead.
31. **EM12 stratum rule.** The manufacturer field reads "Siemens Healthineers" for 21 pairs and "SIEMENS" for 1. The stratum test was first an exact match on "SIEMENS"; it now uses a case-insensitive prefix. Found and fixed before the results were written; stats and models rerun (doc 33).
32. **EM12 classifier inputs.** For the 30 scans of the existing 15 pairs, the COLIPRI condition-classifier value is the latest earlier P3 run of the same model revision (892e42ec); the 90 new scans come from the new run. Recorded per scan in `stats_models.json`.
33. **EM17 texture on model grids.** "After the model's own resampling" is approximated by linear resampling to the model spacing (no crop, no clamp); fine-texture SD uses σ = 1 voxel of each grid, so ratios are compared within a grid only (doc 32).
34. **NV-Reason-CT P7 parse.** "severe", "no emphysema" and "no emphysematous change" stay "unreadable" under the frozen px05_reader_v3; the parser was not changed after seeing the answers.
35. **EM17 σ_diff erosion.** EM17 measured aorta noise with a 2-voxel erosion; EM12 (named in the plan) uses 3 voxels. Recorded as a deviation (doc 32); not changed after the results.

## Phase 5 (2026-12-22)

| Item | State | Output |
|---|---|---|
| D5 pilot readiness | done, NOT distributed (needs the lead) | `scripts/study_page.py` (lock, gate, warnings, cascading conditions), `scripts/viewer_v9.py` v9.1 (marks persist, lock), `scripts/test_study_page.py`, `scripts/emphysema_pilot_pack_v2.py`, `scripts/study_page_synthetic_screens.py`, `runs/EM19_pilot_pack_v3_20261222_001025`, `runs/EM22_synthetic_screens_20261222_000941`, 23, 38; format v1.6 PROPOSED |
| D4 geometry | done | `configs/scan_quality_flags_v2.json`, `runs/EM20_case059a2_geometry`, 34 |
| D2 coverage audit | done | `scripts/emphysema_coverage_unknown.py`, `scripts/segment_totalseg.py --skip-task`, `runs/EM21_coverage_unknown_manifest_20261222_000405`, `runs/P2_seg_247cases_20261222_000535`, `runs/EM21_coverage_audit_20261222_021611`, 39 |
| D3 preprocessing | protocol frozen, run, analysed | `scripts/emphysema_d3.py`, `tests/test_d3_helpers.py`, `runs/EM23_D3_protocol_freeze`, `runs/EM24_D3_20261222_022621`, 35, 40 |
| D6 external datasets | investigated; nothing submitted or downloaded | 36 |
| Cohort C governance | protocol draft and exposure assessment; no access | 37 |
| D8 sharing | research codes, aggregate-only package | `docs/DATA_SHARING_PERMISSIONS.md`, `scripts/build_review_package_phase5.py` |

Phase 5 decisions taken without explicit guidance:
1. Cohort A scans were included in the EM21 coverage audit (they were among the 298 and their pages need coverage flags).
2. D3 deviations 1–3 (doc 40 §9): reduced coverage columns, manufacturer classifier table as an addendum, render split into model-env planes plus core-env plot.
3. The first EM19 build was kept as `_SUPERSEDED` rather than deleted.
