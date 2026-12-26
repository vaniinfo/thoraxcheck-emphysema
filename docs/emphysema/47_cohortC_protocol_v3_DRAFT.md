# 47 Cohort C internal evaluation protocol — v3 DRAFT

Phase 7 brief §3–§4. **Status: DRAFT v3 for review. Not frozen. Not started.** No Cohort C image has been downloaded, no model has been run on any Cohort C patient, and no Cohort C label has been opened.

- **Supersedes** v2 (doc 45, kept unchanged).
- **Supervisor decisions applied (Phase 7, approved in principle):**
  - populations 726 / 184;
  - primary endpoint: the COLIPRI PX04 margin AUROC;
  - comparators: CT-CLIP and LAA-950;
  - original preprocessing; frozen thresholds and prompts;
  - label-independent QA;
  - predictions hashed before the labels are joined;
  - **option A: NV-Reason-CT removed.**
- **Companion documents:**
  - resource estimates and the label-source verification: doc 48;
  - exposure evidence: doc 26 and `runs/EM13_cohortC_exposure_20261221_192410/`.
- **Name:** "Cohort C internal evaluation". It is **not** an untouched held-out test set and **not** external validation.

## Changes from v2

| § | Change |
|---|---|
| 1 | NV-Reason-CT removed (option A). Its earlier results stay as exploratory evidence of model limitations. |
| 2 | Exposure wording follows the audit, without categorical claims. |
| 3 | The label source and linkage are verified from documentation and development artifacts; missing and conflicting labels have prespecified handling. |
| 7 | Complete-case estimates plus pessimistic and optimistic bounds, with exact score assignment and tie rules. |
| 8 | Bootstrap method, single-class handling, paired bootstrap, the p-value formula, Holm, and the status of the CIs specified. |
| 10 | Defect classes and the stop-and-report rule. |
| 4a | Engineering prerequisites: label-free fetch and QCT, label-join-only access, resumability, TMP on D:. |
| 12 | Resource estimates (doc 48) and segmentation scope decision. |

## 1. Populations, unit and methods

| Role | Patients | Definition |
|---|---|---|
| **Primary population** | **726** | CT-RATE validation patients never imaged, listed or measured by this project (selected from file lists only) |
| **Sensitivity subset** | **184** | the 726 minus the 542 whose report passage was read programmatically in PT01 set D |

- **Expected report-positive patients**, from the **development** prevalence of 11.5 % (no Cohort C label read): about 84 of 726 (AUROC 95 % CI half-width about ±0.06–0.07) and about 21 of 184 (about ±0.12).
- **One scan per patient**, drawn before download from the CT-RATE file list by seeded random choice among the patient's volumes. The seed is fixed at freeze. No label, report, kernel or quality is used.
- **Unit of analysis:** the patient.
- **Methods evaluated:**
  - COLIPRI PX04 margin (primary);
  - CT-CLIP PX04 margin;
  - LAA-950 (quantitative CT);
  - COLIPRI TR02 classifier at its frozen cut-off (descriptive).
- **Removed:** NV-Reason-CT (any prompt) is not run and not analysed. Its earlier development and Cohort B results are kept as exploratory evidence of model limitations: format not followed, 81 % raw cross-prompt contradiction, a severity grade that is not usable.

## 2. Exposure disclosure (printed with every result)

| Exposure | Extent (EM13 exposure audit) | Effect |
|---|---|---|
| Report text | 542 of 726: one Findings passage each, embedded as a COLIPRI prompt anchor in PT01 set D (not adopted). None of the 184. | the primary population is not report-text-clean; the 184 are |
| Report-derived labels | 667 of 726 (170 of the 184) have their label written in internal candidate tables (EM7 / EM11) | not label-clean |
| Use of individual labels | **No documented use of individual Cohort C labels for model or threshold selection was identified in the exposure audit.** The audit cannot prove that no individual label was ever seen. | residual risk stated |
| Aggregate label knowledge | the label prevalence of the whole validation split (about 11–12 %) is known; EM7 aggregate counts informed keeping the pool aside | cannot be undone |
| Exploratory experiments | prompts, the parser and preprocessing were developed on the development set from the same split and hospital; PT01 used pool report text as anchors | development choices are not independent of CT-RATE |
| Model developers | the CT-RATE validation split is COLIPRI's published test set; the CT-CLIP authors chose their prompt on it | results are comparable to, not independent of, published numbers |

Required wording: "internal, partly exposed evaluation against report-derived labels; not external validation; not an untouched held-out set."

## 3. Reference labels

**Source:** the CT-RATE emphysema labels. They come from a text classifier (RadBERT-RoBERTa, fine-tuned on manually labelled reports) applied to each report, as distributed with the dataset. They are labels per volume.
- Verification from documentation and development artifacts only: doc 48 Part 2.
- No Cohort C label was opened for this protocol.
- They are not image annotations; report-negative is not disease-free.

**Linkage:** volume name `<split>_<patient>_<letter>_<n>`. The label row is matched by the exact volume name of the drawn scan, and the patient key is the `<split>_<patient>` prefix.

**Prespecified handling:**

| Situation | Rule |
|---|---|
| Label row for the drawn volume missing | Exclude from label-dependent analyses; count and report it. It is not imputed. |
| Label value not 0/1 (blank, other) | As missing |
| The patient's other volumes carry a different label (conflict) | The drawn volume's own label is used (decided before unblinding, label-independent). After unblinding, the number of conflicting patients is reported. A sensitivity analysis excludes them. |
| Duplicate rows for one volume | If identical, use one. If different, treat as missing and report. |

(Doc 48 Part 2 gives the conflict frequency observed in development data, which motivates the sensitivity analysis.)

## 4. Frozen before any download (hashes in a freeze run, as for D3)

| Item | Candidate to freeze (current SHA-256 prefix) |
|---|---|
| COLIPRI | microsoft/colipri revision 892e42ec, colipri 0.1.3, default (original) preprocessing |
| CT-CLIP | CT-CLIP_v2.pt (base, zero-shot) with the PX04 loader; weight hash recorded at freeze |
| Prompts | `configs/emphysema_clip_prompts_v1.json` (ddf050ef…), PX04 ens_embed, target "emphysema" |
| COLIPRI TR02 classifier | `configs/colipri_ct_v1.json` pair; cut-off p ≥ 0.9890375 |
| Quantitative CT | `configs/emphysema_quant_v1.json` (4756f85e…), EM1 engine; LAA-950 |
| Segmentation | TotalSegmentator 2.18.0; **scope to decide (doc 48 §1.2): S2 recommended** — `total` 9 ROI (lobes, trachea, heart, liver, aorta) + `lung_vessels` (airways), as EM1 was developed; S1 (lobes + trachea only) would silently drop EM1's airway exclusion and the aorta noise measure and would not support the heart/liver laterality check; mask reliability screen (doc 39) |
| QA | coverage classes (doc 39; engineering QA definitions); `configs/scan_quality_flags_v2.json` (64c3d7ac…) |
| Pipeline config | `configs/emphysema_active_pipeline_v1_1.json` (0c428f59…), with NV-Reason-CT disabled for this run |
| Analysis code | new `scripts/emphysema_cohortC_eval.py`, tested on synthetic data and hashed |
| CT-RATE revision | **one dataset snapshot pinned for both volumes and labels** (development used volume snapshot 7d13bc33… and a label snapshot 546640db…; doc 48 §2.1) |
| This protocol | its hash after approval |

## 4a. Engineering required before freeze (found in Phase 7, doc 48 §1.4)

These are prerequisites. Without them the blinding of §10 and resumable execution cannot be guaranteed.

1. **Label-free fetch.** `scripts/ctrate_fetch.py` currently writes report text and labels into `cases.json` at download time. Cohort C needs a mode that records only volume name, hash and geometry.
2. **Label-free QCT.** `scripts/emphysema_quant.py` copies the CT-RATE label and reader exports into each per-scan record (`reference_context_not_used_in_calculation`). This must be disabled for Cohort C, and tested.
3. **Label join as the only label access.** The analysis script reads `valid_predicted_labels.csv` only in its label-join stage, after the output hashes are recorded. The run records an access log.
4. **Resumability.**
   - Segmentation should skip cases with a valid per-case manifest and a matching CT hash; currently it reruns and deletes earlier outputs.
   - QCT should resume into one run directory.
   - These changes are tested on development scans before freeze.
5. **Temporary files on D:.** `TMP` / `TEMP` currently point to C: (65 GB free). They must point to D: for the run.

Each change is a code change made and tested before the freeze run. It is not a deviation.

## 5. Label-independent exclusions (decided and hashed before the label join)

1. Download or decompression failure, or a file hash mismatch.
2. Intensity not in HU.
3. Laterality cannot be verified.
4. Geometry cannot be established (doc 34 rules).
5. For LAA-950 only: an unreliable lung mask.

Partial coverage is flagged, not excluded.

## 6. Endpoints

- **Primary:** report-label AUROC of the COLIPRI PX04 margin in the 726, complete case, with a 95 % CI (§8).
- **Key secondary family** (multiplicity-controlled by Holm, §8):
  - COLIPRI − LAA-950;
  - CT-CLIP − LAA-950;
  - COLIPRI − CT-CLIP.

  These are paired AUROC differences.
- **Secondary, estimates without testing:**
  - CT-CLIP AUROC; LAA-950 AUROC (all scans, and soft kernel only);
  - TR02 classifier sensitivity and specificity at the frozen cut-off (Wilson 95 % CIs);
  - AUROC by kernel class and by manufacturer group;
  - coverage class counts per model.

AUROC here is **report-label discrimination**, not diagnostic accuracy. No new threshold, no fusion score, and no superiority claim beyond the key-family test.

## 7. Missing data: complete case and bounds

**Failure reporting:**
- A flow table: drawn → downloaded → QC passed → segmented → scored per method → label available → analysed.
- Counts and reasons at every step, **per method**.
- The failure rate per method, with a Wilson CI.

**Paired-comparison eligibility:** a patient enters a paired difference only if both methods have an output and the label is available. The number of eligible patients is reported for each pair.

**Estimates reported for each method:**

| Estimate | Definition |
|---|---|
| Complete case (primary) | patients with an output and a label |
| **Pessimistic bound** | every patient with a label but a failed output is included. A failed **report-positive** patient gets a score below every observed score; a failed **report-negative** patient gets a score above every observed score. |
| **Optimistic bound** | the reverse: failed positives score above every observed score; failed negatives below. |

**Tie rules for the bounds** (Mann–Whitney AUROC; a tie between a positive and a negative counts ½):
- A failed patient never ties an observed score, because the assigned values lie strictly outside the observed range.
- A failed positive against a failed negative counts **0** in the pessimistic bound and **1** in the optimistic bound. That is, the assigned values are ordered, not tied.
- Ties among failed patients of the same class do not affect AUROC.
- Ties among observed scores keep the standard ½.

**Other bounds:**
- **TR02 classifier:** failures are counted as wrong calls (pessimistic) or correct calls (optimistic).
- **Paired differences:** the range runs from (method 1 pessimistic − method 2 optimistic) to (method 1 optimistic − method 2 pessimistic), each over the patients with a label.

The bounds are **sensitivity analyses, not observed performance**, and are labelled so in every table. If any method fails on more than 5 % of patients, its complete-case result is labelled "at risk of bias" and the bounds are shown beside it.

## 8. Statistical methods

- **Bootstrap:**
  - patient-level, **stratified by reference label**: positives and negatives are resampled separately with replacement, keeping their counts;
  - B = 10,000;
  - seed fixed at freeze;
  - percentile intervals.
- **Single-class resamples:** stratification guarantees both classes in every resample, so a single-class resample cannot occur. If a population has no positives or no negatives (e.g. after exclusions), the AUROC is reported as undefined and no interval is given.
- **Paired bootstrap:** each resample draws one set of patients from the paired-eligible set, and both methods' AUROCs and their difference are computed on that same set. The difference CI is the percentile interval of the resampled differences.
- **Bootstrap p-value** (two-sided, H0: difference = 0), from the B resampled differences Δ*:

  p = min(1, 2 × min[(1 + #{Δ* ≤ 0}) / (B + 1), (1 + #{Δ* ≥ 0}) / (B + 1)])
- **Holm adjustment** over the three key-family p-values at family-wise α = 0.05. A key-family difference is called statistically significant only if its **Holm-adjusted p < 0.05**.
- **Confidence intervals:**
  - all reported 95 % CIs are **unadjusted** and labelled "unadjusted 95 % CI";
  - for the key family, Bonferroni-adjusted 98.33 % CIs are also reported as a conservative simultaneous companion;
  - **unadjusted CIs are never used to claim multiplicity-controlled significance**.
- **Everything outside the key family** is descriptive with unadjusted CIs, and no subgroup result is claimed as a finding.

## 9. Sensitivity analyses (prespecified)

1. The 184 subset.
2. Excluding scans partially covered under the original preprocessing (per model).
3. Excluding scans with a geometry or acquisition-truncation flag.
4. Pessimistic and optimistic bounds (§7).
5. Excluding patients with label conflicts across their volumes (§3).

## 10. Defect handling and provenance

**Provenance:**
- The frozen outputs, logs and manifests of the original run are never edited or deleted.
- Corrections are new runs in new folders that refer to the original.

| Class | Examples | Action |
|---|---|---|
| **Recoverable technical failure** | crash, out-of-memory, interrupted download, I/O error, before the label join | rerun the affected cases with identical frozen code and config; log each rerun; report counts |
| **Minor protocol deviation** | a logging field not saved; a plot made differently; a timing not recorded; no effect on any estimate | continue; list it in the deviations section with its effect ("none on estimates") |
| **Material implementation defect** | wrong preprocessing, wrong model revision or prompt, label misalignment, a coding error in AUROC or the bootstrap, an exclusion applied using labels | **stop**; document the defect and every affected result; preserve the original run unchanged; request the lead's approval for a correction; run the correction as a new, separately reported analysis. Known-invalid outputs are never presented as valid primary findings, and results are never silently replaced. |

The label join refuses to run unless the output hashes are recorded. After unblinding, Cohort C is "used": no prompt, threshold, preprocessing or model choice may be tuned on it, and any further analysis is labelled post hoc.

## 11. Reporting

- Report the flow table, all estimates, bounds, deviations and defects.
- Include the exposure disclosure of §2 and the required wording.
- Report results whatever their direction.

## 12. Resources (doc 48)

Doc 48 has the assumptions and sources. Summary (optimistic / expected / conservative, segmentation scope S2):

| Item | Optimistic | Expected | Conservative |
|---|---|---|---|
| Download | 91 GB | 94 GB | 108 GB |
| Storage as fetched (original + converted) | 185 GB | 191 GB | 219 GB |
| GPU hours (segmentation S2 + COLIPRI + CT-CLIP) | 17.1 | 19.4 | 28.0 |
| Total runtime if strictly serial | 26 h | 38 h | 57 h |

- **Memory:** peak GPU memory about 6 GB of 24 GB. Peak system RAM was measured at 7.7 GB (QCT); segmentation and CT-CLIP RAM were not recorded and are estimated at under 32 GB of 128 GB.
- **Disk:** plan for at least 300 GB free on D: (6.0 TB free at estimate time).
- **Cheaper scope:** with S1 instead of S2, total GPU hours are 7.1–10.8.
- **Recovery:** resumability needs §4a item 4.

## 13. Before execution

1. The lead approves v3. Then the freeze run records the hashes.
2. Separate authorisation for the download (CT-RATE is gated; size and source go in the run manifest; storage under `<datasets>/ct_rate/`).
3. GPU stages run one at a time.
4. Execution itself needs explicit authorisation. It is **not** authorised in Phase 7.
