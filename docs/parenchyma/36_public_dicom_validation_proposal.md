# 36. Public DICOM validation of the loader: candidate datasets and protocol (proposal; nothing downloaded)

*2026-12-25. Discovery only, from public web pages read on 2026-12-25. **No dataset was downloaded.** Licence statements come from the official TCIA collection pages. Re-check them, and the per-series licence in NCI Imaging Data Commons (IDC), before any download. A download needs the lead's approval (`30` Q-P3-7).*

## 1. Purpose

The loader `src/lung_ct/ingest/dicom_series.py` has so far been tested only on synthetic DICOM (`24`). The aim is to check it against **established, independent DICOM readers** on real scanner DICOM:
- stored pixel values;
- HU conversion;
- orientation;
- spacing;
- padding;
- physical volume.

The data are public and de-identified, so no institutional data is involved.

## 2. Candidate datasets (original DICOM, chest CT)

All are TCIA collections that are also in IDC. IDC distributes them as DICOM "with no registration, no access request forms, no logins" and records the licence per series (https://learn.canceridc.dev).

| Dataset | Licence on the TCIA page | Size | Why useful for loader testing | Source |
|---|---|---|---|---|
| LIDC-IDRI | CC BY 3.0 | 1,010 subjects, 1,308 series, 133 GB | 4 vendors and 17 scanner models (GE, Siemens, Philips, Toshiba); 120–140 kV; with and without contrast; padding value around −2000 outside the scan circle; non-CT series (DX/CR) mixed in | cancerimagingarchive.net/collection/lidc-idri; Armato et al. 2011 (PMC3041807) |
| RIDER Lung CT | CC BY 4.0 | 32 subjects, 936 series, 43 GB | same-day repeat scans, each reconstructed at 1.25 / 2.5 / 5 mm with lung and standard kernels; many series per study (GE only) | cancerimagingarchive.net/collection/rider-lung-ct |
| NSCLC-Radiomics (LUNG1) | CC BY-NC 3.0 (non-commercial) | 422 subjects, 1,265 series, 36 GB | the collection page states that LUNG1-014, -021 and -085 "are missing some slices", a ready-made missing-slice test | cancerimagingarchive.net/collection/nsclc-radiomics |
| Lung-PET-CT-Dx | CC BY 4.0 | 355 subjects, 1,295 series, 127 GB | CT, PET and reconstruction series in the same study; plain and contrast CT; 0.625–5 mm slices | cancerimagingarchive.net/collection/lung-pet-ct-dx |
| Phantom FDA | CC BY 4.0 | 7 subjects, 4,433 series, 782 GB (take a few series only) | anthropomorphic thorax phantom with known geometry; Philips and Siemens; 0.75 / 1.5 / 3 mm; two kernels per vendor | cancerimagingarchive.net/collection/phantom-fda |
| MIDRC-RICORD-1A / 1B | CC BY-NC 4.0 | 229 / 120 series | 4 international sites, mixed protocols (scanner details not on the page) | cancerimagingarchive.net/collection/midrc-ricord-1a |
| QIN-LUNG-CT | CC BY 3.0 | 47 series, 2 GB | one site; a small, simple baseline | cancerimagingarchive.net/collection/qin-lung-ct |
| NLST | CC BY 4.0 | 203,099 series, 11 TB (subset only) | low-dose screening, multi-vendor | cancerimagingarchive.net/collection/nlst |
| **Not suitable:** CT Lymph Nodes | CC BY 3.0 | — | converted from Analyze/NIfTI to DICOM with ITK, so not original scanner DICOM | cancerimagingarchive.net/collection/ct-lymph-nodes |

LUNA16 and the Medical Segmentation Decathlon are not DICOM (MHD / NIfTI). That is general knowledge; their pages were not checked.

## 3. Proposed small set (about 15 series, a few GB)

| # | Series | Tests |
|---|---|---|
| 1–4 | LIDC-IDRI: one series each from GE, Siemens, Philips and Toshiba (at least one with contrast and one ≤ 1 mm) | vendors, header styles, padding value |
| 5–10 | RIDER Lung CT: one acquisition, 6 reconstructions (1.25 / 2.5 / 5 mm × lung / standard kernel) | series splitting; one anatomy, many geometries |
| 11–12 | NSCLC-Radiomics: LUNG1-014 (documented missing slices) and one normal series | missing-slice detection |
| 13 | Lung-PET-CT-Dx: one study with CT, PET and reconstruction series | choosing the right series and modality |
| 14–15 | Phantom FDA: one Philips and one Siemens series of the same set-up | physical geometry and HU of air and foam on a non-human object |

Access would be IDC, fetching only the listed SeriesInstanceUIDs (idc-index or s5cmd). Storage under `<datasets>/<dataset>/`, with size, source and per-series licence recorded in the run manifest. LIDC is otherwise paused in this project. Using a few series **only as loader test data** would need the lead's explicit approval.

## 4. Reference readers

| Reader | Confirmed in its documentation | Use |
|---|---|---|
| **3D Slicer** (DICOM module) | warns when "the acquisition geometry is not consistent" (gantry tilt, uneven spacing, missing slices); optional geometry regularisation; uses ImagePositionPatient, not SliceThickness, for geometry; can read with GDCM or DCMTK | independent volume, spacing and origin; visual check of orientation |
| **SimpleITK / ITK GDCMImageIO** | `GetGDCMSeriesFileNames` orders files along the scan direction; HU = slope × stored + intercept; float output if the slope is not an integer | numeric comparison of voxel arrays and geometry |
| **DCMTK dcmdump** | `+P` prints selected tags (e.g. `dcmdump +P ImagePositionPatient +P RescaleSlope +P PixelPaddingValue`) | per-file header facts, independent of any image library |
| GDCM gdcminfo | prints dimensions, origin, spacing, direction and rescale. Its documentation page was not reachable; facts are from secondary sources | optional cross-check |

The DICOM standard (PS3.3 C.7.6.2) defines ImagePositionPatient as the centre of the first voxel in LPS, and Pixel Spacing as row spacing then column spacing.

## 5. Validation protocol (written before any data is fetched)

For each series, compare our loader (`dicom_series.load`) with the references. Expected results must be written down before the comparison is run.

| # | Check | Reference | Pass rule |
|---|---|---|---|
| V1 | Series found and chosen | DCMTK tags (Modality, SeriesInstanceUID, ImageType); 3D Slicer series list | the same CT series; localizers, PET, secondary captures and dose reports never chosen; ambiguous studies raise `AmbiguousSeries` |
| V2 | Stored pixel values | pydicom `pixel_array` and SimpleITK reading the stored value | identical integer arrays (signed and unsigned) |
| V3 | HU conversion | slope × stored + intercept per file (DCMTK tags); SimpleITK output | identical; fractional slopes give identical floats (a synthetic file is needed, because none of the candidates documents a slope ≠ 1) |
| V4 | Slice order and spacing | ImagePositionPatient of every file (DCMTK); 3D Slicer geometry | same order; z spacing within 0.01 mm of the median position difference; uneven spacing, gaps and duplicates reported, never silently resampled (LUNG1-014 must be flagged) |
| V5 | Orientation | ImageOrientationPatient; SimpleITK direction matrix; 3D Slicer | identical direction cosines; LPS → RAS conversion gives the same physical coordinates (< 0.01 mm) at the 8 corners of the volume; tilted or oblique series refused with a clear message |
| V6 | Pixel spacing | PixelSpacing (row, column) | same order and values |
| V7 | Padding | PixelPaddingValue / range tags (DCMTK); outside-circle values | voxels flagged as padding only where the tags say so; values and counts reported per series |
| V8 | Physical volume | voxel volume × count of a fixed HU range (e.g. −1100 to −900) inside a fixed box, computed from the SimpleITK image | equal to < 0.01 %; the phantom series give the expected size of a known insert within one voxel |
| V9 | Air and tissue HU sanity | outside-body air and aorta medians (rule A3, `25`) | inside the A3 ranges |

**Outputs:** a run folder `runs/DV1_dicom_validation_<time>/` with one JSON per series, holding:
- tags (hashed UIDs);
- our and the reference geometry;
- the result of every check;
- the exact reader versions.

No image is sent anywhere. A failing check is reported, not adjusted away.

## 6. Limits

- No candidate offers certified HU values. Physical sanity checks (air, phantom inserts) are the only HU "ground truth".
- Gantry tilt, slope ≠ 1 and enhanced multi-frame CT are not documented in any candidate. They would be found from the headers after an approved download, or covered by synthetic files.
- IDC lists some collections whose licence labels are under review. Check the per-series licence of each chosen series.
- Details not on the landing pages: vendor, kernel and contrast for LUNG1, RICORD and QIN.
