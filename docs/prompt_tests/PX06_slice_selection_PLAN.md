# PX06 — Evidence-guided slice selection: feasibility pilot (PLAN, frozen 2026-12-21)

Phase 3 brief §10–11. Follows `docs/PROMPT_TEST_TEMPLATE.md`. Frozen before any PX06 answer was generated. **Pilot only:**
12 development scans, one model; it tests whether the pipeline works and gives first descriptive numbers, not an effect size.

1. **Question.** Does the choice of slices (S1–S5) or the way quantitative evidence is presented (A–D) change a generative
   LVLM's emphysema answer and its low-attenuation descriptions, including on report-negative scans (false positives)?
   Decision informed: whether a larger PX06 is worth running, with which strategies and which model.
2. **Model.** MedGemma 1.5 4B (the only installed LVLM that takes a chosen set of 2D slices; NV-Reason-CT takes its own 3D
   cube, so slice selection does not apply to it without changing its input pipeline — not done in this pilot). Same
   settings as PX07. **Limitation known before running:** PX05 showed near-constant MedGemma answers; PX07 tests why. A
   negative PX06 result with MedGemma does not show that selection cannot help a better model.
3. **Scans.** dev12 (development): 1 reader-graded minimal case, 3 reader-graded absent, 4 report-positive, 4 report-negative.
   All soft kernel as far as recorded, so kernel sensitivity of S2–S4 (doc 20: regional measures are very kernel-sensitive)
   is **not** tested here; it is a limitation.
4. **Reference.** None for accuracy. Report labels and reader grades are attached in the write-up only.
5. **Inputs.** `configs/emphysema_lvlm_phase3_v1.json` (sha256 76d04e04…), block PX06. Controlled across conditions: 16
   images per input, same windows, native resolution, same instruction (plus one overlay sentence in B/D), same two prompts,
   same budgets, same model and decoding. Not matched: anatomical coverage (S1 covers the lung evenly; S2–S4 and S2n
   concentrate), recorded per input as the slice range (z-range); lobe coverage is not recorded. S6 (physician-selected regions) is not run: no marks
   yet. Selection uses measurements, so no PX06 input is "unconditioned".
6. **Conditions per scan.** S1A S2A S3A S4A S5A S2nA (selection effect, images only) and S1B S1C S1D S2B S2C S2D (presentation
   effect on a fixed selection). Prompts Q1 (presence, names emphysema) and Q2 (low-attenuation morphology, does not name
   emphysema; §12.3). 12 scans × 12 conditions × 2 prompts = 288 answers.
7. **Measures (descriptive).**
   - Q1 present / absent / indeterminate / unreadable per condition, split by report-positive + minimal case vs report-negative
     + reader-absent;
   - false-positive check: "present" on report-negative and reader-absent scans for each condition vs S1A;
   - selection effect: S2A vs S2nA and S1A vs S2A–S5A on the same scan (answer changes);
   - presentation effect: A vs B vs C vs D within S1 and within S2;
   - Q2: share answering "None"; image numbers cited; listed for physician review.
8. **Rule.** None for "better" (pilot). A larger PX06 is proposed only if some condition changes Q1 answers on ≥ 3 of 12
   scans relative to S1A **and** does not raise "present" on the 7 negative scans; otherwise the pilot is reported as
   negative / uninformative for this model.
9. **Run.** `.venv/Scripts/python.exe scripts/emphysema_lvlm_phase3.py px06-prep --qc-run <QC>` (masks and slice lists, core env), then `environments/vlm/Scripts/python.exe scripts/emphysema_lvlm_phase3.py px06 --qc-run <QC> --prep <PX06_prep run>` (added before any answer: the vlm env has no scipy; the first attempt `runs/PX06_medgemma_dev_20261221_181040` failed on all 12 scans before any model call).
   Slice lists, scores and overlays are saved per scan before any model call.
10. **Result.** `docs/prompt_tests/PX06_slice_selection_RESULT.md`.
11. **Claim.** Feasibility and descriptive behaviour on 12 development scans. Not accuracy; not that any region contains emphysema.
