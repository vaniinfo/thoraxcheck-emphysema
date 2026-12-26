# PX08 / PX08b — NV-Reason-CT structured emphysema answer: RESULT (2026-12-21)

Plans: `PX08_nvreason_structured_PLAN.md`, `PX08b_nvreason_lines_PLAN.md` (each frozen before its run). Scans: dev12 + the 30
reconstruction-pair scans (15 patients). Development only. Exploratory; no accuracy claim.

| Run | Prompt | Answers | Followed the format |
|---|---|---|---|
| `runs/PX08_nvreason_dev_20261221_175603` | JSON with 7 keys | 42, 0 failed, 0 truncated | **0 of 42** |
| `runs/PX08b_nvreason_dev_20261221_180418` | 7 labelled lines | 42, 0 failed, 0 truncated | **0 of 42** |

## 1. What the model answered

In both runs NV-Reason-CT answered with one short prose sentence or a single word, never the requested fields. Examples:
- "No emphysematous changes."
- "Emphysema is present, with diffuse panlobular appearance in both lungs."
- "Diffuse."
- "Mild."
- "Yes" / "No"

The raw text of every answer is in the run folders.

## 2. The planned contradiction rates

The plan asked for three rates (C1–C6 rules):

| Rate | Result |
|---|---|
| raw | **0 / 42**, but no field could be read: "0" means "not measurable", not "consistent" |
| parsed | not computable: 0 answers parsed |
| post-validation | not computable |

The summaries' "15 / 15 pair agreement" on the fields is an artefact: both sides are empty. **NV-Reason-CT does not give structured
emphysema fields with these instructions** (reasoning off, as configured).

## 3. Fallback (pre-specified in PX08b): consistency across its separate PX05 answers

The PX05 runs asked presence (P2), subtype (P4), distribution (P5) and Fleischner grade (P7) as separate conversations on the same scans.
Read with px05_reader_v3 (frozen). File: `runs/PX08_nvreason_dev_20261221_175603/px05_cross_prompt_consistency.json`.

| | dev12 | Reconstruction scans (30) |
|---|---|---|
| P2 presence | yes 4, no 8 | yes 4, no 26 |
| P7 grade (options include "none") | mild 11, moderate 1; **never "none"** | mild 27, moderate 3; **never "none"** |
| Scans with ≥ 1 cross-prompt contradiction | **8 / 12** | **26 / 30** |
| Type | all: P2 "no" with P7 "mild" | 26 × P2 "no" with P7 "mild"; 2 also P4 names a subtype after P2 "no" |

**Raw cross-prompt contradiction rate: 34 / 42 (81 %).** After a deterministic validation rule ("absent → grade not applicable"), the
rate would be 0 by construction. That only removes the inconsistent field; it does not improve what the model sees (§13).

**Reconstruction pairs (15 patients):**
- P2 presence: same on both reconstructions in 15 / 15.
- P7 grade: same in 14 / 15. The exception is case070: moderate (sharp) vs mild (soft). The grade is nearly constant anyway.

**Wording sensitivity (descriptive, prose read by hand).** Between PX08 (JSON prompt) and PX08b (lines prompt), the presence statement
changed from "no emphysematous changes" to emphysema described on 3 scans:
- case020_a_2: "mild emphysematous changes". Its pair partner case020_a_1 still says no, so the pair now disagrees.
- case050_a_2: "mild emphysematous changes".
- case046_a_2: "emphysematous changes are present". Reader 1 graded this scan absent.

## 4. Decision (rule frozen in the PX08 plan)

Raw contradictions are ≥ 25 %. Measured across prompts, because the within-answer fields could not be obtained, they are 81 %.
**NV-Reason-CT severity and subtype outputs are not shown on any reader page.**
- Its yes/no presence answer remains the only NV-Reason-CT emphysema output in use. It is shown side by side on checklist pages, never deciding.
- NV-Reason-CT stays the leading *generative* candidate for feasibility (§17) only for presence and free-text morphology. The latter is unverified until physicians mark regions.

## 5. What this result may and may not claim

- **May:** with these prompts, NV-Reason-CT does not produce structured emphysema fields. Its separate Fleischner grade is almost always "mild" and contradicts its own presence answer on 34 of 42 development scans. Its presence answer is stable across kernels (15 / 15) but changes with prompt wording on 3 of 42 scans.
- **May not:** anything about accuracy, or about outputs with reasoning on (P0 used reasoning; the structured prompts did not).
