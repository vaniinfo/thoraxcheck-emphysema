# 24. Institutional DICOM readiness: loader, synthetic tests, supported formats

*2026-12-25, Phase 3 section 4. Code `src/lung_ct/ingest/dicom_series.py`; tests `tests/test_dicom_series.py` (25 tests, all synthetic files written by pydicom 3.0.2 in a temporary folder). **No institutional data and no real DICOM file was read.** Readiness here means "tested on synthetic files", not "validated on institutional scans".*

## 1. What the loader does

One DICOM CT series → native HU volume (exact), RAS affine, padding mask and a report. It refuses anything it cannot handle safely, with a reason. It never guesses.

| Step | Rule |
|---|---|
| Find series | Reads headers of every file under a folder. Non-DICOM files, other modalities and localizer / scout images are skipped and listed with a reason |
| Choose series | Exactly one CT image series, or the caller names its SeriesInstanceUID. **Several series (several reconstructions, kernels or phases) → refused as ambiguous**, with each candidate's kernel, thickness and file count. Nothing is auto-selected |
| Format | Single-frame CT Image Storage; MONOCHROME2; 1 sample per pixel; uncompressed or lossless compression that decodes locally |
| HU | HU = stored × RescaleSlope + RescaleIntercept, **per slice**, exactly. Signed / unsigned (Pixel Representation) and Bits Stored honoured. Integer slope and intercept → int32; fractional → float64. No rounding, clipping or min-max scaling |
| Padding | Only voxels named by Pixel Padding Value (and Range Limit), compared in stored values before rescaling. Policy `air` (default) sets them to −1024 HU and records how many; `keep` leaves them. Very low values without the tag are **reported as suspected untagged padding and not changed** |
| Slice order | By Image Position (Patient) projected on the slice normal. Never by Instance Number or file name; Instance Number order is reported |
| Duplicates | Same SOP Instance UID and same pixels → dropped and counted. Two different images at one position → refused |
| Spacing | Missing slices (gap > 1.5 × median) and irregular spacing (> 1 % or 0.01 mm) → refused. Gantry tilt (positions off the slice normal) → refused |
| Geometry | Rows, columns, bits, pixel spacing and orientation must agree across slices. Orientation must be orthonormal and aligned with the patient axes; oblique → refused |
| Coordinates | DICOM patient space is LPS; the affine is converted to RAS explicitly (x and y negated). Laterality comes from the affine, never from array order |
| Acquisition metadata | Kept: manufacturer, model, kernel, filter type, slice thickness, kVp, tube current, exposure, CTDIvol, pitch, reconstruction and data-collection diameter, contrast agent, patient position, body part, image type, reconstruction algorithm, software version. **Not kept:** patient name or ID, institution, dates; UIDs only as 12-character hashes |
| Coverage | `lung_coverage(lung_mask)`: lung on the first or last slice → coverage incomplete (to be applied after segmentation) |

## 2. Synthetic test matrix (25 tests, all pass)

| Brief item | Test | Expected and observed |
|---|---|---|
| Signed pixel values | `test_signed_int16_exact` | Exact HU, int32 |
| Unsigned pixel values | `test_unsigned_with_intercept` | uint16 + intercept −1024 → exact HU |
| Fractional slope / intercept | `test_fractional_slope_intercept_float` | 100 × 0.5 − 1000.25 = −950.25 kept as float64 |
| Bits Stored < Bits Allocated | `test_bits_stored_12_signed` | 12-bit two's complement 0xF00 → −256 |
| Pixel padding | `test_pixel_padding_air_and_keep`, `test_padding_range_limit` | Tagged padding counted; set to −1024 (air) or kept; a range limit selects only the range; −1100 outside the range is kept as measured |
| Padding tag that names the wrong value; padding value that real air can have (added 2026-12-26) | same file | Both reported as warnings; no value changed |
| Projection and reformatted series (added 2026-12-26) | see `tests/test_dicom_series.py` | MIP, MinIP, average, MPR, reformatted: refused from Image Type; "derived" alone: warning |
| Padding tag missing in some files (added 2026-12-26) | same file | Common value applied and counted; conflicting values refused |
| Untagged padding | `test_untagged_padding_reported_not_changed` | Reported; values unchanged |
| Slice ordering | `test_order_by_position_not_instance_or_filename` | Shuffled files, reversed instance numbers → sorted by position |
| Orientation and position | `test_ras_affine_from_lps` | LPS position (−100, −120, 0) → RAS origin (100, 120, 0); spacing on the diagonal with correct signs |
| Duplicate slices | `test_identical_duplicate_dropped`, `test_conflicting_duplicate_refused` | Identical copy dropped; conflicting image refused |
| Missing slices | `test_missing_slice_refused` | Refused with the gap size |
| Irregular spacing | `test_irregular_spacing_refused` | Refused |
| Inconsistent series geometry | `test_inconsistent_geometry_refused` | Refused (pixel spacing differs) |
| Oblique / gantry tilt | `test_oblique_and_gantry_tilt_refused` | Both refused |
| Several reconstructions in a study | `test_multiple_reconstructions_ambiguous_then_select` | Ambiguous error listing both; loads the named series |
| Unsupported or ambiguous formats | `test_unsupported_formats` (4 cases), `test_undecodable_compressed_refused`, `test_non_ct_localizer_and_non_dicom_skipped` | MONOCHROME1, Rescale Type ≠ HU, lossy compression flag, multi-frame, undecodable compressed data → refused; localizer, MR and non-DICOM files skipped with reasons |
| Extended HU range | `test_extended_hu_kept_and_reported` | +12000 kept unchanged and counted (`voxels_above_3071`); the decision to measure is the engine's / protocol's, not the loader's |
| Complete lung coverage | `test_lung_coverage` | Lung on the last slice → incomplete; empty mask → incomplete |
| No identifiers | `test_no_identifiers_in_report` | Patient name, ID, institution and the Series UID do not appear in the report |

## 3. Supported and unsupported

| Supported (synthetic-tested) | Not supported (refused with a reason) | Not tested yet |
|---|---|---|
| Single-frame CT Image Storage, MONOCHROME2 | Enhanced / multi-frame CT | Real vendor files of any manufacturer |
| Explicit VR little endian (tested); implicit VR little endian (read by pydicom, not tested here) | Lossy compression (JPEG baseline / extended, lossy JPEG-LS and JPEG 2000, HTJ2K lossy, MPEG) or LossyImageCompression = 01 | Lossless JPEG, JPEG-LS and JPEG 2000 decoding (needs locally installed pydicom pixel handlers; untested) |
| Signed / unsigned; 12- or 16-bit stored | MONOCHROME1; colour | Big-endian files |
| Per-slice slope and intercept | Rescale Type other than HU | Very large series (memory) |
| Tagged pixel padding (value or range) | Oblique, sheared or tilted acquisitions | DICOMDIR-based reading (the loader scans files directly) |
| Axis-aligned orientation (only the standard axial orientation 1,0,0 / 0,1,0 was tested; other axis-aligned orientations are accepted by the code but untested) | Missing, duplicate-conflicting or irregularly spaced slices | Private vendor tags (ignored) |
| Several series in a folder (caller chooses) | Mixed Frame of Reference or Series UID in one file list | Dual-energy, photon-counting and virtual monoenergetic images (would load as CT; HU meaning must be checked per protocol) |

**Real files:** 11 public series loaded with every voxel identical to an independent reader, including big-endian and lossless JPEG (`61`). The table above is about synthetic tests.

## 4. Before any institutional use

1. Permission, ethics and a data-protection review (see `16` and `29`).
2. A local trial on a few institutional series, with the loader's report checked by a person against the PACS view (orientation, slice count, HU of air and blood).
3. A written series-selection rule (which reconstruction: kernel, thickness, phase) fixed **before** measurement.
4. A rule for extended-range scans (`25`), and a decision whether reconstructions with iterative or deep-learning reconstruction are eligible.
5. Lossless decoder plugins installed and tested locally if the PACS export is compressed.
