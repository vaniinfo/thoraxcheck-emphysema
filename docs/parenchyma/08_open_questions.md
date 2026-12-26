# Parenchyma workstream: open clinical and technical questions

Status: 2026-12-24. Nothing below has been decided. The project lead decides how and when the clinical questions are put to the clinical lead.

## Clinical (for the clinical lead)

| # | Question | Why it matters |
|---|---|---|
| Q-C1 | **Is the 15 % LAA-950 criterion meant for a conventional whole-lung measurement (A, or the frozen B) or for a vessel- and airway-excluded parenchymal measurement (C or D)?** | C and D give higher values than A and B for the same scan (+0.07 to +0.58 points over 4 scans), so the choice can reclassify a scan near 15 %. |
| Q-C2 | Strict "> 15 %" or "≥ 15 %"? "Below −950 HU" or "−950 HU or less"? | Both conventions are reported. The config uses `>` and `<`. |
| Q-C3 | Whole lung only, or also per lobe? With a different cut-off per lobe? | One lobe exceeded 15 % in a scan whose whole lung did not. |
| Q-C4 | What is the source of the 15 % criterion (a publication, an institutional practice, a clinical rule)? Is it for inspiratory non-contrast thin-section CT only? | We cannot describe it as validated. The source decides the acquisition conditions it applies to. |
| Q-C5 | Which structures must be excluded for "parenchyma": intrapulmonary vessels and airways (available), plus the airway wall (available), plus central pulmonary arteries and veins (not segmented in saved masks)? | It defines method C/D. Central vessels lie mostly outside the lobe masks. |
| Q-C6 | Is the proposed simplified viewer (`07`) the right direction? Which overlays should be on by default? | Viewer design, before any build |
| Q-C7 | Can the first institutional scans follow `04_pacs_data_requirements.md`? Who exports them, through which secure route? | The main operational blocker named by the clinical lead |

## Technical and methodological (for the project lead)

| # | Question / decision | Options | Recommendation |
|---|---|---|---|
| Q-D1 | **Extend the feasibility frame?** The frozen frame gave only 4 scans and no scan ≥ 15 %. **Only 42 non-protected CT-RATE scans (42 patients) have the full saved mask set (counted 2026-12-24)**; the frozen frame used 30 of them. | (a) Stop here. (b) New pre-specified rule: measure all 42 with methods A–D. CPU only, about 1.5–2 h, no new segmentation. It may still contain no scan near 15 %. (c) Run `lung_vessels` and full-mode lobes on more non-protected development scans. Needs GPU approval and is **not authorised** now. (d) Wait for institutional scans. | (b) first, frozen before it runs, because it is cheap and adds 12 scans; then (c) or (d) if no scan reaches 13–17 %. |
| Q-D2 | Should B's 1-voxel lumen dilation also apply to C, for symmetry? | keep C undilated (current) / dilate the lumen in C | keep, and report both if Q-C5 asks for a margin |
| Q-D3 | Should vessel masks be eroded before exclusion, since they include partial-volume edges and up to 3.4 % of their voxels are below −950? | no change / sensitivity analysis | sensitivity analysis only; no HU-based rule |
| Q-D4 | Visual review of the 4 QC figures by a study-team member (the assistant does not view CT images) | — | needed before methods C/D are shown to physicians |
| Q-D5 | Should the frozen engine's implicit float→int16 cast (`01` L8, latent, not triggered on CT-RATE) be fixed in a new engine version? | leave frozen / new version | fix in a new version before institutional data, which may arrive as float |
| Q-D6 | Viewer build (`07`): new page type under `REVIEW_PAGE_FORMAT.md` | needs the lead's approval | build only after Q-C6 |
| Q-D7 | Delivery size: lossless encoding and lung crop (`07` §3) | — | adopt in the new viewer page type |
| Q-D8 | Measure distal airway extent (generations) with the existing Phase 5 airway-tree code on the saved masks? | — | optional; it describes, not validates, airway exclusion |
