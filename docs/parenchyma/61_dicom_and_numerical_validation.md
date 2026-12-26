# 61. Real DICOM and numerical validation: results

*2026-12-26. Frozen design: `configs/dicom_validation_v1.json`. Local run: `DV1_dicom_validation_20261226`. Public scans and synthetic masks only. **This checks file reading and arithmetic. It says nothing about anatomy or clinical accuracy.***

## 1. Result

| | Series |
|---|---:|
| Planned to load, and loaded with **every voxel identical** to the reference | **11** of 13 |
| Planned to load, but **refused** (safe refusal; our expectation was wrong) | **2** of 13 (both phantoms) |
| Planned to be refused or skipped, and refused for the expected reason | **7** of 7 |

The 11 loaded series are the only successful measurements. The 9 refusals are correct handling of unsuitable input, **not** successful measurements.

## 2. Data

20 public series, 3,215 files, 1,597,050,580 bytes, from NCI Imaging Data Commons. All files matched their published checksums. Stored outside Git in `<datasets>/idc_dicom_validation`. No institutional and no protected data.

**Licences:** CC BY 3.0 or 4.0. Confirmed twice, in IDC and at TCIA. The TCIA web service still lists the FDA phantom as non-commercial (CC BY-NC 3.0), while its page says CC BY 4.0; our use fits both. Collections and DOIs: `47` §2.

## 3. How independence was achieved

| Reader | Used for | Shares code with our loader? |
|---|---|---|
| Our loader | under test | uses pydicom; GDCM for lossless JPEG |
| **Own reference reader** (`scripts/dicom_reference_reader.py`) | headers, pixels, HU, padding, order, geometry, counts, Perc15 | **no**: own file parser and own lossless-JPEG decoder; imports neither pydicom nor our package |
| SimpleITK 2.5.7 | pixels and HU | no for uncompressed files. **For lossless JPEG it uses GDCM, the same decoder as our loader**, so there only the own decoder is independent |

The reference was computed and saved before the loader read any file. Reference and SimpleITK agreed on every voxel they both read. **The reference reader was written by the same team as the loader.** DCMTK and 3D Slicer, named in `36`, are not installed and were not used.

## 4. Series that loaded

| # | Scanner | Stored as | Size (x, y, slices) | Different voxels | Largest HU difference |
|---|---|---|---|---:|---:|
| V01, V02 | Siemens | unsigned, 12 bit | 512 × 512 × 352 | 0 | 0 |
| V03, V04 | Philips | unsigned, 12 bit | 512 × 512 × 300 | 0 | 0 |
| V05 | Philips, 5 mm | unsigned, 12 bit | 512 × 512 × 60 | 0 | 0 |
| V06, V07 | GE | **signed**, 16 bit | 512 × 512 × 217 and 81 | 0 | 0 |
| V09 | GE | unsigned, 12 bit, implicit VR | 512 × 512 × 170 | 0 | 0 |
| V10 | Toshiba, 5 mm | unsigned, 12 bit, implicit VR | 512 × 512 × 75 | 0 | 0 |
| V11 | Philips | unsigned, 12 bit, **big-endian** | 512 × 512 × 109 | 0 | 0 |
| V14 | Philips | unsigned, 12 bit, **lossless JPEG** | 512 × 512 × 118 | 0 | 0 |

559 million voxels compared. Padding voxels, slice order, pixel and slice spacing and all eight corner positions: identical in all 11 series. In all 11, the instance numbers run opposite to the slice positions, so the loader is right to sort by position.

**Mixed folders:** three folders with several series were all reported as ambiguous. Nothing was chosen automatically, and the localizer was skipped.

## 5. Series that were refused

| # | Reason given | As expected? |
|---|---|---|
| V08 | localizer only: no CT series | yes |
| V12, V13 (FDA phantom) | every slice has a **different Frame of Reference** | **no: we expected them to load** |
| V15 | lossy JPEG | yes |
| V16 | uneven slices (0.1 mm in 5 mm) | yes |
| V17 | two different images at one position | yes |
| V18 | tilted gantry | yes |
| V19 | projection (MIP) | yes |
| V20 | mixed number formats | yes |

**Phantoms:** by the DICOM rules, slices with different Frames of Reference have no known position relative to each other. Refusal is right, and the loader was not loosened. As a result, **the planned check against known sphere sizes could not be done.** An attempt with the reference reader alone did not isolate the spheres of 10 mm or more.

## 6. What the real files taught us

| Finding | Consequence |
|---|---|
| **GE V06, V07: the padding tag is wrong.** It says 32767, but the corners hold −2000 (−3024 HU) | The loader gave **no warning**. Corrected: it now warns and changes nothing. The measurement engine refuses such a scan because the values are out of range. **A decision is needed (§9)** |
| **V09: padding value 0 equals −1024 HU, which real air can also have.** 1,755 marked voxels lay in the central box | Removing "padding" inside the body would delete real air and lower LAA-950. The loader now warns |
| V14 needed a decoder | python-gdcm 3.2.6, Apache-2.0, pinned and checked by hash. Before installation the series was refused cleanly |
| V19 writes the unit as "Houndsfield Unit" | an original series with such text would be refused; none was met |

Both warnings have synthetic tests. The voxel values are the same before and after the correction.

## 7. What the 20 series did **not** contain

- **No rescale slope other than 1.** Intercepts: −1024 and −1000; −2048 only in two files of the refused V20.
- **No padding range**, and no series where only some files have the padding tag.
- No loaded series with values that differ from file to file.
- No orientation other than standard axial.
- Lossless JPEG in one series only; no JPEG-LS, JPEG 2000, RLE or deflated files.

For all of these, synthetic tests are the only evidence.

## 8. Numerical validation

Two synthetic masks per loaded series (a central box and an ellipsoid; 22 measurements), engine 1.0.0 against the independent calculation:

| Quantity | Agreement |
|---|---|
| Voxel count; count below, and at or below, −950 HU | identical in 22 of 22 |
| Physical volume | relative difference below 10⁻¹⁵ |
| Low-attenuation volume, LAA-950 (both rules), Perc15 | equal within the engine's rounding |
| Histogram, 10 HU steps | identical |

- **Voxels at −950 HU** changed LAA-950 by 0.003 to 0.22 points in these masks.
- **V06 and V07:** the engine refused the full scan, so its statistics function was called directly for 4 of the 22 measurements. This tests the arithmetic, not the full engine.
- **Known-answer test** (`tests/test_dicom_to_measurement.py`): small synthetic DICOM files with counts fixed in advance, from file to final number. If its 10 padding voxels are wrongly left in, they are counted as low-density lung.
- During checking, the histogram comparison first failed in all series. The fault was in our **checking** script (its table began at −1024 HU instead of −1100 HU), not in the engine. It was corrected and everything was run again.

## 9. Formats and remaining limits

| Supported, shown on real files | Supported, synthetic tests only | Refused |
|---|---|---|
| Uncompressed little-endian (explicit, implicit) and big-endian; lossless JPEG; signed and unsigned; 12 and 16 bit; single padding value | slope other than 1; per-slice slope or intercept; padding range; padding tag missing in some files | lossy compression; enhanced multi-frame; projections and reformats; tilted or oblique; uneven, missing or duplicate slices; mixed Frame of Reference or number format; units other than HU |

**Not tested at all:** JPEG-LS, JPEG 2000, RLE and deflated files; other axis-aligned orientations; institutional exports; photon-counting or dual-energy images.

**Decisions needed**
1. GE scans with untagged −2000 corners cannot be measured today. Proposal: an explicit option, chosen by the user and recorded in the report, that treats a **named** value as padding. Never automatic.
2. Phantoms: choose another public phantom with consistent headers (new download).

## 10. Amendment, 2026-12-26

The text above is unchanged. Details: `68` and `71`.
- This is technical verification, not anatomical or clinical validation.
- Of the 22 measurements, **18 used the full engine and 4 (V06, V07) the statistics function only**.
- DCMTK has since been used as a further independent reader: 11 of 11 series, 0 different voxels.
- The cause of the GE padding was found. The two series stay refused.
