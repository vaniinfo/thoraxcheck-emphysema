# 45 Cohort C internal evaluation protocol — revised DRAFT v2

Phase 6 brief §8. **Status: SUPERSEDED by v3 (doc 47, Phase 7). Kept unchanged below for provenance.** Original status: DRAFT for review. Not frozen. Not started. No Cohort C image has been downloaded and no model has been run on any Cohort C patient.
- Supersedes the draft in doc 37 §4 (kept unchanged for provenance). Exposure evidence: doc 26 and `runs/EM13_cohortC_exposure_20261221_192410/`.
- **Name:** "Cohort C internal evaluation". It is **not** an untouched held-out test set and **not** external validation.

## 1. Populations

| Role | Patients | Definition |
|---|---|---|
| **Primary population** | **726** | CT-RATE validation patients never imaged, listed or measured by this project (doc 21; file lists and `VolumeName` only) |
| **Sensitivity subset** | **184** | the 726 minus the 542 whose report passage was read programmatically in PT01 (set D) |

- Expected report-positive patients, using the **development** prevalence (11.5 %, EM6; no Cohort C label was read): about 84 of 726 (AUROC 95 % CI half-width about ±0.06–0.07) and about 21 of 184 (about ±0.12). The 184 support a consistency check, not a separate test.
- **One scan per patient:** chosen before download from the CT-RATE file list by a seeded random draw among the patient's volumes (seed to be fixed at freeze), as for Cohort A (doc 14). No label, report, metadata quality or kernel preference is used. Kernel is recorded, not selected.
- **Unit of analysis:** the patient (one scan each).

## 2. Exposure disclosure (to be printed with every result)

| Exposure | Extent | Effect on interpretation |
|---|---|---|
| Report text | 542 of the 726: one Findings passage each, embedded as a COLIPRI prompt anchor in PT01 set D. Set D was not adopted. None of the 184. | The primary population is not report-text-clean; the 184 subset is |
| Report-derived labels | 667 of the 726 (170 of the 184) have their label written in an internal candidate table (EM7 / EM11); no individual label was used for any decision | Not label-clean |
| Aggregate label knowledge | the study team knows the label prevalence of the whole validation split (about 11–12 %), and EM7 aggregate counts guided keeping the pool aside | Cannot be undone |
| Exploratory prompt experiments | prompts, the parser and preprocessing were developed on the development set; PT01 used pool report text as anchors (above) | Development choices are not independent of CT-RATE |
| External model-developer exposure | the CT-RATE validation split is COLIPRI's published test set, and the CT-CLIP authors chose their prompt on it | Results are comparable to, not independent of, published numbers |
| Same source | same hospital, same label pipeline (RadBERT classifier on report text) as development | Internal evaluation only |

Required wording: "internal, partly exposed evaluation against report-derived labels; not external validation; not an untouched held-out set."

## 3. Reference standard

CT-RATE report-derived emphysema labels (text classifier). They are not image annotations; report-negative is not disease-free. No physician reading of Cohort C is planned in this protocol; adding one would need a separate protocol.

## 4. Frozen before any Cohort C download (hash list in a freeze run, as for D3 in `runs/EM23_D3_protocol_freeze/`)

| Item | Candidate to freeze (current SHA-256 prefix) |
|---|---|
| COLIPRI | microsoft/colipri revision 892e42ec, colipri 0.1.3, default processor (original preprocessing, D1) |
| CT-CLIP | CT-CLIP_v2.pt (base, zero-shot) with the PX04 loader and preprocessing; weight hash to be recorded |
| Prompts | `configs/emphysema_clip_prompts_v1.json` (ddf050ef…), PX04 ens_embed, target "emphysema" |
| Development SD units | COLIPRI 0.1807, CT-CLIP 0.2614 (for change reporting only; AUROC does not need them) |
| COLIPRI condition classifier (TR02) | `configs/colipri_ct_v1.json` pair, cut-off p ≥ 0.9890375 |
| Quantitative CT | `configs/emphysema_quant_v1.json` (4756f85e…), EM1 engine; LAA-950 primary QCT measure |
| Segmentation | TotalSegmentator 2.18.0, lobes; mask reliability screen (doc 39 §2) |
| Coverage and geometry QA | coverage classes of doc 39 (engineering QA definitions); `configs/scan_quality_flags_v2.json` (64c3d7ac…) |
| Active pipeline config | `configs/emphysema_active_pipeline_v1_1.json` (0c428f59…) |
| Analysis code | a new `scripts/emphysema_cohortC_eval.py`, reviewed and hashed at freeze |
| This protocol | its hash, after approval |

Nothing on this list may change after freeze. A defect found later is reported as a deviation; the frozen run is still reported.

## 5. Label-independent exclusions (decided and hashed before labels are joined)

1. Download or decompression failure, or file hash mismatch.
2. Intensity not in HU (display-scaled) — not expected in CT-RATE, checked per scan.
3. Laterality cannot be verified.
4. Geometry cannot be established (rules of doc 34 / `scan_quality_flags_v2.json`).
5. For LAA-950 only: unreliable lung mask (doc 39 screen).

Partial coverage is **not** an exclusion: scans are kept and flagged (D1). Every exclusion is listed with its stage and reason.

## 6. Endpoints and analysis

**Primary endpoint:** report-label AUROC of the COLIPRI PX04 margin in the primary population, with a 95 % bootstrap CI (5,000 patient resamples, seed 20261221, percentile).

**Secondary (key family, multiplicity-controlled):**
1. AUROC of the CT-CLIP margin;
2. AUROC of LAA-950;
3. paired AUROC differences COLIPRI − LAA-950, CT-CLIP − LAA-950, COLIPRI − CT-CLIP (paired bootstrap CIs; Holm adjustment over these three).

**Secondary (descriptive):**
- TR02 classifier sensitivity and specificity at the frozen cut-off (Wilson CIs);
- AUROC by kernel class (soft / sharp) and by manufacturer group, with n and positives per group;
- LAA-950 AUROC on soft-kernel scans (as in development);
- coverage class counts per model.

No new threshold, no fusion score, no model ranking claim beyond the CIs, no superiority claim. Consistency, accuracy and usefulness are reported separately; a report-label AUROC is agreement with report text, not diagnostic accuracy.

## 7. Sensitivity analyses (prespecified)

1. The 184 subset (all primary and key secondary measures).
2. Excluding scans partially covered under the original preprocessing (per model).
3. Excluding scans with any geometry or acquisition truncation flag.
4. Missing outputs: worst case (a failed scan gets the least favourable score for its label) vs complete case.

## 8. Missing data and failure reporting

- A flow table: drawn → downloaded → QC passed → segmented → scored per model → analysed, with counts and reasons at every step.
- Primary analysis is complete case per method; paired comparisons use scans with both outputs; n is shown for each.
- If failures exceed 5 % for any method, the result is labelled as at risk of bias, and the worst-case analysis is shown beside it.
- No rerun after labels are joined, except a documented technical failure (crash, I/O), rerun with identical frozen code; any such rerun is reported.

## 9. Multiple-comparison policy

- One primary endpoint, no adjustment.
- The three paired differences are one family, Holm-adjusted (bootstrap p-values).
- Everything else is descriptive with unadjusted 95 % CIs, labelled as such. No subgroup result is claimed as a finding.

## 10. Preventing post-evaluation optimisation

1. Protocol, configs, code and model hashes frozen and verified at each stage.
2. Model outputs, QC results and exclusions written and hashed **before** the label-join stage. The label join is a separate scripted stage that refuses to run unless the output hashes are recorded.
3. One scripted run. All results are reported whatever their direction.
4. After unblinding, Cohort C is "used": no prompt, threshold, preprocessing or model choice may be tuned on it, and any later analysis on it is labelled post hoc.
5. Deviations are listed in the result document; the protocol file is not edited after freeze.

## 11. NV-Reason-CT presence comparator — decision needed

The Phase 4 disposition kept NV-Reason-CT presence (prompt P2, parser px05_reader_v3) as an experimental comparator whose added value was to be measured on development data.

| Option | Consequence |
|---|---|
| **A. Remove from this protocol (recommended)** | Its presence answer has been run only on small development samples (12 scans in PX05, 42 in PX08) and on the 120 Cohort B scans, not on the 278-scan development set, so no development-level report-label estimate exists to check against. 81 % raw cross-prompt contradiction (PX08). It would add a 726-scan generative-model run. |
| B. Keep as a descriptive secondary | Sensitivity/specificity of P2 presence vs report labels; invalid answers counted as failures; no effect on primary or key secondary endpoints. Needs explicit authorisation of a generative-model run. |
| C. Characterise on the development set first | A separate, authorised development run before any freeze; then decide A or B. |

Not executed in any case.

## 12. Before execution

- The lead approves this draft (and option A, B or C), then the freeze run records the hashes.
- Download needs explicit authorisation (CT-RATE is gated; size and source recorded in the run manifest; storage under `<datasets>/ct_rate/`).
- GPU stages run one at a time.
