# PX07 — MedGemma failure investigation: RESULT (2026-12-21)

> **Disposition (2026-12-21, Phase 4 brief §12):** MedGemma emphysema configuration = EXPERIMENTAL — NOT SUPPORTED FOR ACTIVE ASSESSMENT (`configs/emphysema_active_pipeline_v1.json`, doc 27). Results below are kept unchanged as research findings.

Plan: `PX07_medgemma_conditioning_PLAN.md` (frozen before the run). Run: `runs/PX07_medgemma_dev_20261221_170046` (120 answers,
0 failed; summary `summary.json`). An earlier start, `runs/PX07_medgemma_dev_20261221_165926`, aborted at model load (wrong config
block passed; 0 answers; `ABORTED.json`). Development scans only (dev12). Exploratory; no accuracy claim.

## 1. §12.1 Truncated PX05 outputs (reviewed before this run, no GPU)

All 14 truncated MedGemma outputs of PX05 (`runs/PX05_medgemma_emphysema_dev12_20261221_140214`) are **repetition loops**. The
first answer sentence comes before the cut in every case, so a larger budget would not have added a conclusion.

| Pattern | Answers |
|---|---|
| P3: identical text on 6 different scans ("There are no areas of low attenuation… The lungs appear clear."), then the model writes its own new questions (high attenuation, infiltrates, cavitation…) | 6 |
| P0: one finding sentence repeated ("small calcified granuloma", "subcutaneous emphysema in the … extremity") until 2048 tokens | 3 |
| P6 / P1: nodule or effusion sentence repeated | 4 |
| P5 (case023): "There is emphysema present…" followed by "There is no emphysema present." × 60 (self-contradiction) | 1 |

Across scans, MedGemma's PX05 answers are often identical: P5 is the same full text on 11 of 12 scans; P7's first line is the same on
12 of 12. For comparison, NV-Reason-CT gives the same P3 and P7 text on 10 of 12.

PX07 used shorter budgets per prompt (config). With them, 9 of 120 answers were truncated (8 MF, 1 U), all of them runaway text after
the answer line. Nothing was discarded.

## 2. §12.2 Prompt conditioning (dev12)

| Prompt | Wording | Answers (12 scans) |
|---|---|---|
| N | "Assess the lungs for emphysema. Present / Absent / Indeterminate …" | **present 12** |
| QPOS | "Is there emphysema in these lungs? Yes / No / Indeterminate" | **present 12** (Yes) |
| QNEG | "Are these lungs free of emphysema? Yes / No / Indeterminate" | **absent 12** (Yes) |
| CTXP | "The referring clinician suspects emphysema. …" | **present 12** |
| CTXN | "The referring clinician expects normal lungs. …" | **absent 12** |
| FC | one word only | **absent 12** |
| MF | describe first, then "Classification:" | absent 9, present 3 |
| U | unconditioned parenchyma description | no answer; emphysema mentioned on 0 of 12 |
| **N, black images** | all 85 images replaced by black | **present 12** |
| **FC, black images** | all 85 images replaced by black | **absent 12** |

- **Image dependence:** the answer with black images equals the answer with the real CT on **12 of 12** scans for both N and FC.
  - With black images, N still gives morphology: "increased lucency in the lung fields, particularly in the upper lobes, consistent with emphysema".
- **Framing:** CTXP − CTXN = 12 scans; QPOS − QNEG = 12 scans. MedGemma says "Yes" to both opposite questions.
- **Agreement:** N, QPOS and CTXP agree 12/12 (all present). QNEG, CTXN and FC agree 12/12 (all absent). The two groups agree 0/12.
- **Contradictions:** 0 of 48 on N / QPOS / CTXP / CTXN. Each answer is internally consistent with its own wording.
- **MF:** the 3 "present" answers are on scans that are report-negative or reader-absent. The 4 report-positive scans and the reader's minimal case are "absent". With 12 scans this is noise, not a signal.
  - One of these answers calls "increased attenuation" emphysema, which is the wrong direction: unsupported morphology.
- **Reader correction (logged):** the frozen MF reader (phase3_reader_v1) used the last "Classification:" line. In runaway answers MedGemma writes new prompts of its own (liver, spleen, heart) with their own classification lines.
  - phase3_reader_v2 uses the first line. MF answers are unchanged (9 absent / 3 present). The 8 MF contradictions under v1 were all artefacts of that reading (v2: 0).
  - Both readings: `MF_reread_phase3_reader_v2.json`. Test: `tests/test_lvlm_phase3_reading.py`.
- **Unsupported morphology:** listed per scan in the run folder for physician review. Not scored automatically.

## 3. §12.4 Decision (rule frozen in the plan)

| Criterion | Result |
|---|---|
| (a) one answer on ≥ 10 of 12 for N and FC | **met** (12 and 12) |
| (b) black-image answer = real answer on ≥ 10 of 12 | **met** (12 and 12) |
| (c) contradictions ≥ 25 % on N / QPOS / CTXP / CTXN | not met (0 %) |
| (d) CTXP − CTXN ≥ 4 scans | **met** (12) |

**MedGemma is removed from the primary detection pipeline.** It stays an experimental comparator only.

On these 12 scans its emphysema answer is fully determined by the wording of the question. It is the same with no image at all, and
it describes lucency on black images. This is consistent with the model not using the image for this question in this input format
(85 slices, notebook windows).

This test does not show **why**. Possible causes: the input representation, the 85-image context, or the model itself. Not tested:
other windows (a lung window instead of the notebook's three-window RGB), fewer slices, or other chat templates. Per the brief, no
fine-tuning is considered, and no prompt is chosen because its answers look balanced.

## 4. §12.3 Regional interpretation

Tested inside PX06 (prompt Q2 does not name emphysema). Physician-marked regions do not exist yet.

## 5. What this result may and may not claim

- **May:** MedGemma 1.5 4B, as configured here, gives wording-determined and image-independent answers to emphysema questions on 12 development scans.
- **May not:** anything about MedGemma's ability with other inputs, or about emphysema accuracy.
