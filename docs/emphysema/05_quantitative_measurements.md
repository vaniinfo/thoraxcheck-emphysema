# Emphysema extension: quantitative measurements (Phase 1)

Code: `src/lung_ct/emphysema/densitometry.py`, `src/lung_ct/emphysema/quality.py`; runner `scripts/emphysema_quant.py`;
config `configs/emphysema_quant_v1.json`; tests `tests/test_emphysema_quant.py`.

These are research measurements of **low attenuation**. Low attenuation is not emphysema, a percentage is not a
severity grade, and nothing here assigns a subtype. Literature basis: `01_literature_review.md`.

## Input rules

- CT values come from the original NIfTI file, on its own grid: no resampling, no smoothing, no clipping, no
  windowing. The scan must have `hu_valid` from QC (CT-RATE: slope / intercept applied from the dataset metadata at
  fetch time) and verified left / right.
- The CT file's SHA-256 must equal the one QC checked.
- Masks: TotalSegmentator lobe masks and the `lung_vessels/lung_airways` mask, stored on the CT grid. A mask whose
  shape or affine differs from the CT is refused (`conditions._load`); nothing is resampled.

## Region

| Name | Definition |
|---|---|
| lung outline | union of the 5 lobe masks (a voxel in two lobe masks is kept in the first of RUL, RML, RLL, LUL, LLL; overlaps are counted) |
| valid lung | lung outline eroded by 1 voxel (6-connected), minus the airway mask dilated by 1 voxel. Same region as evidence rows E31 / E32 |
| groups | right = RUL+RML+RLL; left = LUL+LLL; upper = RUL+LUL; lower = RLL+LLL; middle = RML. RML is in neither upper nor lower. The lingula is part of LUL in TotalSegmentator |

Why the reductions: erosion removes the partial-volume edge against chest wall, mediastinum and fissures; airway
exclusion removes the air inside bronchi, which is below -950 HU but is not lung tissue. Both are counted
(`exclusions`), and LAA-950 of the unreduced outline is reported beside it so the effect can be seen.

## Measurements (per lobe, per group, whole lung)

| Measurement | Definition | Status |
|---|---|---|
| LAA-950 (%) | 100 x count(valid voxels with HU **<** -950) / count(valid voxels). Strict "<": a voxel of exactly -950 is not counted | established method (primary) |
| LAA-950 with "<=" (%) | same with HU **<=** -950, reported beside the primary value. The literature uses both: COPDGene and the Fleischner 2025 table say "-950 HU or less"; Gevenois 1996, MESA and QIBA say "below". "<" stays primary for consistency with evidence rows E31 / E32 and run E20 | reported |
| LAA-910 (%) | same with -910 | secondary / sensitivity analysis |
| Threshold sweep | LAA and LAV at -970, -960, -950, -940, -930, -920, -910 | sensitivity analysis, not a choice of threshold |
| LAV-t (mL) | count(valid voxels with HU < t) x voxel volume / 1000 | |
| Perc15 (HU) | 15th percentile of valid-voxel HU, `numpy.percentile(..., 15)`, method "linear" | established method |
| Mean, median, SD (HU) | over valid voxels (SD is the population SD) | descriptive |
| Volume (mL) | voxel count x voxel volume (mm^3, from the affine) / 1000; reported for the valid region and for the unreduced outline | |
| Histogram | valid-voxel counts in 10 HU bins from -1100 to +200, plus counts outside | for the dashboard |

Whole-lung and group values are computed from voxel counts. They are never averages of lobe percentages.

Not excluded by value: there is no clipping and no removal of "noise" voxels from the primary measurement. Values below
-1100 HU and voxels at exactly -1024 HU (the value the CT-RATE fetch step gives scanner padding) are counted for the
suitability check.

## Suitability (`quality.assess`)

| Status | When |
|---|---|
| UNSUITABLE | HU not established, left / right not verified, or no lobe mask with voxels. No values reported |
| UNKNOWN | no QC record |
| SUITABLE_WITH_LIMITATIONS | measured and reported for exploratory research; every limitation is named |
| SUITABLE | none of the checks below fired |

Limitations checked (each with its reason in the output):

| Code | Check | Source of the limit |
|---|---|---|
| sharp_kernel / kernel_unknown | only a sharp kernel available, or kernel not recorded | QC reconstruction note; literature: sharp kernels raise LAA (Gierada 2010: 33 % with B30f vs 41 % with B50f at 1 mm). Note: our "soft" class includes Br40f / Br44f / B, which are not on QIBA's smooth-kernel list (B31f / B34f, GE Standard, Philips B, Canon FC17); recorded per scan as kernel_metadata |
| thick_slices / thickness_unknown | inferred thickness above 1.0 mm, or not available | QIBA lung densitometry profile (reconstructed slices <= 1.0 mm). The first draft used 1.5 mm; changed to the published value before the pilot was rerun, from the literature, not from any result. CT-RATE metadata has no SliceThickness, so thickness is parsed from the series description and marked inferred |
| noisy / noise_unknown | blood SD in the eroded aorta above 45 HU, or not measured | existing checklist limit (E69) |
| poor_inflation | unreduced lung volume < 3000 mL or median lung HU > -780 | existing checklist limits (E95 / E96), read from `configs/checklist_v3_13.json` |
| lobes_missing | some lobe masks empty | |
| large_exclusion | more than 25 % of the outline removed by erosion + airway exclusion | engineering check |
| lobe_overlap | voxels in two lobe masks | |
| padding_in_lung | more than 1000 lung voxels at exactly -1024 HU and more than 5x the count at -1023 / -1025 AND the fetch step replaced scanner padding with -1024 for this scan | engineering check |
| floor_at_minus_1024 (note, status unchanged) | same spike, no value below -1024 anywhere in the lung: the scanner stores values clipped at -1024. LAA and Perc15 unaffected; mean / SD very slightly raised | found in the pilot (case077_a_1, case009_a_2) |
| spike_at_minus_1024 | the spike with values below -1024 present and no padding recorded: origin unknown | engineering check |
| outside_air_in_lung | more than 0.5 % of the outline is air connected to the image border (outside the body) | engineering check |
| coverage_cut | lung outlined on the first or last image along the slice axis | |
| contrast | contrast status other than non-contrast | E70 |

Inspiration level is not in the CT-RATE metadata. Routine chest CT is taken at full breath-in; the inflation check is
an indirect test only.

The limits are engineering checks, provisional, and were set before looking at any emphysema label or Phase 1 result.
They are not clinical cut-offs.

## Outputs per run (`runs/EM1_quant_<label>_<time>/`)

- `scans/<case>.json`: every number above, reasons, acquisition fields, timings, and the reference labels **as context
  only** (CT-RATE report-derived label; reader grades with names replaced by "reader N"). No calculation reads them.
- `scan_summary.csv`, `regions_long.csv`, `threshold_curve.csv`.
- `overlays/<case>_valid1_laa950_2.nii.gz`: 1 = valid lung, 2 = below -950 HU, on the CT's own affine.
- `run_manifest.json`: git commit, versions, config and code hashes, CT and mask hashes, failures.
