# PX08 — NV-Reason-CT structured emphysema answer and contradiction rates (PLAN, frozen 2026-12-21)

Phase 3 brief §13. Follows `docs/PROMPT_TEST_TEMPLATE.md`. Frozen before any PX08 answer was generated.

1. **Question.** When NV-Reason-CT must give presence, morphology, subtype, severity, location, predominance and limitations
   as separate fields, how often do the fields contradict each other, before and after parsing and after a deterministic
   validation step; and are the fields stable across sharp/soft reconstructions? Decision informed: whether a structured
   NV-Reason-CT answer can be shown as a generative candidate (§17), and which fields need validation.
2. **Model.** NV-Reason-CT, `configs/nvreason_ct_v1.json` unchanged (model's own 3D processor), reasoning off, greedy,
   max 512 new tokens.
3. **Scans.** dev12 + the 30 reconstruction-pair scans of PX05 (15 patients). Development only.
4. **Reference.** None for accuracy. Report labels / reader grades attached only in the write-up.
5. **Prompt.** `configs/emphysema_lvlm_phase3_v1.json` (sha256 76d04e04…), block PX08: one JSON prompt.
6. **Measures.**
   - parse rate (strict JSON after locating the first `{…}`; fields outside the allowed values are recorded as such);
   - **raw contradiction rate**: rules C1–C6 applied to a lenient field read of the raw text (regex per key), over all answers;
   - **parsed contradiction rate**: C1–C6 on strictly parsed answers only (denominator = parsed answers);
   - **post-validation contradiction rate**: after the deterministic rule in the config (expected 0 for C1–C5 by construction;
     reported anyway, with the number of fields the rule changed);
   - presence agreement with the PX05 P2 answer of the same scan (other wording);
   - reconstruction pairs: agreement of presence, severity, subtype set and lobe set within each of 15 pairs.
7. **Rule.** None for "better". The validation step is not counted as improved visual understanding (§13): it only removes
   inconsistent fields. If raw contradictions ≥ 25 %, NV-Reason-CT severity/subtype fields are not shown on any page.
8. **Run.** `environments/nvreason/Scripts/python.exe scripts/emphysema_lvlm_phase3.py px08 --qc-run runs/P1_qc_verified_em_px05_20261221_130455`.
9. **Result.** `docs/prompt_tests/PX08_nvreason_structured_RESULT.md`.
10. **Claim.** Internal consistency and stability of the model's own fields. Not accuracy, not subtype ability.
