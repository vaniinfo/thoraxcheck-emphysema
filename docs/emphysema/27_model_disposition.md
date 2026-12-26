# 27 Active model disposition for emphysema assessment (2026-12-21)

**Brief:** Phase 4 §1, §12, §13, §15.
**Config:** `configs/emphysema_active_pipeline_v1.json`. Code: `src/lung_ct/emphysema/active.py`. Tests: `tests/test_emphysema_active.py` (12).
**Scope:** every output stays a research output.
- No component gives a diagnosis, a validated severity or a validated subtype.
- No integrated diagnostic confidence score is produced. None has been calibrated or validated.

## 1. Active architecture

| # | Component | Status | Active output |
|---|---|---|---|
| 1 | CT acquisition and segmentation QA | active | QC record, HU check, laterality, kernel flag, suitability |
| 2 | Quantitative CT densitometry (EM1 engine) | active | LAA-950 / -910, Perc15, MLA, volumes, per lobe; reconstruction-sensitive (EM5b, EM7) |
| 3 | COLIPRI | active presence **candidate** | ens_embed presence score (uncalibrated similarity) |
| 4 | CT-CLIP | active **comparator** | ens_embed presence score |
| 5 | NV-Reason-CT | **experimental** presence comparator | present / absent / indeterminate / invalid_response, plus a limitations text and a raw-contradiction flag |
| 6 | Claim-specific evidence assessment | active | checklist v3_14 row E31: measurement shown beside the answer, never deciding it |
| 7 | Physician review | active | form v1.1 (stages A and C) |

**Experimental research capabilities (not validated features):**
- regional morphology: EM5 regional and cluster measures;
- evidence-guided slice selection: PX06.

## 2. MedGemma 1.5 4B: EXPERIMENTAL — NOT SUPPORTED FOR ACTIVE ASSESSMENT (emphysema only)

**Conclusion:** the evaluated MedGemma configuration did not demonstrate useful emphysema detection or morphological characterisation under the tested conditions.

**Evidence:**

| Test | Finding |
|---|---|
| PX05 | Answered "yes" to presence on every development scan |
| PX07 | The answer followed the question wording. Black images got the same answers as real scans |
| PX06 | "Present" on all 144 presence inputs; slice selection and evidence display changed 0 answers. Low-attenuation descriptions varied by scan but did not follow the reference. The red overlay increased descriptions on positive and negative scans |

**Not claimed:**
- that MedGemma ignores all image information;
- that evidence-guided slice selection fails for every LVLM.

**Changes:**
- The emphysema commands (`emphysema_lvlm_probe.py medgemma`; `emphysema_lvlm_phase3.py px06`, `px06-prep`, `px07`) now refuse to run without `--experimental`, with the message above.

**Kept:**
- code, configs (`emphysema_lvlm_probe_v1.json`, `emphysema_lvlm_phase3_v1.json`, unchanged so recorded hashes still match);
- prompts, raw responses, the PX05 / PX06 / PX07 run folders, plans and results.
- MedGemma for other lung CT research (`configs/medgemma_ct_v1.json`, checklist work) is **not** affected.

No fine-tuning. No further prompt or slice-selection experiments without a specific, approved reason.

## 3. NV-Reason-CT: experimental presence comparator only

**Active output:**
- presence from prompt P2 (first line, px05_reader_v3): Yes → present, No → absent, Uncertain → indeterminate, anything else → invalid_response;
- a fixed limitations text;
- the raw-contradiction flag: P2 "no" with a P7 grade above "none", or P2 "yes" with P7 "none".

**Contradictions are reported beside the answer, never resolved.** In PX08 the raw cross-prompt contradiction rate was 34 / 42 (81 %).

**Removed from active assessment:**
- P7 severity grade (P7 is read only for the contradiction flag);
- P4 subtype;
- P5 distribution.
All raw outputs stay in the run folders.

**Not clinically validated.** Its incremental contribution over COLIPRI, CT-CLIP, LAA-950 and Perc15 is to be measured on development and Cohort B (doc 24). If it adds nothing, it should be removed from the final pipeline.

**Existing checklist pages:**
- In checklist packs (v3_11 and later) NV-Reason-CT is a general AI reader. It decides three non-emphysema conditions (bronchiectasis, hiatal hernia, medical material) and is shown "not counted" for emphysema.
- That use is outside this disposition and is unchanged.

## 4. COLIPRI and CT-CLIP

- **COLIPRI** stays the leading presence candidate. The evidence is an exploratory report-label AUROC of 0.827. After a multiplicity correction its advantage over LAA-950 is not shown (doc 19 §9).
- **CT-CLIP** stays a comparative baseline.
- Neither model has a validated threshold. The only frozen development threshold is the TR02 COLIPRI condition-classifier cut-off (0.9890); it applies to that classifier, not to the PX04 scores.
- Subtype and distribution prompts are not used (doc 19 §7).
