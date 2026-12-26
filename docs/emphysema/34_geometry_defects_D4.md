# 34 Geometry defects (D4): case068_a_3 and case059_a_2

Phase 5 brief §7 (D4 approved). Run: `runs/EM20_case059a2_geometry/`. Config: `configs/scan_quality_flags_v2.json` (v1 kept unchanged).
Rule: a scan is excluded because of geometry evidence, never because of a prediction or a label.

## 1. case068_a_3: excluded from whole-lung-geometry analyses

- **Finding (doc 30, unchanged):** the CT-RATE volume holds two chest acquisitions stacked head-to-foot (class E).
- **Decision:** excluded from:
  - coverage audits;
  - whole-lung densitometry and lung volume;
  - D3 preprocessing comparisons;
  - any analysis needing whole-lung geometry.
- **What is kept:** the scan, its rationale and the doc 30 evidence. No split repair.
- **Effect on earlier results:**
  - It is not in the EM6 development set (278), not in Cohort B, and not on any pilot page.
  - It is one of the scored PX04 scans; those scores are kept as reported.
  - EM16 already counted it as `invalid_mask`.
  - No reported development or Cohort B number changes.

## 2. case059_a_2: head-foot geometry cannot be established → excluded

### 2.1 Metadata, affine, spacing, slice positions

| Item | case059_a_2 | Sister reconstructions a_1 / a_3 (CT-RATE metadata only; not on disk) |
|---|---|---|
| *6 individual-scan row(s) withheld (D5)* |

- The NIfTI affine and the HU scale match the metadata. The header spacing head-to-foot is 5 mm, with the same extent as the sister series.
- The header is internally consistent and agrees with the metadata. The fault is therefore not visible in the header.

### 2.2 Label-independent image checks (no segmentation mask used)

Measured on case059_a_2 and on 8 reference development scans. The references were chosen deterministically: every 35th row of the EM6 per-patient table.

| Measure | case059_a_2 | 8 references (range) |
|---|---|---|
| In-body air region: height / left-right width | **1.97** | 0.68–0.95 |
| In-body air region: height | **500 mm** | 181–272 mm |
| Anterior midline bone run (sternum) | **310 mm** | 48–167 mm |
| Vertebral period (autocorrelation) | **52 mm** | 20–30 mm in 7 of 8; 54 mm in 1 |

How each measure is defined:
- **In-body air region:** HU < −500 inside the hole-filled body outline, largest 3D component. Height counts slices with ≥ 2000 mm² of air.
- **Sternum:** the longest run of slices with anterior midline bone.
- **Vertebral period:** autocorrelation of the mean CT value along the midline vertebral bodies.

Observed: on every measure, the scan is about twice as long head-to-foot as the references.
- **Hypothesis:** the true head-foot spacing is about half the header value (about 2.5 mm). Not confirmed.
- The one reference with a 54 mm period is probably picking up a second-harmonic peak. This is also a hypothesis.
- A local-only image is in the run folder (`sagittal_midline.png`, contains CT; not shareable).

### 2.3 Decision and why

- **Decision:** the true spacing cannot be recovered from the available files: there is no source DICOM, and the header agrees with the metadata. Under §7 ("exclude it if its geometry cannot be established") the scan is **excluded** from:
  - coverage audits;
  - D3;
  - lung volume;
  - any analysis that resamples to physical spacing.
- **No correction is applied.** Rescaling to 2.5 mm would rest on the unconfirmed hypothesis above.
- **Possible confirmation (not done; needs the lead's approval):** download the sister reconstruction case059_a_1 (CT-RATE, already licensed) and compare the anatomy at the same table positions.

### 2.4 Effect on earlier results

- **EM6 development AUROCs (n = 278) are kept as reported.** Leaving the scan out changes them by:

  | Measure | Change |
  |---|---|
  | LAA-950 | −0.0002 (0.7036 → 0.7034) |
  | LAA-910 | −0.0005 |
  | Perc15 | −0.0004 |
  | COLIPRI | +0.0003 (0.8267 → 0.8270) |
  | CT-CLIP | −0.0005 (0.7506 → 0.7501) |

- The AUROC values are recomputed from `runs/EM6_stats_dev278_20261221_163140/per_patient.csv`.
- **Densitometry:** LAA-950, LAA-910 and Perc15 are voxel fractions or percentiles. A uniform head-foot scale error does not change them in principle. The scan is still flagged because its lung mask was made on the stretched geometry.
- **COLIPRI and CT-CLIP:** both resample to physical spacing. The model inputs of this scan were therefore stretched, and their fixed crops covered less of the lung.
- **Other sets:** not in Cohort B (EM11 marks the patient not eligible as a primary pair), not on pilot pages. Already excluded from EM18 strategies B and C by the frozen mask screen. Counted as `invalid_mask` in EM16.

## 3. Status

- Implemented: `configs/scan_quality_flags_v2.json`; EM20 scripts and results in `runs/EM20_case059a2_geometry/`.
- Not done: no split repair of case068_a_3; no spacing correction of case059_a_2; no sister download.
