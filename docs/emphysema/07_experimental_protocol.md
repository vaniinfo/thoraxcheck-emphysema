# Emphysema extension: research protocol (v0.4, 2026-12-21; provisional, not a registered protocol)

Status: v0.4 after the lead's Phase 3 review / Phase 4 authorization (2026-12-21): priorities revised (§0), active architecture consolidated (§1a), Cohort B frozen (doc 24), Cohort C audited (doc 26). v0.3 after the Phase 2 review; v0.2 after the Phase 0/1 review.
Phase 3 covers exploratory model experiments only.
No fine-tuning, no final test evaluation and no clinical performance claim are made. Prompt and threshold experiments
follow `docs/PROMPT_TEST_TEMPLATE.md`: the plan is frozen before scoring.

**Primary objective:** find out whether vision-language models add visual and morphological information beyond quantitative
CT (subtype, distribution, subtle disease, uncertainty), rather than giving one more emphysema score.

## 0. Research priorities from Phase 4 (v0.4; the lead's brief §16)

| Priority | RQ | Question |
|---|---|---|
| Primary | RQ1 | Does a 3D vision-language model provide complementary emphysema detection information beyond quantitative CT densitometry? |
| Primary | RQ2 | Are VLM assessments more stable across reconstruction differences while maintaining acceptable physician-referenced accuracy? |
| Secondary | RQ3 | Can quantitative and VLM evidence identify clinically meaningful disagreements requiring physician review? |
| Exploratory | RQ4 | Can regional quantitative analysis characterize physician-confirmed subtle emphysema that is poorly represented by whole-lung LAA-950? |
| Exploratory | RQ5 | What limitations do current generative medical LVLMs demonstrate when asked to detect and characterize emphysema? |

**Deferred:**
- automated subtype characterisation;
- expanded evidence-guided LVLM experiments.
Both wait until physician annotations or a more suitable model exist.

**Why the priorities changed:**
1. **Generative LVLMs did not yield usable morphology.**
   - MedGemma's presence answer followed the wording, not the image (PX07). Slice selection and evidence display changed none of its answers (PX06).
   - NV-Reason-CT ignored structured formats, and its severity grade is nearly constant (PX08).
   - So the earlier primary objective (morphology and subtype beyond quantitative CT) has no working instrument yet.
2. **No physician subtype labels exist**, and zero-shot subtype prompts were uninformative (doc 19 §7).
3. **Two questions do have usable evidence:**
   - the CLIP models' report-label discrimination and their incremental value over LAA-950 (EM6, multiplicity-adjusted in doc 19 §9);
   - reconstruction stability (EM7).
   These become the primary questions, tied to physician reference annotations.

**Mapping to v0.3:**
- The v0.3 questions below are kept unchanged as history.
- v0.3 RQ1 → v0.4 RQ1. v0.3 RQ2 → RQ2. v0.3 RQ5 → RQ3. v0.3 RQ4 → RQ4.
- v0.3 RQ3 and RQ6 → RQ5 (generative LVLM limitations); the evidence-guided selection part is deferred.

## 1. Research questions of v0.3 (superseded by §0; kept as history, Phase 3 brief §16)

The current data do not establish that any of these hypotheses is true.

| RQ | Question | What exists now (exploratory) | Needs |
|---|---|---|---|
| RQ1 Presence detection | Can 3D vision-language models provide complementary emphysema detection information beyond conventional quantitative CT? | EM6 (`19_statistical_audit.md`): on report labels, COLIPRI adds to LAA-950 out of fold (+0.142, CI 0.049–0.254); LAA-950 adds nothing measurable to COLIPRI | R1 on Cohort A (exploratory), Cohort C (frozen protocol) for any figure |
| RQ2 Reconstruction robustness | Are VLM assessments less sensitive to reconstruction differences than quantitative CT while keeping diagnostic accuracy? | EM7 (`20_reconstruction_robustness.md`): CLIP scores far more stable than LAA-950 on 15 pairs; the kernel difference survives preprocessing; stability is not correctness | Cohort B with R1 (paired reading, §7.4) |
| RQ3 Regional morphology | Does evidence-guided regional image selection improve generative LVLM recognition and characterization of emphysema? | PX06 pilot (one model, 12 development scans) | physician region marks (S6), a better slice-input model |
| RQ4 Subtle emphysema | Can regional quantitative and visual methods identify physician-confirmed subtle emphysema poorly represented by global LAA-950? | one case (EM5): no method flags it; its location is unverified | stage M marks; more physician-confirmed subtle cases |
| RQ5 Evidence combination | Does combining quantitative and visual evidence improve physician-referenced detection or identify meaningful discordance? | report-label OOF only (EM6) | R1 |
| RQ6 Prompt conditioning | How susceptible are generative LVLM assessments to diagnostic wording and supplied quantitative evidence? | PX05; PX07 (wording, framing, image-blind control); PX06 controls B–D (overlay / numbers) | R1 to judge right or wrong |

Consistency is not correctness: a model that gives the same wrong answer on both reconstructions is consistent.

## 1a. Active architecture (v0.4; Phase 4 brief §15; `configs/emphysema_active_pipeline_v1.json`, doc 27)

1. CT acquisition and segmentation QA.
2. Quantitative CT densitometry (EM1; reports burden, never a diagnosis; reconstruction-sensitive).
3. COLIPRI presence-detection candidate (exploratory report-label evidence only).
4. CT-CLIP comparative baseline.
5. NV-Reason-CT experimental presence assessment: present / absent / indeterminate / invalid response, with limitations and the raw contradiction flag.
6. Claim-specific evidence assessment (checklist v3_14: measurement shown, not deciding).
7. Physician review (form v1.1: stage A blinded, stage C paired; stage B AI-assisted needs separate approval).

**Not part of the active architecture:**
- automated severity and subtype claims;
- MedGemma for emphysema (EXPERIMENTAL — NOT SUPPORTED FOR ACTIVE ASSESSMENT);
- any integrated diagnostic confidence score.
Regional morphology and evidence-guided selection remain experimental research capabilities.

<details><summary>v0.3 target architecture (history)</summary>


Separate components, each with its own outputs and tests: (1) quantitative CT engine (EM1; reports burden, never a diagnosis);
(2) COLIPRI presence detection — **leading presence candidate on exploratory report-label AUROC, not a validated detector**;
(3) CT-CLIP comparative detection; (4) regional image selection (PX06); (5) generative LVLM interpretation — **NV-Reason-CT is
the leading generative candidate for feasibility evaluation; MedGemma stays experimental** until its failure modes are
understood (PX07); neither is used for definitive subtype or severity; (6) claim-specific evidence assessment (checklist v3_14:
measurement shown, not deciding); (7) physician review (study pages, form v1, stages A / C / B / M).

</details>

## 2. Study type

Exploratory, retrospective, one public dataset (CT-RATE validation scans, one hospital).
- **Internal test only.** CT-CLIP, COLIPRI and NV-Reason-CT were trained on the CT-RATE training split. All four models have published results on this validation split (`06b_model_capability_overlap_matrix.md`). Results here are an internal, already-reported test split, never external validation.
- **MedGemma.** Its developers state CT-RATE was not used, but their documents conflict, and patient-level overlap is Unknown.

## 3. Reference standard

| Level | Source | Use |
|---|---|---|
| R0 | CT-RATE "Emphysema" label (from report text by a RadBERT classifier); subtype and distribution mentions from report text | development signal only; "0" means "not mentioned", not "absent" |
| R1 | blinded physician reading with the Fleischner form (`08_physician_review_protocol.md`, `configs/emphysema_review_form_v0_draft.json`) | reference for every accuracy and characterisation claim |
| R2 | second independent reader; adjudication documented separately | agreement and adjudicated reference |

Today R1 exists for 4 scans from one reader, read on open pages that showed tool answers (not blinded). One of them is "present, minimal".

## 4. Cohorts (patient level; all reconstructions of a patient stay in one cohort; detail in `21_cohorts.md`)

| Cohort | Content | Use |
|---|---|---|
| A — Exploratory physician characterization cohort | 60 patients (EM3); 33 TR02 fit half, 19 TR02 confirm half, 8 local; none shown to a reader | R1 reading (blinded, stage A); exploratory characterization; **not untouched external validation** |
| B — Reconstruction robustness | 60 pairs frozen in EM11 (15 existing + 45 consecutive development pairs; probable same acquisition, confirmed sharp kernel); eligibility and analysis plan frozen in `24_cohortB_protocol.md` | RQ2; segmentation-controlled densitometry; paired physician reading later (stage C) |
| C — Candidate internal evaluation | 184 never-imaged patients without PT01 report-text use (reserved by the lead); 542 more never-imaged patients as a secondary resource. Exposure audit: `26_cohortC_exposure_audit.md` (image-clean; 170 of 184 have their report label in a study table) | only after the evaluation protocol is frozen and approved; internal, never "external" |
| EM3 RESERVE | about 60 unique patients, seeded random | untouched; later model-error enrichment |
| EM3 DEVELOPMENT | all other eligible pool patients (278 used in EM6) | prompt selection, feasibility, debugging |
| Engineering cases | reader-graded development cases, pilot scans, the 15 report-positive scans | engineering and feasibility only; report-positive ≠ confirmed |

The calib400 "confirm" half was used once (TR02). It is not an untouched held-out set.

**Cohort A is enriched and exploratory.** It cannot estimate prevalence, population sensitivity or predictive values. Sample-size
proposal for Cohort C: about 60 report-positive patients (≈ 520 at natural prevalence) for an AUROC 95 % CI of about ±0.07 (`21_cohorts.md`).

## 5. Experiments (Phase 2 and Phase 3)

| ID | What | Runs on | Status |
|---|---|---|---|
| EM1 | quantitative engine (LAA-950 strict `<`, `<=` secondary, LAA-910, threshold sweep, Perc15, lobar) | any QC-passed scan | done (pilot 11; recon pairs 30) |
| EM2 | technical audit of the engine | pilot 11 | done |
| EM3 | cohort sampling (proxy-based, no model output) | pool of local scans | see `14_physician_cohort.md` |
| EM4 / EM7 | reconstruction robustness (same acquisition, two kernels) | 15 local pairs | EM4 done; EM7 (§7.1–7.3, common scales, preprocessing) done |
| EM5 | minimal-emphysema case track | one development scan + comparison scans | done on the soft reconstruction; sharp reconstruction waits for authorized access |
| EM6 | statistical audit of saved predictions (AUROC CIs, PR-AUC, paired differences, OOF models 1–7, subtype scores) | development 278 | done (`19_statistical_audit.md`) |
| EM8 | blinded physician pilot pack (12 stage-A pages + 1 stage-M page) | Cohort A subset + minimal case | built and tested, **not sent** |
| PX04 | CT-CLIP / COLIPRI zero-shot emphysema prompts | development patients | done; COLIPRI score scale corrected (ranks unchanged) |
| PX05 | NV-Reason-CT / MedGemma image-only feasibility ladder P0–P7 | development cases | done; parser frozen px05_reader_v3 |
| PX06 | evidence-guided slice selection pilot (S1–S5, S2n; controls A–D) | dev12, MedGemma | plan frozen; see result file |
| PX07 | MedGemma failure investigation (truncation, conditioning, image-blind control) | dev12 | plan frozen; see result file |
| PX08 | NV-Reason-CT structured answer; raw / parsed / post-validation contradiction rates | dev12 + 30 recon scans | plan frozen; see result file |
| EM6b | multiplicity audit of the 7 paired AUROC comparisons | development 278 | done (`19_statistical_audit.md` §9) |
| EM10 | physician pilot package v2 (14 stage-A pages incl. both minimal-case reconstructions; 2 stage-C pages; instructions) | Cohort A subset + the minimal case | built, tested, disclosure-audited; **not sent** |
| EM11 | Cohort B manifest and frozen sample (60 pairs) | CT-RATE metadata | done; 46 volumes downloaded |
| EM12 | Cohort B segmentation-controlled robustness (arms A/B/C) and model robustness | Cohort B 60 pairs | in progress |
| EM13 | Cohort C exposure audit | 726 pool | done (`26_cohortC_exposure_audit.md`) |
| E08–E10 | quantitative + visual combination; evidence-augmented LVLM; claim-level evidence | need R1 | not started (evidence-augmented LVLM deferred) |

## 6. Metrics

- **Presence:** ROC-AUC and PR-AUC; sensitivity, specificity, PPV and NPV only at pre-set operating points; patient-level bootstrap 95 % CIs; paired comparisons.
  - Indeterminate outputs are counted, never dropped.
- **Subtype, severity and distribution:** per-label agreement and weighted kappa, only against R1.
- **Localisation:** only against reader lobe or region marks. A correct scan-level answer is not evidence of correct localisation.
- **Reconstruction robustness (EM4):**
  - absolute and relative paired differences;
  - paired model-score differences;
  - agreement of presence, subtype and distribution answers;
  - cases where the conclusion changes.
  - Descriptive only while there are 15 pairs.
- **Similarity scores** are uncalibrated and never read as probabilities.

## 7. Acquisition limitations and stratification

- **QIBA.** The CT Lung Densitometry profile (Stage 2 Consensus, 2020-09-04) requires reconstructed slices of 1.0 mm or less, a smooth kernel and no contrast, and its claims cover change over time only (`05b_qiba_verification.md`).
- **Nonconformance is a flag, not an exclusion.** Scans are reported and stratified by kernel class (soft / sharp), inferred slice thickness (≤ 1.0 / > 1.0 / unknown), noise and inflation.
- **Single-scan values fall outside QIBA's claims** even for scans that conform.

## 8. Open items for pre-registration

- Form v1.1 and the EM10 pilot package: approval to distribute (the lead distributes; nothing is sent by the study tools).
- Reading set size for Cohort A after the pilot.
- Cohort C: 184 reserved as candidate internal evaluation cohort; freeze list in doc 26 §4 (fusion method, primary endpoint and SAP still open).
- External validation: feasibility in `25_external_dataset_feasibility.md`; no application or download without approval.
- Operating points (none fixed; all thresholds so far are exploratory).
- Sharp reconstruction of the minimal case once the lead confirms authorized access (`docs/DATA_ACCESS.md`).
