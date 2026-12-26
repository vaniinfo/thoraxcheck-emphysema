# 31. Parenchyma Phase 3 checkpoint: QCT engine and clinical readiness (executive summary)

*2026-12-25. Brief: "Viewer Quality Checkpoint Approval and Phase 3 Continuation". **Stopped at this checkpoint.** No Cohort C access, no download, no new segmentation, no VLM inference, no institutional data, nothing distributed, nothing committed or pushed. No person has yet reviewed any image, and the AI assistant viewed no CT image or screenshot.*

## Deliverables

| # | Deliverable | Status | Doc |
|---|---|---|---|
| 1 | Final viewer quality checkpoint + version manifest (v1.12) | done (automated checks) | `20` |
| 2 | Corrected Phase 2 interpretation; PQ-71 lobar crossing documented separately | done | `21` |
| 3 | HU-range and orientation exclusion audit | done | `25` |
| 4 | Separate addendum results | done (5 scans) | `25` |
| 5 | Versioned QCT engine + regression tests | done | `23` |
| 6 | Synthetic DICOM tests | done (25 tests) | `24` |
| 7 | Rebuilt local QA pages + register | done; review **pending: human** | `26` |
| 8 | Manual usability checklist | written; **pending: human** | `27` |
| 9 | Offline delivery assessment | done (prototype + benchmark) | `28` |
| 10 | Institutional research readiness checklist | done | `29` |
| 11 | Executive checkpoint + text-only review package | this doc; package below | `31` |
| — | Image-noise methodology (part B) | done | `22` |

## Main results (observed)

1. **Viewer v1.12.**
   - Clinical pages open on a 2.5 mm display slab; QC pages on native images; smoothing is on in both.
   - The active thickness is labelled. Ticking an overlay on a slab switches to native with a message.
   - Slab averaging uses physical spacing and is shortened (never shifted or padded) at the edge of the stored volume.
   - 36 pages rebuilt, all lossless and equal to the run. v1.10 and v1.11 code and pages are frozen; the blinded physician viewer was untouched.
   - Tests: display suite 26 / 26 on each of the 3 clinical pages (PQ-21 also at 5 further window sizes, pixel ratios up to 1.5) and 25 / 25 on a QC page; 38-check regression 38 / 38 on 5 runs (Edge and Chrome).
2. **Interpretation corrected.**
   - "Near-normal" is replaced by "predominantly low LAA-950 values".
   - Whole-lung classification agreement (33 / 33, all below 15 %) is now reported separately from lobar crossings.
   - One lobe (PQ-71, right middle lobe) crosses 15 % between methods: the frozen edge erosion lowers it by about 0.5 points; 3 mm slices and a thin lobe make the edge layer large.
   - The 15 % criterion stays a proposed whole-lung research criterion; it is not applied to lobes. No extrapolation to more extensive emphysema.
3. **Exclusion audit.** 7 scans were reviewed under rules frozen before any measurement.
   - 5 became eligible: 1 legitimate extended range, 3 metal objects outside the lung (flagged for Level 2 QA), and 1 laterality resolved by metadata, geometry and anatomy.
   - 2 remain excluded, pending local human review: metal artifact reach into the lung, and possible corruption.
   - No scan was excluded solely for legitimate high HU.
   - Correction: the two Phase 2 "laterality pending" scans had in fact failed the existing anatomical check.
4. **Addendum** (separate; the 33-scan analysis unchanged).
   - 5 / 5 measured; all are soft-kernel scans with whole-lung LAA-950 below 3 % under every method.
   - No lobar crossing; no change to any Phase 2 conclusion.
   - The engine reproduced all 5 exactly.
5. **QCT engine 1.0.0.** Separately versioned; explicit failure and non-measurable states; deterministic JSON + CSV; 24 unit tests.
   - Regression: 33 / 33 Phase 2 scans identical (16,764 fields; 3,168 internal consistency checks; deterministic).
   - The only difference is the documented one: 2,017 voxels at exactly +200 HU (method A, whole lung, over the 33 scans) are now counted once instead of twice in the histograms.
6. **DICOM loader** (synthetic only).
   - Exact HU covers signed / unsigned storage, Bits Stored and fractional rescale.
   - Tagged padding is handled; slices are ordered by position; LPS is converted to RAS.
   - Refused: duplicates, gaps, irregular spacing, tilt, oblique orientation, multi-frame, lossy or undecodable data, MONOCHROME1 and non-HU rescale. Several reconstructions are listed, and nothing is auto-selected.
   - Acquisition metadata are kept without identifiers.
7. **Noise.**
   - PQ-21 is noisy at source (low dose, sharp kernel, 0.29 mm pixels).
   - Display smoothing and slabs make the image easier to view but do not change or correct any measurement.
   - PQ-21 vs PQ-05 is descriptive, not a controlled kernel comparison. Acquisition metadata must be kept in institutional outputs.
8. **Delivery.**
   - The folder package with binary data is 25 % smaller, with slightly faster decode and lower memory, but needs a one-time file choice.
   - HU and overlays were exact in every variant.
   - The standalone HTML stays the default and fallback.
9. **Demonstration package** prepared, not sent: 3 scans chosen by a frozen technical rule, including 2 soft-kernel scans; no threshold-crossing selection.

## Automated (done) vs human (pending)

| Done automatically | Pending: a person |
|---|---|
| Page builds lossless and equal to the run (36 + 5 addendum QC + 2 demo) | Level 1 visual QA: 38 scans |
| Slab rule and exact slab values; transitions; layout at 6 sizes; tables unchanged | Level 2 visual QA: 8 + 4 addendum scans |
| 38-check regression on v1.12 pages | Manual usability checklist (22 items), incl. real full screen and enlarging without a keyboard |
| Engine regression and determinism; addendum cross-check | Review of PQ-95 and PQ-98 |
| 25 DICOM + 24 engine unit tests; full suite 612 passed, 4 xfailed | Approval of the demo README; permission to show CT images |

## Paths (absolute)

- Review package (text only): `<archive>\review_packages\parenchyma_phase3\` and `<archive>\review_packages\parenchyma_phase3_shareable_20261225.zip`
- Clinical demonstration pages (v1.12): `<archive>\runs\PV4_parenchyma_viewer_v112_20261225_141211\clinical\`
- Local QA pages (v1.12): `<archive>\runs\PV4_parenchyma_viewer_v112_20261225_141211\qc\` (33) and `<archive>\runs\PV6_addendum_qc_pages_v112_20261225_145452\` (5)
- QA register: `<archive>\runs\PQ2_parenchyma_existing_masks_20261225_074000\qa\visual_qa_register.csv`
- Proposed physician demonstration package (not sent): `<archive>\runs\PD1_physician_demo_package_20261225_143511\`

Decisions needed: `30`.
