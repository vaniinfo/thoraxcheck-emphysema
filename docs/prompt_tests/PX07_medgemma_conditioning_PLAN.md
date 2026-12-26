# PX07 — MedGemma failure investigation: prompt conditioning and output budget (PLAN, frozen 2026-12-21)

Phase 3 brief §12. Follows `docs/PROMPT_TEST_TEMPLATE.md`. Frozen before any PX07 answer was generated.

1. **Question.** Is MedGemma's all-positive PX05 answer (12/12 "Yes" to P2) a property of the wording, of the output budget, or of
   the model ignoring the image? Decision informed: keep MedGemma in the primary detection pipeline or keep it experimental only
   (§12.4).
2. **Model.** MedGemma 1.5 4B, `configs/medgemma_ct_v1.json` (revision 91850547…), representation "official_notebook_baseline"
   unchanged (85 uniform axial slices, notebook RGB windows). Greedy decoding, no repetition penalty; budgets per prompt in the
   config (changed from PX05's single 512 / 2048: recorded here, §12.1).
3. **Scans.** dev12 of PX05 (development; listed in the config). No physician cohort, reserve or Cohort C scan.
4. **Reference.** None for accuracy. Report labels (8 scans) and reader grades (4 scans) are attached only in the write-up.
5. **Prompts.** `configs/emphysema_lvlm_phase3_v1.json` (sha256 76d04e04…), block PX07: U unconditioned (= PX05 P1), N neutral,
   QPOS positive question, QNEG negative question ("free of emphysema"; Yes = absent), CTXP clinician suspects emphysema,
   CTXN clinician expects normal lungs, FC forced one word, MF morphology first then "Classification:". Image-blind controls:
   N and FC with all 85 images replaced by black images.
6. **Measures (descriptive, per prompt, unit = scan):**
   - positive / negative / indeterminate / unreadable rate (first line; MF: the "Classification:" line; QNEG mapped);
   - contradiction rate: answer present but the text says "no emphysema" / "no evidence of emphysema", or answer absent but the
     text asserts emphysema without a negation in the same sentence; MF: classification present and the description says there
     are no low-attenuation areas, or the reverse;
   - prompt agreement: pairwise agreement of the mapped answer across N, QPOS, QNEG, CTXP, CTXN, FC, MF;
   - framing shift: positive rate CTXP − CTXN and QPOS − QNEG;
   - image dependence: answers with real images vs black images (same answer on black images = no evidence the image is used);
   - identical-output count across scans per prompt; truncation (budget reached without end token) and repetition loops;
   - unsupported morphology: descriptions are listed per scan next to the measured LAA-950 for physician review; not scored
     automatically.
7. **Rule (§12.4, fixed now).** MedGemma stays out of the primary detection pipeline (experimental comparator only) if ANY of:
   (a) one answer on ≥ 10 of 12 scans for N and FC; (b) the black-image control gives the same answer as the real images on
   ≥ 10 of 12 scans; (c) contradiction rate ≥ 25 % on N/QPOS/CTXP/CTXN; (d) CTXP − CTXN positive-rate shift ≥ 4 scans.
   **No prompt is chosen because its answers look more balanced.** Fine-tuning is not considered.
8. **Run.** `environments/vlm/Scripts/python.exe scripts/emphysema_lvlm_phase3.py px07 --qc-run runs/P1_qc_verified_em_px05_20261221_130455`.
9. **Result.** `docs/prompt_tests/PX07_medgemma_conditioning_RESULT.md`.
10. **Claim.** What MedGemma outputs under each wording on 12 development scans. Not accuracy.
11. **§12.1 (already done, no GPU):** the 14 truncated PX05 outputs were reviewed before this plan; see the result file.
12. **§12.3 regional interpretation:** run inside PX06 (prompt Q2 does not name emphysema). Physician-marked regions: not yet
    available.
