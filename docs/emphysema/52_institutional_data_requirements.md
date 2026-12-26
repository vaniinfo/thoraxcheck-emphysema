# Data requirements for the institutional emphysema patients (about 15)

*Status: requirements only, 2026-12-24. No institutional patient data has been requested, received or accessed. Identifiable data
(MRN, names, accession numbers) must never reach the project.*

## 1. Approvals before any transfer

- Ethics / IRB approval for this research use (feasibility and demonstration of quantitative CT).
- A data-use agreement. It must allow **local processing only**: no external AI service, no cloud upload.
- Institutional confirmation of who may receive and view the images, and for how long they are kept.

## 2. De-identification (done by the institution, before transfer)

- Study codes only. The institution keeps the key.
- No MRN, name, date of birth, accession number, or institution or physician names.
- Dates removed or shifted consistently.
- Burned-in text and secondary captures checked and removed.
- DICOM de-identification profile stated, for example DICOM PS3.15 Basic Profile with Retain Device Identity and Retain Longitudinal (shifted dates) options.

## 3. Images

- Full DICOM series as acquired, not converted or resampled copies.
- Non-contrast, inspiratory chest CT with full lung coverage, apex to base.
- Thin slices: 1.25 mm or less, ideally 1 mm or less, contiguous or overlapping.
- The soft-tissue (smooth) reconstruction. If available, also the sharp (lung) reconstruction of the same acquisition.
- An expiratory series, if one was acquired.

## 4. Scan parameters (kept in the DICOM headers)

- Reconstruction kernel; slice thickness and spacing (with the position of every slice); pixel spacing.
- CTDIvol, plus kVp and mAs / tube current and any other available dose metadata.
- Contrast status (non-contrast, or the contrast phase). State it even if the header is empty.
- Inspiratory status (full inspiration / expiration / unknown). It is usually not in the headers, so state it.
- Scanner manufacturer, model and software version.
- Reconstruction algorithm (filtered back projection, iterative or deep-learning, with its strength) where the scanner records it.
- Whether paired soft and sharp reconstructions of the same acquisition exist; if so, export both as separate series.
- Rescale slope and intercept, and the pixel padding value (needed to verify Hounsfield units).

Display smoothing or thicker display slabs in the viewer do not correct for any of these factors: measurements always use the stored HU. The study records the factors and reports results by them. No acquisition correction factors are applied. Full list with DICOM attributes: `docs/parenchyma/04_pacs_data_requirements.md` (updated 2026-12-25).

## 5. Clinical context (optional, coded, de-identified)

- How emphysema was established (for example, a de-identified radiology report).
- Spirometry: FEV1, FEV1/FVC. DLCO if available.
- Smoking history (pack-years); age band; sex.

## 6. Transfer and storage

- By an institution-approved secure method only.
- Stored on the project's local D: drive under `<datasets>/<dataset>/`, outside the repository, with the size and source recorded.
- Never committed to Git; never in a shareable package.

## 7. Use

- Feasibility and demonstration only. These patients are not a validation cohort unless a separate protocol says so.
- Quantitative CT uses the current primary method (`configs/emphysema_quant_v1.json`; vessels inside the measured lung) unless the lead approves a change.
- Every case is checked for HU validity, coverage and segmentation quality before any value is reported (doc 51 §4 shows the read-only segmentation check).
