# Native HU precision: audit, correction in the new code, tests

*Phase 2, 2026-12-25 (brief section 4). The frozen emphysema implementation was **not** modified. Its historical results stand, and this audit shows they could not have been affected.*

> **Note of 2026-12-26 (R02, D50), details in `86` §4.** The column "Rescale slope / intercept: none" in §2 was read from a header that NiBabel always clears after loading. It is therefore **untested** for the 584 files. The 16-bit storage is confirmed. A recheck needs approval.

## 1. The latent issue (found in Phase 1, `01` L8)

There are two places where frozen code turns the CT array into 16-bit integers before measuring:

| Where | What it does | When it could change a value |
|---|---|---|
| `scripts/emphysema_quant.py` line 120 (frozen QCT engine) | Casts to int16 when the array is already integer, **or** when a 1-in-343 subsample (`hu[::7, ::7, ::7]`) happens to be integral. Otherwise it uses float32. | A volume with decimal HU (e.g. rescale slope 0.5, or float storage) that is integral on the subsample only. Each decimal value is then truncated toward zero: −950.6 becomes −950 and is **no longer counted** below −950 (strict `<`). |
| `scripts/emphysema_cohort.py` (EM3 pool measurement) | Casts to int16 unconditionally | Any decimal HU volume; also values outside −32768…32767 |

The densitometry engine itself (`src/lung_ct/emphysema/densitometry.py`) works on whatever array it is given. With float input it counts strictly and correctly (tested).

## 2. Were historical results affected? No.

The header-only audit is `scripts/parenchyma_hu_cast_audit.py`, run `runs/PH1_hu_cast_audit_20261225_080145`. It read the header of every CT-RATE CT volume on disk: **584 files**, including all **476** CT files that segmentation manifests point to.

| Storage | Rescale slope / intercept | Files |
|---|---|---|
| int16 | none | **584** |
| anything else | — | **0** |

Integer storage without scaling gives integer HU already, and every int16 value fits in int16. So **neither cast can have changed any voxel in any historical run**. No historical result is re-computed or altered.

The risk is prospective. Institutional DICOM often has a decimal rescale intercept or slope. Some converters write float NIfTI.

## 3. Correction in the new parenchyma implementation

The new module is `src/lung_ct/parenchyma/hu.py`, used by the Phase 2 run and by the viewer builder:

- `nifti_native_hu`:
  - applies the header slope and intercept once, exactly;
  - integer storage with integer (or no) scaling stays an integer array (int16 or int32);
  - anything else becomes float64;
  - **never cast to a narrower type**.
- `stored_to_hu` (for DICOM):
  - HU = stored × RescaleSlope + RescaleIntercept;
  - Pixel Representation (two's-complement signed or unsigned) and Bits Stored are honoured;
  - integer arithmetic in int64 → int32, or float64 when the slope or intercept is fractional;
  - invalid slope, non-integer stored values, and signed representation without Bits Stored are refused.
- `count_below`: strict `HU < threshold` on integer or fractional arrays. Exactly −950 is not counted; −950.0001 is.
- `describe_hu`: integral or not; minimum; share of voxels at the minimum (floor clipping); voxels at exactly −950; plausible range.
- `voxel_geometry` and `slice_spacing`: voxel volume from the affine; oblique and sheared grids, irregular spacing, missing or duplicate slices and gantry tilt are refused.

The Phase 2 run (`scripts/parenchyma_phase2.py`) reads HU only through `nifti_native_hu`. The Phase 1 script refused non-integer HU; Phase 2 measures it correctly instead. For the CT-RATE files the arrays are identical (int16), and the four Phase 1 scans reproduce exactly (`10`).

The viewer stores int16 for display and refuses a scan whose HU are not int16-representable. The measurements are not affected.

## 4. Tests (`tests/test_parenchyma_phase2.py`, synthetic, no CT data)

| Requirement in the brief | Test |
|---|---|
| Fractional HU around −950 | `test_fractional_hu_around_minus_950_strict` (−950.5, −950.0001 counted; −950.0, −949.9999 not) |
| Exactly −950 | `test_exactly_minus_950_is_not_counted_int_and_float` (int16, int32, float32, float64) |
| Negative values, fractional slope / intercept | `test_fractional_rescale_slope_and_intercept_exact`, `test_negative_values_fractional_slope_signed`, `test_integer_rescale_stays_integer_no_overflow` |
| Signed pixel representation | `test_signed_pixel_representation_bits_stored` (16-bit and 12-bit two's complement, unsigned, invalid inputs refused) |
| Clipped HU distributions | `test_clipped_distribution_detected_and_laa_unchanged` (floor clipping detected; LAA-950 unchanged by clipping at −1024) |
| Native voxel geometry | `test_native_voxel_geometry_axis_aligned_flips_and_permutation`; `test_nifti_native_hu_float_and_scaled` (float NIfTI and scaled int16 NIfTI read exactly) |
| Irregular slice spacing, unsupported geometry | `test_slice_spacing_regular_irregular_tilt` (irregular gap, missing slice, duplicate, gantry tilt, single slice); `test_unsupported_geometry_refused` (oblique, sheared, zero spacing) |
| Methods use the strict definition on fractional HU | `test_measure_methods_counts_fractional_hu_strictly`: method B equals the frozen engine on float input; int16 truncation of the same volume gives a different, wrong count |
| Frozen code documented, unchanged | `test_frozen_cast_line_documented_unchanged`: the frozen line is still present verbatim; the test shows what it does to a volume that is integral only on the subsample |

All 18 new tests pass. The full suite result is in `18_phase2_executive_checkpoint.md`.

## 5. Observation carried forward: HU floor clipping

Several CT-RATE scans store lung HU clipped at −1024 (Phase 1 L7). LAA-950, LAV-950 and Perc15 are unaffected, because a clipped voxel is below −950 either way. Mean HU and SD are biased slightly upward. Phase 2 counts per scan are in `10`.

## 6. Second latent issue found in Phase 2: histogram upper edge

This came out of the viewer browser test on 2026-12-25.
- `np.histogram` puts values of exactly +200 HU into its last bin, which is closed. The frozen engine also reports `above_last_edge` as HU ≥ +200, so those voxels are counted twice.
- The same convention was copied into the PQ2 run's per-case histograms. In one lobe, 173 voxels were counted twice: 0.004 % of the lobe.
- **No LAA, LAV, Perc15, volume or statistic is computed from these histograms.** Only histogram totals and bin percentages are affected; the QD1 demonstration histogram uses the same field.
- The frozen engine is **not modified**.
- The new viewer builder recomputes histograms from the page's voxels (above = HU > +200) and checks that they add up to the measured voxels.
- `parenchyma_phase2.py` is fixed for future runs, and a correction note is in the PQ2 run folder.
