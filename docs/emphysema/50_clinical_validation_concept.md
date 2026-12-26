# 50 Future clinical validation study — concept protocol (NOT frozen, NOT authorised)

Phase 7 brief §6.
- **Purpose:** close the RQ4 gap. The physician pilot (docs 43, 44) measures reader agreement and usability only. It does not compare physician assessments with quantitative CT (QCT) or vision-language model (VLM) outputs, so it cannot answer RQ4 on its own.
- **Status:** concept for discussion. No case is selected, no reader is approached, nothing is frozen or run.

## 1. Questions

| # | Question | Main measure |
|---|---|---|
| V1 | How well do QCT (LAA-950, Perc15) and VLM signals (COLIPRI, CT-CLIP margins) discriminate emphysema presence against an **independent physician reference**? | AUROC with CI, per method |
| V2 | Do VLM and QCT signals carry **different or potentially complementary** information against that reference? | paired AUROC differences; incremental value of adding one to the other, assessed out-of-sample with a prespecified model |
| V3 | How do the signals relate to severity, subtype and lobar distribution? | rank correlation with the CLE grade; per-lobe agreement (QCT by lobe only; VLMs have no validated lobar output) |
| V4 | Where do methods and readers disagree, and why? | structured discordant-case review |

AUROC against a physician reference is **reference-standard discrimination**. It is still not clinical utility.

## 2. Cohort separation

| Cohort | Role | Rule |
|---|---|---|
| Development (278 scans) | method development | **never** in validation |
| Cohort A / pilot (14 + 2 pages) | reader-process pilot | **never** in validation; pilot readers' agreement is reported separately |
| Cohort B | reconstruction stability | not in validation |
| Cohort C (726) | internal report-label evaluation (doc 47) | may serve only if the lead decides to add physician reads **before** Cohort C is unblinded. Otherwise validation uses a new source |
| **Validation cohort** | this study | preferred: an **external** dataset (COPDGene, if access is granted; docs 41, 42); otherwise a new internal sample with prespecified exposure disclosure |

No case, reader answer or result from the validation cohort is used to tune any method. Methods, prompts, thresholds and preprocessing are frozen before reading starts.

## 3. Case selection

- **Consecutive or random sampling** from the validation source, so that prevalence and case mix are representative. Accuracy-type estimates require this.
- An optional **enriched secondary stratum** (e.g. low-grade or paraseptal cases) may be added for precision in rare categories, analysed separately and never pooled into prevalence-dependent estimates.
- **Label-independent exclusions** only: geometry, HU, laterality and coverage QA as in doc 47 §5.
- One scan per patient. Paired reconstructions are an optional sub-study.

## 4. Readers and blinding

- At least **3** radiologists with thoracic experience, none involved in method development. Pilot readers may take part only if they have not seen the validation cases.
- Blinded to:
  - report text and labels;
  - QCT values and overlays;
  - model outputs;
  - other readers' answers;
  - selection strata.
- Same viewer and form version, frozen after the pilot (with pilot-driven changes made through the version rule).
- Reading order randomised per reader; a washout of at least 4 weeks for any repeat reads (intra-reader subset).

## 5. Reference assessment

| Element | Content |
|---|---|
| Presence | present / absent / indeterminate |
| Subtype | centrilobular grade (Fleischner 6-level), paraseptal grade, panlobular presence |
| Severity | the CLE grade as the ordinal severity measure |
| Localization | involved lobes; upper / lower predominance; representative marks |
| Quality | reconstruction and image-quality limits; reader confidence |

**Adjudication (prespecified):**
- Two primary readers read independently.
- A third, blinded adjudicator reads any case that disagrees on presence or differs by ≥ 2 CLE grades.
- The **reference** is agreement of the two primary readers, or the adjudicated answer.
- Independent reads are stored before adjudication and analysed separately: inter-reader agreement as in doc 44, with cluster-aware intervals.
- Indeterminate references are kept as a category. The primary analysis excludes them; a sensitivity analysis assigns them to either class.

## 6. Comparisons

- **V1:** per-method AUROC against the reference, using the stratified patient bootstrap and the bound rules for failures of doc 47 §7–§8.
- **V2:** paired AUROC differences (Holm over a prespecified family), plus incremental value. A prespecified logistic model is fitted **out-of-sample** (cross-validation inside the validation cohort, with all transformations fitted inside each fold, or fitted on development and frozen). The study reports the gain of adding VLM to QCT **and** of adding QCT to VLM. Adding one signal to the other does not establish that the combination beats the better single method; that would need its own test.
- **V3:** Spearman correlation with the CLE grade, and per-lobe agreement of lobar QCT with the reader's lobe calls.
- **Report-label comparison (secondary):** agreement of the physician reference with CT-RATE-style report labels, where available, to quantify label noise.

## 7. Discordant case analysis

- **Discordance:** a method's call or score quartile conflicts with the reference, or methods conflict with each other.
- A **blinded** structured review (a reader who has not seen the method outputs is shown the case and asked a fixed set of questions: mimics such as cysts, bullae or air trapping; reconstruction; noise; coverage; motion), followed by an unblinded tabulation of discordance categories.
- Descriptive only. Not used to tune methods.

## 8. Sample-size planning (to be calculated in the full protocol)

Indicative orders of magnitude (Hanley–McNeil; to be recomputed with the source's prevalence):

| Target | Rough requirement |
|---|---|
| Per-method AUROC 95 % CI half-width ±0.05 at AUROC about 0.8 | about 100 reference-positive and a similar or larger number of reference-negative patients |
| Paired AUROC difference of 0.05, power 80 %, between-method correlation about 0.5 | of the order of 150–250 positives; requires a formal calculation |
| Presence κ with CI half-width about ±0.10 | of the order of 100–200 cases, depending on prevalence |

At a prevalence of about 12 %, consecutive sampling for 100 positives means about 800+ patients. That is reading burden for 3 readers, which is why an external dataset with existing standardised visual grades (COPDGene) is attractive: it may reduce the new reading needed to a verification subset.

## 9. Governance

- Ethics or institutional approval and dataset agreements are obtained before any case is selected.
- No images or patient-level results go to external AI services. External review receives aggregates only.
- The protocol, statistical analysis plan, frozen methods and analysis code are hashed before reading starts; results are reported whatever their direction.

## 10. Dependencies and blockers

1. Pilot completion and the usability review (form and viewer frozen).
2. A validation source (COPDGene access, which needs a faculty sponsor, or the lead's decision on an internal source).
3. Readers' availability and time (the pilot measures reading time).
4. The lead's decision on whether Cohort C should receive physician reads before its unblinding.
