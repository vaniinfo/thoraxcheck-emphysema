# Parenchyma workstream: executive checkpoint (feasibility, 2026-12-25)

**Scope.** This is a new quantitative lung parenchyma research workstream inside lung_ct, prompted by the clinical lead's feedback on the QCT demonstration. It is an exploratory technical feasibility step, not clinical validation.

**Unchanged:** the frozen emphysema methodology, the frozen model protocols, the blinded physician viewer, the protected cohorts.

**Not done:** downloads; new segmentation; model inference; physician distribution; commits.

## Findings

1. **The existing measurements are full-volume.** Every voxel inside the measurement mask on the native CT grid counts. HU conversion and physical volumes are correct for the local CT-RATE files. Whole-lung and lobar values use one mask and add up. The demonstration page shows saved values; its 3D elements are display only (`01`).
2. **Saved masks support the comparison.** TotalSegmentator's `lung_vessels` task (airway lumen, airway wall, arteries, veins) exists for 229 CT-RATE scans, but only **42 of them belong to non-protected patients**. No pulmonary-artery-trunk, central pulmonary-vein or SVC masks are saved (`02`).
3. **Four methods implemented** (A whole lung; B frozen; C minus segmented vessels and airways; D = B minus them). Only anatomical masks are used, with no HU-based removal and no double counting. Method B reproduces the frozen engine exactly (4/4) (`03`).
4. **Feasibility: only 4 scans could be selected** under the frozen rule (2 low, 2 intermediate LAA; **no eligible scan ≥ 15 %**). Excluding vessels and airways raised whole-lung LAA-950 in every scan: C vs A by +0.07 to +0.50 points (+2.7 to +5.0 %), D vs B by +0.14 to +0.58 points (+4.3 to +6.6 %). **No scan or lobe changed class at 15 %**, but no scan was near 15 %, so reclassification is untested (`06`).
5. **The vessel masks are not tight.** Their median HU inside the lung is about −400 to −530, and up to 3.4 % of their voxels are below −950. Also 1.3–2.2 % of the remaining parenchyma is above −500 HU. **Not all vessels or airways are excluded.** The visual review of the local QC figures is pending; the assistant does not view CT images (`05`).
6. **New data observation:** three scans have HU clipped at −1024, which leaves LAA-950 unaffected but biases mean HU. A latent float→int16 cast issue in the frozen engine is not triggered on CT-RATE data (`01`).
7. **Viewer:** a simpler large-image layout is proposed, with explicit zoom, fit and full-screen controls, the method named on screen, and no default 3D. **QD1 size comes from the embedded CT and overlays (88 of 91 MB), not from 3D.** A lossless lung crop with a better encoding cut one CT payload by about 63 % (`07`). Nothing was built.
8. **PACS requirements** written for physicians and PACS administrators (`04`).

## Decisions needed (`08`)

- **Q-C1 (clinical):** is the 15 % meant for conventional (A or B) or vessel-excluded (C or D) measurement?
- **Q-D1:** extend the frame to all 42 non-protected scans with full masks (CPU only)? If still no scan nears 15 %, consider new segmentation (GPU, needs approval) or institutional data.
- **Q-D4:** visual review of the 4 QC figures by the study team.
- **Q-D6:** approve, or not, a new viewer page type.
