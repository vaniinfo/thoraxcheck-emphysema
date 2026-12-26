# Phase 2: open questions and decisions needed

*2026-12-25. Phase 1 questions (`08`) stay open unless listed as answered here.*

## Answered by the Phase 2 brief

| Id | Answer |
|---|---|
| Q-D1 | Approved: all eligible non-protected scans with existing masks measured (`10`) |
| Q-D6 | Approved: new quantitative viewer page type v1.10 built (`14`) |

## Still open from Phase 1, for the clinical lead

| Id | Question |
|---|---|
| Q-C1 | Is the 15 % LAA-950 research criterion meant for conventional measurement (A whole lung / B frozen) or for vessel- and airway-excluded measurement (C / D)? In this sample the answer changes no whole-lung classification. Within about 0.6 points below 15 % it could (`10` §5). |
| Q-C2 – C7 | as in `08` |

## New decisions for the project lead

| Id | Decision | Options | Recommendation |
|---|---|---|---|
| **Q-P2-1** | **HU plausibility rule E4 excluded 5 of 42 scans**, 4 of them Phase 1-eligible, for HU maxima above 4,095 (5,893–32,761: metal or extended range). Their lung HU are valid per QC. | (a) Keep the exclusion. (b) Amend E4 to a lower-bound / dtype rule (no upper bound) as config v1.1. Measure the 5 as a clearly labelled addendum, report them separately and pooled; the primary 33-scan results stay as reported. CPU only, about 15 min. | (b) |
| Q-P2-2 | Two non-protected scans lack the anatomical laterality check (QC record "pending after segmentation"). | (a) Leave them excluded. (b) Run the existing laterality check on the saved heart and liver masks (CPU, no segmentation); include them if verified, as an addendum. | (b), together with Q-P2-1 |
| Q-P2-3 | Visual QA sample. Nobody has inspected any image yet. | (a) All 33 scans, about 3 h of study-team time. (b) Flagged scans + the scan with the lobar classification change + the dense-lung scan + a random 20 %. | (b) first, then decide on (a) |
| Q-P2-4 | **The question that matters (near 15 %) cannot be answered with existing masks.** No eligible scan lies between about 13.5 % and 17 % under the frozen method. Seven lobes do. | (a) Accept: the method choice changes nothing at whole-lung level in this sample. (b) Run `lung_vessels` + full-mode `total` on more non-protected development scans with higher saved LAA-950 values. This needs GPU time and approval, and the selection rule must be fixed before any measurement. (c) Wait for institutional scans. | (b) or (c). Any enrichment by LAA must be pre-specified and reported as enrichment. |
| Q-P2-5 | Kernel is confounded with LAA level: all 1024² scans are sharp, and 6 of the 7 scans ≥ 1 % are sharp. | Cohort B pairs (soft / sharp of the same acquisition) would separate them, but Cohort B is protected. | Decide whether a paired-kernel analysis on new, non-protected pairs is wanted |
| Q-P2-6 | Viewer delivery size. Lossless pages of 1024² sharp-kernel scans stay large even after the lung crop (`15`). | (a) Accept large pages for those scans, delivered via an approved file share. (b) Add a separate full-field page only on request. (c) Discuss lossless alternatives that need a JavaScript decoder (e.g. a JPEG-LS-type codec); about 10–20 % further, untested. | see `15` |
| Q-P2-7 | **Showing these pages to the clinical lead.** They contain CT-RATE images. | Same rules as the demonstration pages: CT-RATE licence check, the lead's permission, approved channel | the lead decides; nothing sent |
| Q-P2-8 | **Frozen code.** The latent float→int16 cast in `emphysema_quant.py` / `emphysema_cohort.py` could not have affected any historical result (`13`), but would truncate decimal HU in future data. | (a) Leave the frozen scripts and use `parenchyma/hu.py` for all new data. (b) Make a new, versioned QCT engine release that reads HU through `hu.py`. | (a) now; (b) before any institutional data |
