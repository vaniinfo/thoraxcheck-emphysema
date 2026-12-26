# Institutional DICOM readiness: how the software will process de-identified CT series

*Phase 2, 2026-12-25. Description and status only. **No institutional patient data were requested, received or accessed.** The export requirements for physicians and PACS administrators stay in `04_pacs_data_requirements.md` (unchanged); approvals and clinical context are in `docs/emphysema/52_institutional_data_requirements.md`.*

Status labels used below:
- **in use**: used on the CT-RATE NIfTI volumes in this project;
- **synthetic-tested**: implemented and covered by synthetic tests, but not yet run on real DICOM;
- **to build**: specified here, not implemented.

## Processing steps

| Step | What the software does | Refuses (never silently "fixes") | Status |
|---|---|---|---|
| 1. Import | Reads one de-identified **axial CT DICOM series** per study from a local folder, on the study workstation only. Groups files by SeriesInstanceUID. Keeps the acquisition and reconstruction headers (kernel, slice thickness, kVp, mAs / CTDIvol, manufacturer, model, contrast fields). Logs the file count and a SHA-256 of every file in the run manifest. | secondary captures, JPEG / lossy transfer syntaxes, localisers, mixed series in one folder, files without pixel data | **to build** (`src/lung_ct/parenchyma/dicom_series.py`, proposed). A SimpleITK series reader was used once for public LIDC data (`scripts/lidc_prepare.py`), without the checks below. |
| 2. Series completeness and geometry | Sorts slices by position along the slice normal (from ImageOrientationPatient), not by file name or InstanceNumber. Checks: every slice has the same orientation, rows, columns and pixel spacing; spacing between slice positions is regular (no missing or duplicated slice); no gantry tilt; voxel axes orthogonal. Voxel volume from the geometry. | irregular spacing or gaps, duplicates, gantry tilt, oblique or sheared grids, mixed orientations | **synthetic-tested**: `hu.slice_spacing`, `hu.voxel_geometry` (`tests/test_parenchyma_phase2.py`: regular, irregular, missing slice, duplicate, tilt, oblique, sheared, flipped and permuted axes) |
| 3. Stored values → HU | HU = stored value × RescaleSlope + RescaleIntercept, exactly. Honours Pixel Representation (signed / unsigned) and Bits Stored. Integer slope and intercept keep integers; fractional ones give float64. No rounding, clipping, windowing or min–max scaling. Records the HU range, the share of voxels at the minimum (floor clipping) and the voxels at exactly −950. | missing or invalid rescale, non-finite values, HU outside the plausible range, a series that looks display-scaled | **synthetic-tested**: `hu.stored_to_hu`, `hu.describe_hu`, `hu.check_hu` (fractional slope / intercept, signed 12- and 16-bit storage, exactly −950, clipped distributions). NIfTI path `hu.nifti_native_hu` **in use** in Phase 2. The plausible-range upper bound is under review (`17` Q-P2-1). |
| 4. Orientation and laterality | Builds the affine from the DICOM patient coordinates (LPS) and converts it explicitly to the NIfTI / RAS convention. Laterality is checked anatomically after segmentation (heart left, liver right), never inferred from the array order. | laterality not verified | conversion **to build**; laterality check **in use** (`src/lung_ct/qc/laterality.py`) |
| 5. Masks | TotalSegmentator 2.18.0, run locally on the GPU: `total` (five lobes, trachea, aorta, heart) and `lung_vessels` (airway lumen, airway wall, pulmonary arteries, pulmonary veins). Masks are kept on the native CT grid. Lung-mask plausibility is checked automatically (all lobes, one lung set, extent, volume, left / right), along with coverage (lung not on the first or last image). | masks off the CT grid, missing lobes, cut-off lungs | **in use** on CT-RATE (saved masks). Not run in Phase 2 (no new segmentation). `lung_vessels` is licensed for **non-commercial** use only. |
| 6. Measurements | Whole-lung and lobar measured volume, LAA-950 (strict `<`), LAA-910, LAV-950, Perc15, mean and median HU, for methods A–D. Every voxel inside the method's mask is counted on the native grid. Removed volumes are reported by reason, plus the exact contribution of each mask operation (`11`). Method B is the frozen method and is checked against it on every scan. | — | **in use** (`src/lung_ct/parenchyma/methods.py`, `components.py`; runs PQ1, PQ2) |
| 7. Outputs and QC records | One run folder per batch, with: config and code hashes; input file hashes; per-scan JSON; aggregate CSVs; automated-QA table; visual-QA register (pending until someone actually looks); quantitative viewer pages (local); eligibility flow including every exclusion and reason. Patient-identifying data never leave the institution's workstation. Research codes are used in all outputs. | — | **in use** (PQ2 run layout, `12`, `14`) |

## What must be done before the first institutional scan

1. **Build and test step 1, plus the DICOM part of step 4.**
   - Read the series with per-slice header checks.
   - Convert LPS to RAS explicitly.
   - Write the HU volume as NIfTI with its affine.
   - Test on public DICOM data (for example LIDC-IDRI, already licensed, or a public phantom) and compare with an independent reader (SimpleITK) for voxel values, spacing and orientation. LIDC work is paused; using it only as a DICOM test set needs the lead's approval.
2. **Agree the HU plausibility rule** (Q-P2-1). The Phase 2 upper bound of 4095 HU excluded scans whose maxima (5,893–12,690 HU) are typical of metal or extended-range reconstructions. The lung values in those scans may be fine.
3. **Check the TotalSegmentator licence terms** for the institution's intended use (`lung_vessels` is non-commercial).
4. **Approvals first.** Ethics / IRB approval, a data-use agreement, de-identification at the institution, and secure transfer (`04`, `52`).

## What is deliberately not done

- No cloud or external service sees any CT, mask, page or report.
- Nothing is resampled for measurement.
- No vessel or airway is removed by an HU threshold.
- No result is a diagnosis. The 15 % LAA-950 criterion is a research criterion proposed by the clinical lead, not a validated threshold.
