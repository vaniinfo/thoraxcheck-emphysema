# Parenchyma workstream: audit of the existing volumetric measurements

Status: 2026-12-24. Code reading plus checks on the four feasibility scans of run `PQ1_parenchyma_feasibility_20261224_231704`. **The frozen emphysema code was not changed.**

## 1. What was audited

| Component | Role |
|---|---|
| `scripts/ctrate_fetch.py` `convert()` | turns CT-RATE files into the local NIfTI (HU, geometry) |
| `scripts/emphysema_quant.py` | frozen quantitative engine (EM1 runs) |
| `src/lung_ct/emphysema/densitometry.py` `measure()` | frozen measurement definitions (`configs/emphysema_quant_v1.json`) |
| `src/lung_ct/agent/conditions.py` `_load()` | loads masks and enforces the CT grid |
| `scripts/build_qct_demo_page.py` (QD1 demonstration) | shows the saved values |

## 2. Findings

| Question from the brief | Finding | Evidence |
|---|---|---|
| Complete native CT volume? | **Yes.** The whole NIfTI is read (`np.asanyarray(img.dataobj)`) on its original grid. There is no cropping, resampling, smoothing or clipping before measurement. | `emphysema_quant.py`; `densitometry.py` docstring "ORIGINAL CT grid, no resampling, no smoothing, no clipping" |
| Every eligible voxel counted? | **Yes.** The statistics are taken over `hu[valid]`, i.e. every voxel inside the measurement mask. LAA, LAV, Perc15, mean, median and the histogram all use that full set. No HU-based removal: values below −1100 and padding values are counted and flagged, never dropped. | `densitometry.measure`, `_stats`. In PQ1, measured + removed voxels equal the segmented voxels in every region of all 4 scans. |
| HU conversion correct? | **Yes for the local CT-RATE files.** The fetch step leaves `valid_fixed` data (already HU) unscaled. RescaleSlope and RescaleIntercept are applied only to raw, all-non-negative data. Scanner padding ≤ −2000 is set to −1024 and counted. Values are rounded to int16 (DICOM HU are integers). All 4 PQ1 files: int16 on disk, header slope 1 / intercept 0, minimum −1024 or −1179. | `ctrate_fetch.convert`; PQ1 `cases/*.json` `geometry` |
| From rendered images, selected slices or subsampled 3D points? | **No.** The QD1 demonstration page shows the values saved by the engine. Its display elements are display only, and the page states this: CT clipped to −1024…3071 and cropped to the body; 3D surfaces from marching cubes at step 2; 3D points of every k-th low-attenuation voxel. The page builder re-counts the lobe histograms from the saved masks and checks that they equal the saved whole-lung values. | `build_qct_demo_page.py` lines 76–115, 351–368 |
| Native geometry and physical volumes? | **Yes.** Voxel volume = product of the affine column norms, which is correct for any orientation. Volume = count × voxel volume / 1000. If the header spacing disagrees with the CT-RATE metadata by more than 2 %, the affine uses the metadata spacing with the header directions. Masks must match the CT shape and affine (tolerance 1e-3), or the case fails. | `densitometry.voxel_ml`, `ctrate_fetch.convert`, `conditions._load` |
| Whole-lung and lobar consistency? | **Yes.** Whole lung = union of the five lobe masks, measured on one valid-lung mask. A voxel claimed by two lobes is kept by the first lobe in RUL, RML, RLL, LUL, LLL order, and the overlap is counted (0 in PQ1). Whole-lung values pool voxels; they are never an average of lobe percentages. In PQ1 the lobe voxel counts and below −950 counts add up exactly to the whole lung for every method. | `densitometry.measure`; PQ1 checks; `tests/test_parenchyma.py` |
| Frozen method reproduced? | **Yes.** In all 4 PQ1 scans, the new code's method B equals `densitometry.measure()` exactly: same valid mask, voxels, volume, mean, median, Perc15 and LAA at all thresholds. | PQ1 `segmentation_qc.frozen_method_b_identical` = true (4/4) |

## 3. Limitations and latent defects

| # | Item | Effect | Status |
|---|---|---|---|
| L1 | **The segmentation runs on resampled data.** TotalSegmentator `total` resamples internally to 1.5 mm (3 mm in `--fast`); `lung_vessels` resamples to 0.70 × 0.70 × 1.0 mm. Masks are returned on the native grid. | Lobe borders and fissures follow a 1.5 mm staircase; thin vessels and airways below about 1 mm are not resolved. **The HU values themselves are never resampled.** | documented limitation |
| L2 | **Fast-mode masks.** The 400 calib400 scans in the EM3 pool were measured with 3 mm fast-mode lobes and trachea-only airway exclusion. | Their values are not interchangeable with full-mode values (stated in the EM3 pool manifest). | limitation of earlier sampling values |
| L3 | **Slice thickness vs spacing.** CT-RATE gives ZSpacing, but no reliable slice thickness (sometimes inferred from SeriesDescription). PQ1 scans: z spacing 1.0–1.5 mm. | LAA-950 depends on thickness and kernel (QIBA ≤ 1.0 mm). Spacing larger than thickness leaves gaps. Neither can be verified from the NIfTI. | documented; the frozen suitability check uses the inferred thickness where available |
| L4 | **Missing slices and irregular spacing.** NIfTI assumes uniform spacing. A missing slice in the original DICOM series cannot be detected after conversion. | It would distort volumes and give a geometric error. Institutional DICOM data allow a per-slice position check (`04_pacs_data_requirements.md`). | not detectable for CT-RATE |
| L5 | **Gantry tilt and oblique geometry.** CT-RATE headers carry placeholder directions, and PQ1 affines are axis-aligned (LPS). | A tilted acquisition would not be represented. | not detectable for CT-RATE |
| L6 | **Coverage.** The frozen QA flags lungs touching the first or last slice (`coverage_cut`) and FOV truncation through padding counts. | Partial coverage lowers volumes and can bias LAA. | flagged, not corrected |
| L7 | **HU floor clipped at −1024 (new observation).** Three of the four PQ1 scans have minimum exactly −1024 and a spike at −1024 inside the lung: 2.86 % and 1.70 % of lung voxels in two Philips scans, 0.16 % in one PNMS scan. Neighbouring values are continuous and the −1024 voxels are scattered, so this is a scanner or export floor, not padding. | **LAA-950, LAV-950 and Perc15 are unaffected**, because a clipped voxel was below −1024 and below −950 either way. Mean HU and SD are biased slightly upward, and the histogram below −1024 is empty. | documented; the frozen "padding spike" check may flag such scans as caution |
| L8 | **Implicit float→int16 cast (latent, frozen engine).** `emphysema_quant.py` casts float data to int16 if a 1-in-343 subsample (`[::7, ::7, ::7]`) is integral. A float volume that is integral there but not elsewhere would be truncated. | Not triggered for the local CT-RATE files (int16 on disk). | **latent defect, not fixed** (frozen code). The new PQ1 script checks every voxel and refuses non-integer HU. |
| L9 | Inspiration level is not recorded in CT-RATE metadata. | LAA-950 depends strongly on inspiration. | documented |
