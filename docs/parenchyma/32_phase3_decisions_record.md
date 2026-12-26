# 32. Phase 3 decisions (recorded 2026-12-25)

*The project lead accepted Phase 3 as engineering complete, pending human validation (message "Parenchyma Phase 3 Approval — Final Clinical Readiness Tasks", 2026-12-25). This file records her decisions on the questions in `30`. No new experimental phase was started.*

| # | Question (`30`) | Decision | What it means in practice |
|---|---|---|---|
| Q-P3-1 | Revised technical exclusion rules (`25`, rules A and B) | **Approved for future development runs.** | New public-data development runs use `configs/parenchyma_phase3_addendum_v1.json` rules A / B instead of the old E4 upper bound and E1 laterality check. The original Phase 2 cohort (33 scans) and its results stay as they are; nothing is re-run or relabelled. |
| Q-P3-2 | PQ-95 and PQ-98 | **Stay excluded until local human review resolves their issues.** | PQ-95: metal artifact reaching the lung. PQ-98: possible series corruption. Neither scan is measured, shown to physicians or pooled. Review is on the study workstation (START_HERE `33` §5). |
| Q-P3-3 | Pooling the addendum | Not decided in this message; **stays separate** (the Phase 3 default). | — |
| Q-P3-4 | QCT engine 1.0.0 | **Approved for new development work.** | `src/lung_ct/qct` with `configs/qct_engine_v1.json`. The frozen Phase 2 code path (`lung_ct.emphysema.densitometry` / `parenchyma`) and every historical result are kept unchanged for comparison. |
| Q-P3-5 | Delivery format | **Standalone HTML is the default physician format. The separate binary (folder) option is kept for unusually large scans.** | `28` §2. The folder variant needs one file choice by the physician and stays a fallback for size. |
| Q-P3-6 | Demonstration cases | **The three cases are provisionally approved, subject to visual QA and sharing permissions.** | DEMO-A PQ-05, DEMO-B PQ-52, DEMO-C PQ-74. Package v1.13 prepared (`39`), not distributed. |
| Q-P3-7 | Public DICOM test set | Discovery requested; **no download** (`36`). | — |
| Q-P3-8 | Kernel and dose | Acquisition metadata to be required and recorded (`38`). **No acquisition correction factors.** | — |
| Q-C1 | Which method the 15 % whole-lung criterion is meant for | **Unresolved; pending clinical clarification.** | The viewer keeps calling 15 % a proposed whole-lung research criterion and never applies it to lobes or ROIs. |

## Unchanged by these decisions

- Phase 2 cohort, PQ2 run, and the frozen measurement engine and its results.
- Viewer pages v1.10, v1.11 and v1.12; the blinded physician viewer; the demonstration viewer v8.
- All visual QA rows stay `PENDING - not inspected`.

## Later decision (2026-12-25, night): v1.15 frozen

- **Decision (lead):** accept viewer v1.15 (`43`) as the final physician demonstration candidate. Freeze the viewer version and its measurement definitions. Add no further features unless an actual human usability test identifies a problem.
- **Preserve:** the PD4 demonstration package, the historical versions, the test results and the version manifest.
- **QA:** all human QA entries stay pending until an actual review occurs.
- **Allowed to continue:** only the separately authorised DICOM validation and padding-safeguard work.
- **Not allowed:** distribution, new segmentation, protected cohorts, commits, pushes.
- **Record:**
  - `runs/PV9_parenchyma_viewer_v115_20261225_203656/FREEZE_v1.15.json`: sha256 of the page code, builder, tests, measurement modules and configs, manifests, README, checklist and register;
  - frozen page code: `scripts/parenchyma_viewer_assets_v1_15.py`;
  - a rebuild of PQ-74 from it is byte-identical to the PV9 and PD4 pages.
