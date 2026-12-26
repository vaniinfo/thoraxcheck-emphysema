# 29. Institutional research readiness checklist (after Phase 3)

*2026-12-25. Updates the status column of `16` after Phase 3. **No institutional data were requested, received or accessed.** Status labels: **done** (on public data in this project), **synthetic-tested** (implemented, tested only on synthetic files), **pending: human** (needs a person), **pending: decision** (needs the lead or the clinical lead), **to do**.*

## A. Approvals and governance (before any institutional scan)

| # | Item | Status |
|---|---|---|
| A1 | Ethics / IRB approval for the research question | pending: decision (institution) |
| A2 | Data-use agreement; de-identification at the institution; secure local transfer (`04`, `docs/emphysema/52`) | pending: decision (institution) |
| A3 | TotalSegmentator licence check for the intended use (corrected 2026-12-26: the authors list `lung_vessels` as Apache-2.0, see `53`) | to do |
| A4 | Permission to show embedded CT images to named physicians (separate from data access) | pending: decision (lead) |
| A5 | Which method the 15 % criterion is meant for (Q-C1); confirmation that it is whole-lung only | pending: decision (clinical lead) |

## B. Data import

| # | Item | Status |
|---|---|---|
| B1 | DICOM series loader with refusal of unsupported or ambiguous input (`24`) | synthetic-tested (25 tests) |
| B2 | Comparison with independent readers (3D Slicer, SimpleITK, DCMTK) on public DICOM data | proposal and protocol written (`36`); no download; needs the lead's approval |
| B3 | Written series-selection rule (kernel, thickness, phase) fixed before measurement | to do (with the clinical lead) |
| B4 | Lossless decoder plugins, if the PACS export is compressed | to do (untested) |
| B5 | Acquisition metadata kept without identifiers with every result: kernel, slice thickness and spacing, pixel spacing, CTDIvol and other dose fields, contrast status, inspiratory status, scanner manufacturer and model, reconstruction algorithm, paired soft / sharp reconstructions (`04`, updated 2026-12-25; `38`) | synthetic-tested in the loader; to do: carry it into the engine output's provenance for institutional runs |
| B6 | Extended-HU and metal handling rule | done for the public data (`25`, frozen addendum rules); to be confirmed for institutional scans |
| B7 | Laterality from geometry plus anatomical check; "pending local human review" where unresolved | in use (`src/lung_ct/qc/laterality.py`); 2 public scans unresolved (`25`) |

## C. Segmentation and measurement

| # | Item | Status |
|---|---|---|
| C1 | Segmentation (TotalSegmentator `total` + `lung_vessels`) run locally | done on public data; not run in Phase 3 |
| C2 | Versioned QCT engine 1.0.0 with explicit failure states, deterministic outputs, JSON + CSV (`23`) | done; regression against the 33 Phase 2 scans (`23`) |
| C3 | Frozen emphysema implementation preserved and untouched | done |
| C4 | Historical results never silently recalculated | done (regression reads PQ2 read-only; addendum separate) |
| C5 | Noise and kernel: no correction implemented; stratify or adjust by kernel and dose in analysis (`22`) | pending: decision (analysis plan) |

## D. Review and display

| # | Item | Status |
|---|---|---|
| D1 | Viewer v1.12 with display defaults by mode (`20`) | done (automated checks) |
| D2 | Level 1 visual QA (all scans) and Level 2 (8 scans) (`26`) | pending: human |
| D3 | Manual usability checklist (`27`) | pending: human |
| D4 | Delivery format: standalone HTML (fallback) or folder package (`28`) | pending: decision |
| D5 | Physician demonstration package (`28` §4) | prepared, not distributed; pending D2, D3, A4 |

## E. Not in scope until approved

- Any institutional data; any upload or public service; any new cohort or segmentation for near-15 % scans; any noise or kernel correction; any claim of clinical validity.
