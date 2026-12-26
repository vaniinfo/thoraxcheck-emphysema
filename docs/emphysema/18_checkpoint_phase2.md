# Emphysema research: Phase 2 checkpoint (2026-12-21)

This report answers the lead's "Phase 0/1 Review and Phase 2 Authorization" brief, section 13.

- **Stopping point:** before fine-tuning, before any final-test evaluation, and before any clinical claim.
- **Nothing sent:** nothing went to readers, no external service received any image, mask or report, and nothing is committed.

## 1. Completed work, by brief section

| § | Item | Where | State |
|---|---|---|---|
| 2 | Minimal-case investigation: axial / coronal / sagittal views, lobar table, histograms, threshold curves, overlays, regional measures, candidate explanations with evidence for and against | doc 15, local run EM5 | done; no explanation assigned; location unverified |
| 3 | 6 % rule: inventory, isolation as a named legacy baseline, tests | doc 12, `src/lung_ct/emphysema/legacy.py` | done in the new pipeline; reader pages still quote it (needs v3_14) |
| 4 | Technical audit, QIBA profile verified (Stage 2 Consensus, 2020-09-04), regression tests for both pilot QC fixes | docs 13, 05b; `runs/EM2_audit_pilot11_v2_20261221_121742` | done |
| 5 | Physician cohort: 60 unique patients, 5 × 12, manifest apart from reader files, reserve and development sets | doc 14, `runs/EM3_cohort_20261221_130429` | selected; not sent |
| 6 | Fleischner review form (definitions verified), blinded stage then AI-assisted stage, region marks for a subset | docs 03, 03a, 08; `configs/emphysema_review_form_v0_draft.json` | DRAFT; needs approval (format change) |
| 7 | Model register, capability and overlap matrix | 06, 06b, 02b | done |
| 7.1 | CLIP zero-shot, paired prompts, 7 targets, raw scores kept, development-only selection | PX04 PLAN / RESULT | done |
| 7.2 | Generative feasibility, image-only, predefined strategies | PX05 PLAN / RESULT | done (12 development scans + 30 reconstruction scans) |
| 7.2 | Evidence-guided selection | — | not started (PX06 needs a plan) |
| 8 | Minimal-emphysema track | docs 15, PX04, PX05 | done for whole-lung, lobar, regional, CLIP, native 3D and uniform-sample models |
| 9 | Reconstruction robustness (15 pairs) | doc 16, EM4 | done; descriptive |
| 10 | The extra report-positive scans: QC first, one scan kept out, raw outputs kept | doc 17 | done (15/15) |
| 11 | RQ1–RQ6 in the protocol | 07 v0.2 | done |
| 12 | Literature: 31 sources re-checked, access level labelled, quotes checked, expanded searches logged, no "first" claim | 01 (corrections), 01b (41 new), 02 | done |

## 2. Measured results (exploratory)

| Question | Result |
|---|---|
| Minimal case: whole-lung LAA-950 | 0.015 % (LAA-910 0.98 %). No lobe, third or 20 mm block reaches 1 %. Largest cluster below −950 is 3.1 mm |
| Do models flag the minimal case? | CT-CLIP: no (lower than 78 % of report-negatives). COLIPRI: no (61 %). NV-Reason-CT: no, spontaneously or asked. MedGemma: says yes, but says yes to every scan |
| Presence vs report label (development, 278 patients / 32 positive) | COLIPRI AUROC 0.827, CT-CLIP 0.751, LAA-950 0.704 (soft only 0.755) |
| Subtype / distribution prompts | fewer than 10 report positives each; CLIP subtype scores track the presence score (Spearman 0.83–0.99) |
| Sharp vs soft, same acquisition (15 pairs) | LAA-950 +8.6 points median on the sharp reconstruction, 15/15 pairs. CLIP scores shift ≤ 0.5 development SD. NV-Reason-CT gives the same yes/no on sharp and soft in 15/15 pairs |
| Extra report-positive scans | 8 of 9 soft scans have LAA-950 below 2 %. The only checklist "present" comes from the legacy 6 % rule (one scan). NV-Reason-CT says present on 9/15 |
| LVLM feasibility | NV-Reason-CT: readable, 1 truncated answer in 96, 12.5 GB, 5–39 s per answer. MedGemma: 14/96 truncated, 17.4 GB, ~25 s per answer, agrees with every emphysema question. Fleischner grade prompt uninformative in both |

## 3. What remains exploratory

Everything in section 2. In particular:
- Every AUROC uses report-derived labels from the hospital whose reports trained the CLIP models.
- The minimal-case finding is one case.
- The reconstruction comparison is n = 15 and descriptive.
- No result has a physician reference beyond the 4 RS01 scans.

## 4. Failures and problems (all reported, none dropped)

| Item | What happened | Effect |
|---|---|---|
| Source voxel check | 6 of 11 pilot sources not on disk; HF_TOKEN not set | audit NOT_CHECKED for those 6 |
| Airway lumen check | WARN on 9/11 scans: the expectation (median < −900 HU) was too strict for a mask that includes the walls | documented, not changed |
| Cohort pool | 5 scans failed QC (HU or laterality not established) | listed in `excluded.csv` |
| PX05 answer reader | "Yes." not recognised; 4 answers read as unreadable | fixed and re-read from saved raw text; logged |
| MedGemma truncation | 14/96 answers hit the token limit, mostly repeated sentences | reported; raw kept |
| Kernel note missing | case066_a_1 had no QC kernel note | kernel read from metadata; regression test added |

## 5. Missing annotations

- **No physician annotation exists** for any cohort, reserve or development patient, and none for subtype, distribution or location anywhere.
- **The one minimal case has no region mark.**
- **Subtype references are report mentions:** 0 centrilobular and 0 panlobular in development.

## 6. Overlap risks

- **CT-CLIP, COLIPRI and NV-Reason-CT:** trained on the CT-RATE training split.
  - Validation-patient overlap is Ruled out by the authors' statements.
  - The same hospital, report style and label extractor are Confirmed.
  - The CT-CLIP prompt was chosen on the validation split.
- **MedGemma:** the documents conflict; patient-level overlap is Unknown.
- **calib400:** its confirm half was used in TR02, so it is not untouched held-out data. 52 of the 60 cohort patients are calib400 patients.

## 7. Acquisition limitations

- No scan is known to meet the QIBA 1.0 mm criterion. Slice thickness is inferred (1.5 mm) or unknown.
- Our soft kernels are not on QIBA's smooth list.
- Inspiration level is not recorded.
- The cohort is 55 soft / 5 sharp, and 18 of 60 are flagged for poor inflation (fast-mode proxy).
- Sharp-kernel LAA-950 is not comparable with soft; there is no correction.

## 8. Decisions made without explicit guidance (please confirm or change)

1. **Cohort exclusions:** patients whose pages readers already saw (50) and patients used in this phase's experiments (15). Each scan's local full-mode version is preferred.
2. **Strata:** tertiles of whole-lung LAA-950 within each report-label group. Tertiles are used for sampling only.
3. **Reserve:** 60 seeded-random patients. Development: everything else eligible (278).
4. **CLIP primary form:** ens_embed fixed in advance. Subtype references are regex mentions in report text, interpreted only with ≥ 10 positives.
5. **EM5 regional measures are my own:** thirds, 20 mm blocks (≥ 50 % valid lung), and 26-connected clusters at −950 and −910.
6. **EM4 pair types:** split into "kernel only" and "kernel + geometry". Model shifts are scaled by the development-set SD.
7. **Extra scans pipeline:** for the extra scans, step 1 was skipped because masks existed. They were re-scored with v3_13; no pages were sent.
8. **PX05 reader fix:** applied after the run, from raw text, with the change logged.

## 9. Blockers

| Blocker | Unblocks |
|---|---|
| Physician grading of the EM3 cohort | every accuracy question (RQ1–RQ6) |
| Approval of the review form | the blinded reading (it is a format change under REVIEW_PAGE_FORMAT.md) |
| HF_TOKEN | the 6 source checks and the sharp reconstruction of the minimal case |
| checklist_v3_14 | removing the 6 % text from reader pages |

## 10. Proposed next steps (none started)

1. Approve or edit the review form and the region-mark subset. Then build the blinded cohort pages with `build_viewer_page.py`.
2. Approve checklist_v3_14 (no 6 % rule).
3. Write the PX06 plan (evidence-guided slice selection), frozen before running.
4. Decide whether to add sharp-kernel patients to the cohort.
5. Run full-mode segmentation on the 52 calib400 cohort scans, so cohort densitometry uses the same masks as the local scans.
