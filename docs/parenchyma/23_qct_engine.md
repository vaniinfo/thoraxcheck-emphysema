# 23. Versioned QCT engine 1.0.0

*2026-12-25, Phase 3 section 3 (Q-P2-8 approved). Code `src/lung_ct/qct/engine.py`; config `configs/qct_engine_v1.json`; unit tests `tests/test_qct_engine.py` (24, synthetic); regression `scripts/qct_engine_regression.py`. The frozen emphysema implementation (`src/lung_ct/emphysema/`) is not imported for measurement and is unchanged. Historical results are read, never rewritten.*

## 1. What it is

A separately versioned engine for whole-lung and lobar densitometry with methods A–D on the native CT grid. Version 1.0.0 with config `qct_engine_v1` re-implements the Phase 2 definitions, so it must reproduce the 33 Phase 2 measurements.

| Requirement (brief) | How the engine meets it |
|---|---|
| Native HU precision | HU arrays are never cast, rounded or clipped; integer or fractional HU both work; statistics in float64; HU sums exact (int64) for integer input |
| Strict < −950 | `n_below` uses `<`; `<= −950` reported separately (`laa_le_primary_pct`) |
| Consistent voxel counts and volumes | volume = voxels × voxel volume, from the affine's spacing (same expression as the frozen code) |
| Correct histogram bins | Half-open bins [lo + i·w, lo + (i+1)·w); below lo and ≥ hi counted separately; counts add up to the voxels (checked) |
| Whole-lung and lobar consistency | Lobe voxels, below-threshold counts, removed voxels and histograms must add up to the whole lung (checked per method); a failed check makes the scan `failed` |
| Separate lumen, wall, artery, vein masks | Seven separate structure masks; raw volume inside the lung and pairwise overlaps reported |
| Explicit union and overlap | Excluded structures are combined by union (a voxel in two masks is removed once); removed voxels are attributed once in a configurable order (default erosion → airway → vessel → mediastinal); raw airway / vessel removal and their overlap are also reported |
| Configurable erosion | Iterations and connectivity in the config; the physical depth is reported per axis (iterations × spacing). One 6-connected step removes one voxel layer: e.g. 0.3–0.8 mm at the sides and 1–3 mm at the top and bottom of a lobe, so erosion removes more of thin lobes on thick-slice scans (`21` §3). Voxels on the array border count as outside |
| Geometry and orientation validation | Masks must have the CT shape and (when loaded from NIfTI) the CT affine; oblique or sheared grids fail; orientation codes recorded |
| Provenance; deterministic output | Engine name and version, config SHA-256, caller provenance (e.g. input hashes); no timestamps or paths inside the result; JSON keys sorted; `result_sha256` over the result |
| Versioned configs | `engine_version` in the config must equal the engine's version |
| CSV and JSON | `write_outputs`: `<code>.json` (full) and `<code>.csv` (one row per method × region; one row for a failed scan) |
| Explicit failure and non-measurable states | Scan `failed` (HU range, non-finite HU, shape or grid mismatch, oblique, no lung, internal inconsistency) with a reason; method `not_measurable` if a needed structure mask is missing; region `not_measurable` if its lobe mask is missing or empty |
| Research criterion | Whole lung only; labelled as a proposed research criterion |

## 2. Expected differences between versions

| Compared with | Expected difference |
|---|---|
| Phase 2 methods code (`src/lung_ct/parenchyma/methods.py`) | None in any count, volume, LAA, LAV, mean, median, SD, Perc15 or attribution. Missing structures: Phase 2 silently skipped a missing mask in a union; the engine marks the method `not_measurable` (no Phase 2 scan had a missing mask) |
| Stored PQ2 histograms | Voxels at exactly +200 HU: PQ2 counted them in the last bin **and** in "above +200" (documented defect, `13` §6). The engine counts them once, in "≥ +200". All other bins identical |
| Frozen emphysema engine (`densitometry.measure`) | Same method B values (PQ2 checked B against it on every scan). Its histogram has the same +200 double count; the frozen code is not changed |

## 3. Tests

- **Unit tests (synthetic, 24):** consistency checks; strict threshold with −950.0 and −950.5; histogram edges at −1100 and +200; union and overlap counted once; attribution order configurable; erosion 0 / 1 / 2 iterations with physical depth; lobe overlap (first lobe wins); missing structure → method not measurable; missing or empty lobe → region not measurable; five scan-failure states; HU array unchanged; LPS orientation and spacing from the affine; determinism and output files; failed-scan CSV row; config validation; criterion whole-lung only; equality with the Phase 2 methods code on a phantom.
- **Regression against the 33 Phase 2 scans:** see §4.

## 4. Regression results

Run `runs/QE1_qct_engine_regression_20261225_142417` (`regression.json`; engine outputs per scan in `engine_results/`, JSON + CSV). PQ2 read only; input CT and mask SHA-256 re-checked against the PQ2 record before measuring.

| Check | Result |
|---|---|
| Scans | 33 / 33 measured by the engine |
| Identical apart from the documented +200 HU histogram edge | **33 / 33** |
| Fields compared (counts, volumes, LAA, LAV, mean, median, SD, Perc15, attribution, classification, histograms; 4 methods × 6 regions) | 16,764; 0 unexpected differences |
| Internal consistency checks run by the engine | 3,168, all passed |
| Deterministic (two runs per scan, same `result_sha256`) | 33 / 33 |
| Voxels at exactly +200 HU moved from the last bin to "≥ +200" | 313 method × region histograms affected; 2,017 voxels in method A whole lung over the 33 scans (31 scans have at least one) |
| Environment | Python 3.11.8, numpy 2.4.6, scipy 1.17.1, Windows 11 |

The addendum (`25`) was also cross-checked: the engine reproduced all 5 addendum measurements exactly, with `hu_range.max` lifted to 32,767 as rule A2 requires. The change is recorded in the addendum manifest.

**What this shows:** engine 1.0.0 reproduces the Phase 2 measurements and fixes the histogram double count. It does not validate the measurement against a reference standard. Accuracy depends on the segmentation masks, which are not validated here.
