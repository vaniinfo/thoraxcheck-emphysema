# Emphysema research: Phase 4 checkpoint, detailed report (deliverable B), 2026-12-21

**Audience:** an independent research supervisor with no access to the repository. Detail documents are cited by number; their key numbers are repeated here. Evidence package (deliverable C): `runs/CHECKPOINT_P4_evidence_20261221/` (index in its `README.md`). Executive summary (deliverable A): `docs/emphysema/28a_checkpoint_phase4_executive.md`.

**Standing conditions:**
- Nothing was sent to readers or to any external service.
- Nothing was committed or pushed.
- No fine-tuning, no final held-out evaluation, no new Cohort C inference, no MedGemma experiment.
- All results are exploratory, on development data, with report labels or no reference at all.

---

## 1. Research context

**Objective of the emphysema extension:** find out whether CT foundation models (COLIPRI, CT-CLIP) and a CT reasoning LVLM (NV-Reason-CT) give emphysema signals that are robust and interpretable enough to put in front of physician readers next to quantitative densitometry (LAA-950, Perc15). It is a research pipeline, not a diagnostic tool.

**Phase 4 scope.** Two briefs:
- "Phase 3 Review and Phase 4 Authorization", §1–§19;
- the "Phase 4 Interim Review and Additional Authorization", which approved:
  - page format v1.5 in principle;
  - the fine-texture experiment;
  - a lung-aware preprocessing experiment on development patients;
  - a model input coverage audit;
  - the case068_a_3 investigation;
  - the case039 laterality-test correction;
  - completion of the case029 rerun;
  - continuation of the Cohort B analysis.

**Restrictions kept:**
- no Cohort C inference or optimisation;
- original preprocessing not replaced;
- no reader materials distributed;
- no commit.

**Plan changes this phase:**

| Change | Reason | Recorded |
|---|---|---|
| EM14 coverage approximation superseded by EM16 (models' own code) | EM14 used a header-only centred-box approximation | doc 20 §4.5 / §4.5b |
| EM17 and EM18 plans written and frozen **before** encoding (plan sha256 f032887f…) | brief §5, §7 | doc 29 |
| EM12 stratum rule corrected (manufacturer string) before results were written | bug: 21 Siemens pairs were in the Philips stratum | doc 33 header |
| case039 laterality test replaced (multi-slice + world-coordinate file check) | middle slice lay below the lungs | doc 31 §1 |
| MedGemma wording corrected in doc 22 and doc 10 | brief §2 / interim §11 | doc 22 line 42, doc 10 item 19 |

---

## 2. Methodology per experiment

Common elements:
- **Models:**
  - COLIPRI (microsoft/colipri @ 892e42ec, colipri 0.1.3);
  - CT-CLIP (`run_ctclip.py`, as in PX04);
  - NV-Reason-CT (PX05 snapshot, reader px05_reader_v3 frozen).
- **Prompts:** PX04 prompt set (`configs/emphysema_clip_prompts_v1.json`), target "emphysema", ensemble of normalised text embeddings (ens_embed), 5 positive/negative pairs.
- **Margin:** cosine similarity (image, positive) − cosine similarity (image, negative).
- **Development-SD unit:** between-patient SD of the margin over the 278 EM6 development scans.
- **Segmentation:** TotalSegmentator 2.18 lobes. Lung masks are model predictions, not references.

| Exp. | Question | Data (cohort) | Patients / scans | Reference | Controls | Metrics | Deviations |
|---|---|---|---|---|---|---|---|
| **EM16** coverage audit (brief §3) | How much lung does each model actually see? | all 527 scored CT-RATE scans; 229 with full lobe masks | 527 | none (geometry) | label-independent mask screen; NV-Reason window reconstruction validated against saved crops (corr. median 0.994; 40 mm shift → 0.38) | whole/lobe/L-R/superior-inferior coverage, excluded mL, flag | none |
| **EM15** case068_a_3 (brief §4) | Why is the lung mask 644 mm long? | 1 scan + sister scan | 1 | header, slice profiles | — | classification A–E | none |
| **EM18** preprocessing feasibility (brief §5) | Can lung-centred (B) or lung-fit (C) inputs run, and what do they change? | 12 development scans, score-blind selection (seed 2026122103) | 12 (4 long, 8 standard; `selection.csv`) | none | identity repeat; same scans for all strategies | coverage, margin, score, change in dev-SD, time, failures | none |
| **EM17** fine texture (brief §7) | Do the models respond to high-frequency texture, and does it survive preprocessing? | 6 Cohort B development pairs (seed 2026122104; YA/B ×3, Br60f/Br40f ×2, Bl56f/Br40f ×1) | 6 pairs, 78 inputs per model | real sharp reconstruction as comparison | identity repeat, global shift G, 3 strengths per transformation | margin change (dev SD), fine-texture SD / mean HU / LAA-950 on original and model grids | model-grid texture values approximated by linear resampling (stated); σ_diff aorta erosion 2 voxels instead of EM12's 3 (found at package verification) |
| **EM12** Cohort B robustness (doc 24, frozen) | Do densitometry and model outputs agree between sharp and soft reconstructions of the same acquisition, with segmentation controlled? | 60 development patients: 15 existing + 45 consecutive new; 12 report-positive | 120 scans | none (consistency); report label for descriptive AUROC only | arms A/B/C for segmentation; mapping validation | paired differences, bootstrap CI, Bland–Altman, Spearman, ICC(A,1), dev-SD units, classifier agreement, NV-Reason presence agreement | stratum bug fixed before reporting |
| **Laterality** (brief §8) | Fix the page left/right test without weakening it | 46 M20 pages + synthetic tests | 46 | world-coordinate lobe centroids | control page case044 | pass/fail per category | none |
| **v1.5 pages, QA** (brief §9, §12) | Do the pilot and checklist pages work and stay blind? | 46 M20 pages; EM10 pilot 14 stage A + 2 stage C | — | — | disclosure audit | browser checks, disclosure findings | none |

**Exact NV-Reason-CT prompts (EM12):**
- P2: "Is emphysema present in this CT? Answer Yes, No or Uncertain on the first line, then give the visual evidence in one or two sentences."
- P7: "Grade centrilobular emphysema using the Fleischner Society categories: none, trace, mild, moderate, confluent, advanced destructive, or uncertain. Give one category on the first line, then the reason."

The full image-selection method (NV-Reason-CT's own 3D input, AnatomySpatialCropd "chest") is unchanged from PX05.

---

## 3. Results

### 3.1 EM16: model input coverage (doc 20 §4.5b; run `EM16_coverage_audit_20261221_220452`)

| | COLIPRI | CT-CLIP | NV-Reason-CT |
|---|---|---|---|
| Scans audited | 527 | 527 | 527 |
| Unknown (no full lung mask) | 298 | 298 | 298 |
| Invalid mask | 2 | 2 | 2 |
| Lung cut by acquisition | 2 | 2 | 2 |
| **Partial (preprocessing loss)** | **3** | **3** | **1** |
| Adequate | 222 | 222 | 224 |
| Whole-lung coverage, reliable masks (n = 227): median / 1st pct / min | 100 / 62.0 / 22.8 % | 100 / 55.8 / 14.1 % | 100 / 100 / 94.7 % |

Partial scans:

| Scan | COLIPRI | CT-CLIP | NV-Reason-CT | Lung lost |
|---|---|---|---|---|
| *3 individual-scan row(s) withheld (D5)* |

- Acquisition cut: case052_a_1 (first slice), case061_a_1 (last slice).
- Unreliable: case068_a_3 and case059_a_2.
- Bands (complete ≥ 99.9, near-complete 99–99.9, partial-minor 90–99, partial-major < 90 %) are exploratory, not validated thresholds.
- The earlier AUROC sensitivity check (≤ 0.0015 change without case004_a_2 and case059_a_2) is a sensitivity analysis only. It does **not** show that coverage is unimportant: 298 scored scans have unknown coverage.

### 3.2 EM15: case068_a_3 and case059_a_2 (doc 30)

- **case068_a_3: class E (other: two acquisitions stacked in one volume).**
  - The lower stack is in reversed slice order; the lung mask has two separate components.
  - The sister scan case068_a_2 shares the start position.
  - Flagged **unreliable** in `configs/scan_quality_flags_v1.json`.
  - A label-independent detector (two lung sets separated by > 50 mm, or extent > 400 mm) plus a regression test were added (`tests/test_emphysema_coverage.py`).
  - A split fix is proposed, not applied.
- **case059_a_2:** lung mask 540 mm, looks stretched. Suspected class B (spacing/geometry), **unresolved**. Flagged unreliable. It is in the EM6 development set.

### 3.3 EM18: lung-aware preprocessing feasibility (doc 32)

- B and C ran on 11 of 12 scans with 0 failures. case059_a_2 was excluded by the pre-set mask rule.
- Coverage was measured on all 92 inputs.
- Identity repeat: 0.000 change on all 24.
- **The feasibility criterion is met.**

| Model | Strategy | n (fully covered under A) | Median change (dev SD) | Median abs | Range |
|---|---|---|---|---|---|
| COLIPRI | B | 10 | −0.10 | 0.10 | −0.88 to +0.05 |
| COLIPRI | C | 10 | −0.29 | 0.30 | −0.74 to +0.26 |
| CT-CLIP | B | 10 | −0.10 | 0.18 | −0.64 to +0.84 |
| CT-CLIP | C | 10 | +0.65 | 0.65 | +0.03 to +1.16 |

case004_a_2:
- coverage rises from 22.8 % (COLIPRI) and 14.1 % (CT-CLIP) to 100 % with B and C;
- margins rise: COLIPRI +0.41 (B) and +0.87 (C) SD; CT-CLIP +1.17 and +1.93 SD.

### 3.4 EM17: fine-texture sensitivity (doc 32)

156 encodes, 0 failures. Identity repeat 0.000.

| Input (median over 6 pairs) | Fine-SD ratio, COLIPRI grid | COLIPRI Δ margin (dev SD) | Fine-SD ratio, CT-CLIP grid | CT-CLIP Δ margin |
|---|---|---|---|---|
| G (broad shift) | 1.00 | +0.02 | 1.00 | +0.03 |
| N 0.5 / 1 / 2 | 1.02 / 1.09 / 1.25 | +0.00 / +0.03 / −0.00 | 1.09 / 1.30 / 1.78 | +0.03 / +0.13 / +0.09 |
| U 0.5 / 1 / 2 | 1.33 / 1.66 / 2.24 | +0.09 / +0.22 / +0.57 | 1.51 / 2.01 / 2.87 | −0.02 / −0.06 / −0.16 |
| Real sharp | 1.39 (2.29 on original grid) | +0.15 (−0.45 to +0.52) | 1.94 | −0.06 (−0.10 to +0.45) |
| Bsharp 0.5 / 1 / 2 | 1.34 / 1.05 / 0.71 | +0.15 / +0.03 / +0.00 | 1.74 / 1.02 / 0.53 | −0.02 / +0.07 / +0.04 |

Figure: `figures/em17_margin_vs_texture.png` (chart, no patient image).

### 3.5 EM12: Cohort B (doc 33; run `EM12_cohortB_20261221_220345`)

**Completeness:**
- 60 of 60 pairs measured; 59 with a validated mapping (case005 not validated: centroid offset 7.7 mm).
- No model output missing.

**LAA-950, sharp − soft (points):**

| Arm | n | Median | 95 % CI | Bland–Altman bias (limits) | Sharp higher |
|---|---|---|---|---|---|
| A own masks | 60 | +9.06 | 6.65 to 11.12 | +9.87 (−4.38 to +24.11) | 60 / 60 |
| B soft mask | 59 | +9.05 | 6.90 to 11.05 | +9.97 (−4.22 to +24.17) | 59 / 59 |
| C intersection | 59 | +9.07 | 6.90 to 11.15 | +9.97 (−4.22 to +24.16) | 59 / 59 |

Strata (arm A):
- Siemens kernel-only: +9.65 (CI 6.65 to 15.95; n = 22);
- Philips kernel + geometry: +7.45 (4.90 to 10.86; n = 38).

Other measures (arm A, n = 60): Perc15 −45 HU; LAA-910 +14.3; LAV-950 +329 mL; aorta noise SD 16.3 → 83.8 HU; LAA-950 after a further 2 mm erosion +7.98.

**Cross-method, development-SD units (arm A for LAA-950):**

| | n | Median Δ (95 % CI) | Spearman | ICC(A,1) |
|---|---|---|---|---|
| LAA-950 (log z) | 60 | +2.76 (2.58 to 3.12) | 0.785 | 0.123 |
| COLIPRI margin | 60 | +0.22 (0.11 to 0.31) | 0.961 | 0.937 |
| CT-CLIP margin | 60 | +0.01 (−0.04 to 0.06) | 0.978 | 0.976 |
| COLIPRI, Siemens / Philips | 22 / 38 | +0.11 / +0.30 | 0.956 / 0.950 | 0.966 / 0.910 |
| CT-CLIP, Siemens / Philips | 22 / 38 | +0.04 / −0.01 | 0.975 / 0.975 | 0.989 / 0.966 |

**Classification agreement:**
- COLIPRI classifier at TR02 cut-off 0.9890: 59 of 60 same class. Changed: one pair, just above the cut-off on sharp and just below on soft.
- NV-Reason-CT P2 presence: 56 of 60 same. Changed: 4 (3 present on sharp only, 1 on soft only).
- NV-Reason-CT parsing: indeterminate 0; P2 parse failures 0; raw P2–P7 contradictions 46 of 60 (sharp) and 48 of 60 (soft); P7 unreadable 1 and 2.

Report-label AUROC (descriptive, 12 positives):

| Model | Sharp | Soft |
|---|---|---|
| COLIPRI | 0.898 | 0.932 |
| CT-CLIP | 0.875 | 0.877 |

**Consistency with earlier checkpoints:** the existing-15 subgroup reproduces EM7 exactly:
- LAA-950 +8.58 (CI 4.51 to 10.86), Spearman 0.643, ICC 0.112;
- COLIPRI 0.515 SD, Spearman 0.968, ICC 0.93;
- CT-CLIP Spearman 0.971, ICC 0.981.

### 3.6 Browser QA, laterality, pilot pages (doc 31)

| Item | Result |
|---|---|
| M20 46 pages, slab viewer (16 checks) | 46 / 46 |
| M20 46 pages, segmentation viewer (8 checks) | 43 / 46 first pass; 46 / 46 after documented rechecks |
| First-pass failures | case039, case063: test defect (middle slice below or at lung bases); case029: timeout during a concurrent GPU job, probable resource cause, passed 8 / 8 on rerun with GPU idle |
| Laterality test | new world-coordinate file check + up to 5 lung slices; 8 new regression tests (standard, chest+abdomen, lung-free middle slice, swapped display, both lungs one side, wrong markers, swapped label files, missing masks); case039, case063 and control case044 pass |
| EM10 pilot pages (form v1.1, format v1.5 proposed) | 14 stage A pages 13 / 13 each, 2 stage C pages 12 / 12 (Edge); Chrome EMR01 13 / 13, EMC01 12 / 12 |
| Disclosure audit, 18 html files | 0 findings |
| E27b | ROI viewer 11 / 11; slab 16 / 16; −950 outline 17,814 pixels, 0 differ |
| Page sizes | 47.8–249.8 MB (median 95.7) |

### 3.7 Other Phase 4 items (earlier this phase; numbers in the cited docs)

| Item | Result | Doc |
|---|---|---|
| Statistics audit, multiplicity (EM6b) | Family of 7. COLIPRI − LAA-950 AUROC difference: unadjusted CI lower bound +0.009; Bonferroni CI −0.033 to +0.269; Holm p 0.17. **No superiority claim** | 19 |
| Cohort C exposure audit (EM13) | 726 never-imaged pool: 0 image files, 0 predictions; report text read for 542; report label written for 667. The 184-patient subset is image- and text-clean but not label-clean (170 labels in a study table). Not held out until the lead approves | 26 |
| Active pipeline | `configs/emphysema_active_pipeline_v1_1.json`: MedGemma removed; NV-Reason-CT presence only; coverage flag added | 27, 11 |
| External datasets | NLST: COLIPRI pre-trained on it; NV-Reason-CT initialised from COLIPRI; one random kernel per acquisition. **NLST is not independent validation.** Verified vs unverified items listed; recommendation COPDGene and MESA first; no restricted download | 25 |
| MedGemma wording | PX06: "present" on all 144; PX07: affirmative to both framings; all-black controls gave the same answers. No generalisation beyond these conditions | 22, 10 |

### Missing data and exclusions (all experiments)

| Where | Excluded / missing | Why |
|---|---|---|
| EM16 | 298 unknown | no full lung mask |
| EM16 | 2 invalid | mask screen failed (case068_a_3, case059_a_2) |
| EM18 | case059_a_2 from B / C | pre-set mask rule |
| EM12 arms B / C | case005 | mapping not validated |
| EM12 Siemens stratum | 22 pairs only | sample composition |

---

## 4. Visual evidence

| Item | File | Status |
|---|---|---|
| EM12 Bland–Altman, 3 arms (chart) | `figures/EM12_bland_altman_laa950_arms.png` | in package (no patient image) |
| EM17 margin vs texture (chart) | `figures/em17_margin_vs_texture.png` | in package (no patient image) |
| case068_a_3 axial / coronal / sagittal + slice profiles | `runs/EM15_case068a3_investigation_20261221/*.png` | **prepared, pending approval** |
| case059_a_2 coronal | `runs/EM15_case059a2_check/coronal.png` | **prepared, pending approval** |
| v1.5 reader interface: stage A open / form / mark; stage C open / form | `runs/V14_study_test_EMR01_edge_igpu_20261221_190333/{open,form,mark_axial25}.png`, `runs/V14_study_test_EMC01_edge_igpu_20261221_191222/{open,form,mark_axial25}.png` | **prepared, pending approval** |
| Coverage crops (model input vs lung) | not yet rendered | proposed |

---

## 5. Raw model behaviour (NV-Reason-CT, EM12)

- Raw P2 / P7 JSON and full raw texts for 6 pairs (the 4 changed pairs, case082 and case026) are in `raw_model_responses/nvreason/`.
- Image selection: the model's own 3D input, unchanged.
- Parser: px05_reader_v3 (first line).
- Reference: none. The report label is listed for the study team only.

| Pair | Recon | P2 raw first line | Parsed | P7 raw first line | Parsed P7 | Discrepancy |
|---|---|---|---|---|---|---|
| *4 individual-scan row(s) withheld (D5)* |

Pattern across the 90 new scans:
- P7 = "mild" on 85;
- of those 85, P2 = "no" on 68.

The post-processed presence (P2) must not be read without this: the same model, same scan, same session gives a severity grade that contradicts its own presence answer in most scans.

---

## 6. Interpretation

**Observed results:**
- The LAA-950 gap between reconstructions (+9 points, 60 of 60 sharp higher) is unchanged when the lung region is fixed (arms B, C).
- COLIPRI shifts +0.22 dev SD; CT-CLIP +0.01.
- Rank association is high for both (Spearman 0.961, 0.978), and so is absolute agreement (ICC(A,1) 0.937, 0.976). For LAA-950: Spearman 0.785, ICC(A,1) 0.123.
- COLIPRI's margin rises with unsharp masking in a dose-dependent way; added noise does not move it.
- COLIPRI and CT-CLIP lose large parts of the lung on 3 of 227 reliable-mask scans.
- B and C restore coverage but shift scores even on fully covered scans.

**Supported conclusions:**
- The LAA-950 reconstruction gap persists when the lung region is held fixed (arms B and C). This does not exclude every possible segmentation-related effect. [Phase 5 wording correction.]
- In the 22 Siemens same-geometry pairs, the gap is attributable to the kernel.
- COLIPRI's sensitivity to reconstruction is smaller than LAA-950's in development-SD units but not zero, and it is plausibly linked to edge-enhancing texture (EM17).
- The models' fixed crops can silently exclude upper or lower lobes; a whole-lung reading of such outputs is misleading without a coverage flag.

**Possible explanations, not tested:**
- The sharp kernel's noise pushes lung voxels below −950 HU (supported by the 2 mm erosion and noise results but not tested causally).
- COLIPRI's 2 mm resampling removes much of the texture difference (ratio 2.29 → 1.39), which would explain why COLIPRI moves less than LAA-950.

**Unverified hypotheses:**
- That B (lung-centred) gives a more accurate signal. It changes scores even without coverage change (context effect), and the increase on the one badly cut scan is not supported by a reference.

**Unexpected findings:**
- The 644 mm mask from stacked acquisitions (case068_a_3).
- NV-Reason-CT P7 grading "mild" almost everywhere.
- CT-CLIP's consistent upward shift under C.
- The existing-15 subgroup's larger COLIPRI shift (+0.52 vs +0.18).

**Alternative interpretations:**
- High ICC for the models may reflect that most pairs are report-negative (48 of 60): stability among negatives is easy.
- Agreement is not correctness.

**Negative findings, within tested conditions:**
- No consistent CT-CLIP response to any of the EM17 transformations beyond ±0.16 SD (medians).
- That is **not** evidence that CT-CLIP ignores texture.

---

## 7. Implementation and QA

**Files added or changed this phase (all uncommitted):**
- Package:
  - `src/lung_ct/emphysema/coverage.py` (new);
  - `src/lung_ct/emphysema/active.py` (pipeline v1_1);
  - `src/lung_ct/qc/laterality.py` (`display_laterality`).
- Scripts:
  - new: `scripts/model_input_windows.py`, `scripts/emphysema_coverage_audit.py`, `scripts/emphysema_preproc_experiments.py` (prepare-em18 / prepare-em17 / encode / analyse / texture), `scripts/summarise_page_qa.py`;
  - changed: `scripts/emphysema_cohortB_robustness.py` (models stage, stratum fix), `scripts/test_seg_viewer.py`, `scripts/emphysema_clip_scores.py`, `scripts/agent_classify.py` (path fix);
  - superseded: `scripts/emphysema_model_coverage.py` (EM14).
- Configs:
  - `configs/emphysema_active_pipeline_v1_1.json`;
  - `configs/scan_quality_flags_v1.json`.
- Docs: 10, 11, 20, 22, 25, 28, 28a, 29, 30, 31, 32, 33; REVIEW_PAGE_FORMAT change log (v1.5 proposed); `docs/CHECKPOINT_REPORT_STANDARD.md`.
- Tests:
  - `tests/test_emphysema_coverage.py` (15);
  - `tests/test_laterality.py` (+8).

**Tests:** full suite **505 passed, 4 xfailed, 0 failed** (`runs/test_logs/pytest_phase4.log`; the previous full run was 466 passed).

**Known defects and open QA issues:**
- case059_a_2 unresolved.
- case029 timeout cause is probable, not proven.
- Low-end hardware not tested.
- NV-Reason-CT P7 parser does not read "severe" or "no emphysema" (frozen parser not changed).
- EM17 model-grid texture is approximated.

**Resource failures:**
- First TR02 classifier run failed on a path outside the repository (fixed; rerun 90 of 90 ok).
- case029 timeout under concurrent GPU load.

**Jobs:** none running. The LIDC job stays paused.

**Changes made without explicit approval (decisions log, doc 11 items 20–33):**
- form v1.1 stage C definition;
- audit allow-list;
- `--score-wording` flag;
- Cohort B rules;
- exposure classes;
- presence schema;
- multiplicity family;
- laterality test method;
- crop-coverage handling;
- EM12 stratum fix;
- EM12 classifier values for the existing 30 scans from earlier P3 runs;
- EM17 texture approximation.

---

## 8. Limitations

1. **Training-data overlap:**
   - COLIPRI is trained on CT-RATE training reports (same hospital) and pre-trained on NLST;
   - the CT-RATE validation split is COLIPRI's published test set;
   - NV-Reason-CT is initialised from COLIPRI.
   - Nothing in CT-RATE is external validation for these models.
2. **Leakage and exposure:** Cohort C is image-clean but not label-clean (doc 26).
3. **Reference standard:**
   - report-derived labels only;
   - no physician annotation for Cohort B;
   - one reader's opinions in earlier phases.
4. **Sample size:**
   - EM12 has 60 pairs with 12 report-positive;
   - EM17 has 6 pairs; EM18 has 12 scans.
5. **Acquisition variability:**
   - Philips pairs change kernel and geometry together;
   - same acquisition is "probable" (no UIDs);
   - Siemens n = 22.
6. **Preprocessing:**
   - coverage is unknown for 298 of 527 scored scans;
   - lung-centred input changes scores through context.
7. **Models:**
   - zero-shot, uncalibrated scores;
   - NV-Reason-CT gives contradictory severity.
8. **Statistics:**
   - descriptive and unadjusted across many strata;
   - EM6b Holm correction removes the only nominal COLIPRI advantage.
9. **Confounders:** report-negative majority, scanner and manufacturer, contrast phase (all Cohort B non-contrast measured; doc 21).

---

## 9. Decisions requiring approval

| # | Decision | Options | Recommendation | Rationale | Effort / GPU | Risk if acting | Risk if not |
|---|---|---|---|---|---|---|---|
| 1 | Crop rule for COLIPRI / CT-CLIP | (a) keep original + coverage flag; (b) lung-centred B; (c) lung-fit C | **(a) now**; run the expanded A-vs-B comparison before deciding | B and C change scores on fully covered scans (EM18) | none for (a) | (b)/(c) introduce context/scale shifts | partial scans shown as whole-lung without the flag |
| 2 | Segment the ~300 scored scans without lung masks | yes / no | **yes** | turns "unknown" coverage into measured coverage; also needed for decision 3 | 8–9 GPU h, ~0 human | GPU time | unknown coverage stays on 57 % of scored scans |
| 3 | Expanded EM18 comparison (278 dev scans, A vs B; C separate) | run / do not run | **run after 2** | only way to see whether B changes discrimination | ~1 GPU h after segmentation | more development analyses (multiplicity) | crop decision without evidence |
| 4 | case068_a_3 split fix | split by detected junction (label-independent) / exclude | **exclude now**, split later if needed | one scan; fix is simple but needs its own test | 1 h | low | low |
| 5 | case059_a_2 investigation | inspect source DICOM metadata / exclude | **investigate** (it is in the EM6 dev set) | suspected spacing error affects densitometry | 1–2 h | low | a wrong dev scan stays in AUROCs |
| 6 | Page format v1.5 final approval | approve / revise | lead's call after screenshots (pending approval) | QA and disclosure audit passed | — | — | pilot cannot start |
| 7 | External dataset | COPDGene + MESA first / other | **COPDGene and MESA jointly** (doc 25) | independent of CT-RATE / NLST; reader-scored emphysema exists | access applications (weeks) | data-use obligations | no independent validation |
| 8 | NV-Reason-CT P7 | drop P7 from any reader-facing view / keep as raw only | **drop from views; keep raw for research** | contradicts P2 in ~78 % of scans | none | — | misleading severity |

Work does not continue past this checkpoint without authorisation.

---

## 10. Final verification

| Check | Done |
|---|---|
| Numbers in §3 checked against run files (`stats_quant.json`, `stats_models.json`, `results.csv`, `texture_metrics.csv`, `summary.json`, QA logs) | yes, re-read from files while writing |
| Denominators stated for every rate | yes |
| Consistency with earlier checkpoints | EM12 existing-15 = EM7 exactly (LAA-950, COLIPRI, CT-CLIP Spearman / ICC) |
| Historical statements corrected | MedGemma wording (doc 22 line 42, doc 10 item 19); EM14 marked superseded; doc 11 item 29 updated |
| Completed vs proposed | completed: EM12, EM15, EM16, EM17, EM18 feasibility, laterality, QA. Proposed only: decisions 1–8 |
| Remaining blockers | lead approvals in §9; case059_a_2 unresolved |
