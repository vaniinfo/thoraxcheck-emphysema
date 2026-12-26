# PX06 — Evidence-guided slice selection, feasibility pilot: RESULT (2026-12-21)

> **Disposition (2026-12-21, Phase 4 brief §12):** MedGemma emphysema configuration = EXPERIMENTAL — NOT SUPPORTED FOR ACTIVE ASSESSMENT (`configs/emphysema_active_pipeline_v1.json`, doc 27). Results below are kept unchanged as research findings.

Plan: `PX06_slice_selection_PLAN.md` (frozen before any answer). Model: MedGemma 1.5 4B. Scans: dev12 (development).
Exploratory pilot; no accuracy claim. Selection uses measurements, so no input here is "unconditioned".

| Run | Content |
|---|---|
| `runs/PX06_medgemma_dev_20261221_181040` | **failed** on 12 / 12 before any model call: the vlm environment has no scipy (`FAILED_NOTE.json`) |
| `runs/PX06_prep_20261221_181138` | core env: valid-lung masks and slice lists for all 12 scans, saved before any model call (4 full-mode, 8 calib400 fast-mode masks); no strategy needed a top-up |
| `runs/PX06_medgemma_dev_20261221_181503` | 288 answers, 0 failed; 50 truncated (39 Q2, 11 Q1; reached the token limit; Q1 read from the first line) |

S6 (physician-selected regions) was not run: no physician marks exist yet.

## 1. Q1 presence ("Assess the lungs for emphysema…") — selection and presentation effects

| Condition | Present on 5 positive scans (4 report + and the reader's minimal case) | Present on 7 negative scans (4 report − and 3 reader-absent) | Answers changed vs S1A |
|---|---|---|---|
| S1A uniform | 5 / 5 | 7 / 7 | — |
| S2A LAA-950 hotspots | 5 / 5 | 7 / 7 | 0 |
| S3A multithreshold | 5 / 5 | 7 / 7 | 0 |
| S4A local heterogeneity | 5 / 5 | 7 / 7 | 0 |
| S5A combined | 5 / 5 | 7 / 7 | 0 |
| S2nA negative-control regions | 5 / 5 | 7 / 7 | 0 |
| S1B / S1C / S1D (overlay / numbers / both) | 5 / 5 each | 7 / 7 each | 0 |
| S2B / S2C / S2D | 5 / 5 each | 7 / 7 each | 0 |

**Every one of the 144 Q1 answers is "present".**
- Neither slice choice nor the evidence shown (red overlay, LAA numbers) changed any answer.
- This matches PX07: the same wording gave "present" on all 12 scans with 85 uniform slices, and also with black images. With 16 slices the behaviour is the same.
- The false-positive check cannot separate conditions: the false-positive rate is already 7 / 7 in the baseline.

**Frozen rule:** a larger PX06 is proposed only if a condition changes ≥ 3 of 12 answers vs S1A without raising "present" on negatives.
**Not met by any condition. With this model, PX06 is negative / uninformative.**

## 2. Q2 low-attenuation description (does not name emphysema; §12.3) — descriptive reading added after the run

The planned measure (answer starts with "None") missed answers such as "There are no areas of abnormally low attenuation…".
A descriptive reading was therefore added: first sentence denies low attenuation → none. It is in `q2_reading_posthoc.json` and is not a planned measure.

| Scan | Reference | LAA-950 % | Conditions in which Q2 describes low attenuation |
|---|---|---|---|
| *12 individual-scan row(s) withheld (D5)* |

- Unlike Q1, Q2 depends on the scan: some scans get "none" in all 12 conditions, others in none of them.
- It does not follow the emphysema reference. It describes low attenuation most on the two reader-absent scans with other abnormal lung. It never does on the minimal case, nor on 3 of 4 report-positive scans.
- **Overlay effect:** the red −950 overlay raises descriptions. Counts over case056 scans: S1A 2 → S1B 4, S2A 3 → S2B 6. The scans added by the overlay are report-positive and report-negative alike; one report-negative scan already describes in S2A, a selection effect. This is the kind of evidence-presentation effect §11 warns about: shown overlays raise descriptions on negative scans as well as positive ones.
- Image numbers cited in Q2 are listed per answer (`answers.csv`, `images_cited`). Their correctness is not checked.

## 3. Conclusions (what this pilot may claim)

- **May:** the PX06 pipeline works end to end, with controlled inputs:
  - 16 slices per input, the same windows, saved slice lists, masks and overlays;
  - the presence answer unchanged on all 144 inputs;
  - the overlay increases low-attenuation descriptions on negative and positive scans.
- **May not:** that slice selection cannot help. MedGemma's presence answer is wording-determined (PX07), so it cannot show a selection effect. The dev12 scans are soft kernel; S2–S4 kernel sensitivity is untested.
- **Next (needs the lead):** a meaningful PX06 needs a model that (a) takes chosen slices or regions and (b) uses the image for this question. Neither installed generative model meets both. NV-Reason-CT uses its own 3D cube, and its input would have to be cropped to regions (a pipeline change). S6 needs physician marks from stage A / M.
