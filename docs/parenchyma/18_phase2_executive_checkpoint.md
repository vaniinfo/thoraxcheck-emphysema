# ThoraxCheck parenchymal assessment, Phase 2: executive checkpoint

*2026-12-25. Exploratory research on public CT-RATE development scans. Not clinical validation; no value is a diagnosis. **Stopped at this checkpoint for review.***

## What was done (brief sections 1–8)

| # | Deliverable | Result | Where |
|---|---|---|---|
| 1 | Expanded existing-mask evaluation | 42 non-protected patients with full masks reconciled (30 Phase 1-eligible + 10 later-segmented EM18 scans + 2 without a QC record). **33 measured**, 9 excluded with reasons, 0 failed. The four Phase 1 scans reproduce exactly; method B equals the frozen engine on all 33. | `10`, run `PQ2_parenchyma_existing_masks_20261225_074000` |
| 2 | Vessel / airway / erosion separation | Exact per-operation effects and order-independent (Shapley) contributions | `11` |
| 3 | Aggregate statistics | Paired differences with t and bootstrap CIs, classification agreement, near-threshold counts, subgroups | `10`, `results/` |
| 4 | Local visual QA workflow | QC pages for all 33 scans; automated QA table; visual QA register (**all pending: nobody has inspected the images**) | `12` |
| 5 | Native HU precision | Latent cast documented. A header audit shows it could not have affected any historical result (584 / 584 files int16, unscaled). The new code reads HU exactly. 18 new synthetic tests. | `13` |
| 6 | Quantitative clinical viewer | New page type v1.10, built and browser-tested | `14` |
| 7 | Lossless compression benchmark | All 33 scans × 16 crop/encoding variants lossless. Lung + 20 mm crop with the smaller of two lossless encodings: page payload median −60.5 % vs the full-field gzip baseline (range −48 % to −86 %). | `15` |
| 8 | Institutional DICOM readiness | Processing steps with status (in use / synthetic-tested / to build) | `16` |

## Main findings

1. **The sample has predominantly low LAA-950 values** (this does not show the lungs are normal).
   - Whole-lung LAA-950 under the frozen method: median 0.26 %, maximum 12.8 %.
   - **No scan is above 15 % under any method; no whole-lung classification changes between methods.**
   - One scan lies in the pre-set 13–17 % band (with C and D only).
   - Separately from whole-lung agreement: one lobar value (PQ-71, right middle lobe) crosses 15 % between methods: above with A, C and D, not with B, because of the frozen edge erosion. The 15 % criterion is a proposed whole-lung research criterion; it is not assumed to apply to lobes (`21`).
2. **Excluding vessels raises LAA-950; excluding the airway lumen lowers it.**
   - Segmented arteries and veins: median 247 mL removed, essentially none of it below −950. They always raise LAA-950, in proportion to its level.
   - The airway lumen (air) always lowers it.
   - The direction of C − A therefore depends on the level: positive in all 7 scans ≥ 1 % (+0.07 to +0.51 points), mostly slightly negative below 1 %.
   - **D − B is never negative**: median +5.6 % relative (3.9–6.6 % in scans ≥ 1 %). About 90 % of it comes from arteries and veins, 10 % from the airway wall.
   - Trachea, aorta and heart never overlap the lobe masks: excluding them changes nothing.
3. **The question that matters cannot be answered with existing masks.**
   - Arithmetically, a frozen-method value of about 14.1–14.4 % (up to 15.0 % by the largest absolute change) would cross 15 % under D.
   - No eligible scan is in that range. The cohort was not expanded to find one (Q-P2-4).
4. **Confounding.** Sharp kernels are confounded with LAA level: 6 of the 7 scans ≥ 1 % are sharp; all three 1024² scans are sharp. No acquisition effect can be separated.
5. **Protocol finding.** The predefined HU range rule (E4, max ≤ 4095) excluded 5 scans with metal or extended-range maxima, 4 of them Phase 1-eligible. An amendment and addendum need a decision (Q-P2-1).
6. **Viewer.** A new page type (v1.10), separate from the frozen viewer.
   - **Pages built:** 3 clinical demonstration pages, 33 QC pages and 2 full-field comparison pages.
   - **Browser tests:** all pass; 38 checks per clinical page at 4 screen sizes in Edge, plus one page in Chrome; layout, controls, numbers, overlays and privacy.
   - **What the page shows:**
     - the image area takes 75 % of the width; full screen has a visible exit;
     - wheel scrolls slices; zoom buttons are 34 px;
     - a method selector and whole-lung and lobar values;
     - a −950 overlay and the histogram;
     - the 15 % criterion, labelled as a research criterion.
   - **Not yet tested:** no reader has used the pages; real browser full screen needs a manual check.
7. **Delivery size.** Lossless and with unchanged measurements: the builder re-verifies all counts against the run.
   - **Typical sizes:** 512² scans about 60 MB per page (full field gzip about 160 MB); 1024² sharp-kernel scans still 105–201 MB.
   - **Speed and memory:** in the browser the crop roughly halves decode time and saves 230–800 MB of memory. Redraw stays ≤ 34 ms.
   - **The Phase 1 "63 %"** (one scan, binary rather than base64) does not generalise as one number. Report the range (`15`).

## Not done, by design

- No Cohort C access.
- No download, segmentation, model inference or training.
- Frozen viewer and methods unmodified.
- Nothing distributed; nothing committed.
- No CT image or screenshot viewed by the AI assistant: CT images would have been sent to an external model service.
- **Visual QA not performed.**

## Implementation defect found and corrected

- The "below-normal priority" call for my worker processes failed silently. The PQ2 measurement run therefore ran at normal priority, although its manifest says otherwise; a correction note is in the run folder.
- Fixed and verified; running builds were lowered.
- No computation is affected. The other project's training jobs were no longer running when this was found; whether the run slowed them earlier is unknown.

- **Histogram edge (found by the new browser test).**
  - The frozen engine's histogram counts voxels of exactly +200 HU in both the last bin and "above +200" (e.g. 173 voxels in one lobe).
  - This affects the histogram display only: LAA, Perc15 and the volumes do not use it.
  - The frozen engine is unchanged and the defect is documented (`13` §6). The new code counts strictly above +200, and the pages were rebuilt.

## Decisions needed (`17`)

- **Q-C1** (clinical lead): which method is the 15 % criterion for.
- **Q-P2-1 / Q-P2-2**: amend E4 and run the laterality check, then measure the 7 scans as an addendum (CPU, about 20 min).
- **Q-P2-3**: visual QA sample.
- **Q-P2-4**: how to obtain scans near 15 % (GPU segmentation of more development scans, or institutional data).
- **Q-P2-6**: delivery format.
- **Q-P2-7**: showing pages to the clinical lead.
- **Q-P2-8**: versioned QCT engine reading HU via `hu.py` before institutional data.

## Correction note (2026-12-25, Phase 3)

Wording corrected on instruction of the project lead; no number changed. "Near-normal" was replaced by "predominantly low LAA-950 values": LAA-950 alone does not show that a lung is normal. Whole-lung classification agreement is now kept apart from lobar threshold crossings; the 15 % criterion is a proposed whole-lung research criterion and is not assumed to apply to single lobes. The lobar crossing in PQ-71 is described separately in `21`. Effects seen here are not extrapolated to more extensive emphysema.
