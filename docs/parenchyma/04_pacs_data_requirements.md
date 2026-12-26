# CT data needed for full-volume lung density measurement: for physicians and PACS administrators

*Requirements only (2026-12-24). No institutional patient data or identifiers have been requested, received or accessed. This complements `docs/emphysema/52_institutional_data_requirements.md` (approvals and clinical context); it does not replace it.*

## Why screenshots or JPEG exports are not enough

The measurement counts **every voxel of the lungs in 3D** and reads each voxel's **original Hounsfield unit (HU)**. For example, LAA-950 is the share of lung voxels below −950 HU.
- A screenshot or JPEG stores display brightness after windowing, not HU, and it is compressed lossily.
- A few selected slices miss most of the lung.

Neither can give a volumetric HU measurement. We need the **original DICOM series**.

## What to export (per scan)

| Item | Requirement | Why |
|---|---|---|
| Series | **The complete axial CT series as DICOM**, every slice, as reconstructed by the scanner. Not a secondary capture, screenshot, JPEG, MIP or "key images". | full 3D volume |
| Intensities | Original stored values with **RescaleSlope and RescaleIntercept** in the headers. No lossy compression, no windowing, no 8-bit conversion. Lossless transfer syntaxes are fine. | exact HU |
| Coverage | **Whole lungs, apex to costophrenic angles**, with a few cm margin; field of view including both lungs | complete lung volume |
| Breathing | **Full inspiration**, if the protocol allows (note it if unknown). An expiratory series too, if one was acquired. | density depends strongly on inspiration |
| Slice thickness | **Thin reconstruction where available: ≤ 1.25 mm, ideally ≤ 1 mm**, contiguous or overlapping (spacing ≤ thickness) | the quantitative CT standard (QIBA ≤ 1.0 mm) |
| Kernel | The **soft-tissue (smooth) reconstruction**; also the sharp (lung) one of the same acquisition if available, as separate series | LAA-950 differs by kernel |
| Contrast | Non-contrast preferred. **State the contrast status** in any case. | contrast raises vessel and lung HU |
| Headers to keep | see "Acquisition metadata to keep" below | to verify geometry and HU, and to describe acquisition differences in the analysis |
| Not needed | Patient names, IDs, accession numbers, dates of birth, referring-physician names | — |

## Acquisition metadata to keep (updated 2026-12-25)

Keep these DICOM attributes in every exported series. De-identification profiles must **retain** device and acquisition attributes; they are not identifying. If an item is not in the headers, please give it in the export note.

| Item | DICOM attribute(s) | Required? | Why |
|---|---|---|---|
| Reconstruction kernel | ConvolutionKernel (0018,1210); vendor filter fields where present | required | sharp kernels raise image noise and LAA-950 |
| Slice thickness and spacing | SliceThickness (0018,0050); SpacingBetweenSlices (0018,0088); **ImagePositionPatient (0020,0032) of every slice** | required | volume geometry; the per-slice positions reveal gaps, overlap and tilt |
| Pixel spacing | PixelSpacing (0028,0030); Rows / Columns; ReconstructionDiameter (0018,1100) | required | in-plane geometry and voxel volume |
| CTDIvol and dose | CTDIvol (0018,9345); kVp (0018,0060); tube current / mAs (0018,1151 / 0018,1152 / 0018,9332); ExposureModulationType; DLP if available (dose report, de-identified) | CTDIvol required, others where available | noise depends on dose |
| Contrast status | ContrastBolusAgent (0018,0010) and related bolus fields; or a stated "non-contrast / contrast, phase" | required (state it even if the header is empty) | contrast raises vessel and lung HU |
| Inspiratory status | not reliably in DICOM: **state it** (full inspiration / expiration / unknown) per series; SeriesDescription often says it | required as a statement | lung density depends strongly on inspiration |
| Scanner | Manufacturer (0008,0070); ManufacturerModelName (0008,1090); SoftwareVersions (0018,1020) | required | calibration and reconstruction differ by scanner |
| Reconstruction algorithm | iterative / deep-learning reconstruction name and strength where the vendor records it (vendor-specific or private fields, or the protocol name); filtered back projection otherwise | where available | iterative reconstruction changes noise texture and low-attenuation measures |
| Paired soft and sharp reconstructions | both series of the **same acquisition**, each exported separately, linked by StudyInstanceUID and acquisition time / FrameOfReferenceUID | where available | lets the study describe the kernel effect on the same patient instead of assuming it |
| HU scaling | RescaleSlope (0028,1053); RescaleIntercept (0028,1052); PixelPaddingValue (0028,0120) | required | exact HU and padding |

**Display smoothing does not correct acquisition differences.** The viewer's smoothing and thicker display slabs make the image easier to look at. They never change a measurement. All numbers use the stored native HU. Differences in kernel, slice thickness, dose, contrast, reconstruction algorithm and inspiration change the measured HU themselves. The study records these factors and reports results by them. It does **not** apply correction factors, because no correction has been validated for these scans (`22`, `38`).

## De-identification and transfer (institution's responsibility)

- De-identify **at the institution, before export**, with the institution's approved tool and profile (e.g. DICOM PS3.15 Basic Profile; keep device and acquisition attributes; shift dates consistently). The institution keeps the key to the study codes.
- Check for burned-in text, and remove secondary captures and dose reports that carry identifiers.
- Transfer only by the institution's approved **secure research transfer** route: no e-mail attachments, no consumer cloud links.
- Data are processed **locally**, on the study workstation only. No cloud or external AI service.
- Ethics or IRB approval and a data-use agreement come first (`52` §1).

## What the project will check on arrival (before any value is reported)

- HU validity (air ≈ −1000, the rescale present).
- Every slice present, with equal spacing (from per-slice positions).
- Lungs fully covered.
- Kernel and slice thickness recorded.
- Contrast status.

Scans failing a check are reported, never silently dropped.

## Short version for the PACS administrator

> Please export, for each study code, the **original axial chest CT DICOM series** (all slices; thin reconstruction ≤ 1.25 mm, ideally ≤ 1 mm; soft-tissue kernel, plus the sharp/lung kernel of the same acquisition if available), **de-identified with the institution's approved profile**, keeping the rescale, slice position and spacing, pixel spacing, kernel, reconstruction algorithm, CTDIvol / kVp / mAs, scanner manufacturer and model, and contrast header fields. Please state per series the contrast status and whether it was taken in full inspiration. No screenshots, JPEGs or key images. Transfer via the institution's secure research route.
