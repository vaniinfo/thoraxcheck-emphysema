# 81. Very high HU values: how the present limit works, and a proposed check

*2026-12-26. Task Q01 (D47). Design and synthetic tests only, committed before the audit in `82` (`021e14a`). **The limit of 4095 HU stays in force. No engine, viewer or measurement script uses this design.***

> **Correction of 2026-12-26 (R01, D50), details in `86`.** Two statements below are withdrawn:
> - §3 calls it a gap that the decoder drops bits above Bits Stored. **It is correct.** DICOM allows any content in unused bits.
> - §4 refuses "bits outside the documented range" (code S4). Version 2 of the design ignores unused bits and refuses only decoded samples or HU that are out of range. It also treats the unit as HU without Rescale Type only where the standard says so.
>
> Version 1 and its tests stay unchanged as history. Neither version is in force.

## 1. Answer

- The present limit looks at the **whole CT**, not at the lung. One voxel above 4095 HU anywhere stops the measurement.
- A high voxel outside a fixed lung mask does not change any lung count. The tests show this exactly.
- **This does not make the scan suitable.** In a test with the same high voxel, an added dark streak in the lung moved LAA-950 from 5 to 28.6 %, and the check gave the same answer for both scans.
- The proposed check therefore never accepts a scan. Its best result is "a person may now review it".

## 2. Where the limit applies

| Place | What it does | Used by |
|---|---|---|
| `src/lung_ct/qct/engine.py`, `_check_inputs` | refuses non-finite values and any value outside −2048 to 4095 HU | engines 1.0.0, 1.1.0, 1.2.0; kernel pairs (`77`); DICOM comparison |
| `src/lung_ct/parenchyma/hu.py`, `check_hu` | the same limits | first 33-scan analysis; scans near 5 % (`76`) |
| `src/lung_ct/ingest/dicom_series.py` | no upper limit; values above 3071 HU are counted and reported | DICOM loader |
| `src/lung_ct/ingest/nifti_loader.py`, `assess_hu` | no upper limit; values above 3071 HU are reported | conversion of the CT-RATE files |

So a scan can pass conversion and be refused at measurement. This happened to the 21 scans of `76`.

## 3. How the stored number becomes HU

| Item | Present behaviour | Gap |
|---|---|---|
| Bits Stored, sign | both are used by the DICOM conversion | bits above Bits Stored are **dropped without a message** |
| Slope, intercept (DICOM) | missing, zero or non-finite is refused; a unit other than HU is refused | a file with only a Modality LUT table is refused because slope is missing, not by a check of its own |
| Fractional slope | calculated in 64-bit; no rounding | none found |
| Overflow | refused above 32 bits | none found |
| NIfTI scaling | header scaling is applied; slope 0 means none | Bits Stored, sign and source scaling are not in a NIfTI file |
| Padding | only values named by a DICOM tag are replaced; one unnamed low value in over 5 % of voxels is reported, then the lower limit refuses it if below −2048 | GE faults stay refused (`68`) |
| CT-RATE conversion | values at or below −2000 HU were replaced by −1024 and counted; the result is a 16-bit file | real very low values, for example beside metal, cannot be told from padding afterwards |
| 16-bit file | cannot hold more than 32,767 HU. Larger values would wrap to −8193 or lower | **the lower limit catches these. It must never be relaxed** |
| Clipping | the project never clips. The scanner may have done so | a value at the storage maximum may be cut off |

**High values can be genuine.** Siemens describes an optional extended scale of −10,240 to +30,710 HU in older software and −8,192 to +57,343 HU in newer software ([Siemens training](https://academy.siemens-healthineers.com/_/en-us/ct-image-quality-online-training/)). According to PubMed, an extended scale for metal implants has lower HU resolution ([Mullins et al. 2016](https://doi.org/10.1120/jacmp.v17i6.6153)). With steps of 10 HU, −951 does not exist, so counts at −950 depend on the scanner's rounding.

**Earlier exception.** Addendum `25` lifted the upper limit for 7 reviewed scans, with several conditions, and its limits were chosen after the evidence was seen. It is not a general rule and does not cover any other scan.

## 4. Proposed decision table, version 1 (not in force)

The worst result counts. Full codes: `configs/high_hu_qc_design_v1.json`.

| Situation | Result |
|---|---|
| Invalid, missing or contradictory scaling; bits outside the documented range; overflow; non-finite values | **refused** |
| Value below −2048 HU; suspected unnamed padding; padding inside the lung; invalid geometry or mask | **refused** |
| Scaling, bits, sign or unit not read from the original DICOM header | **indeterminate** |
| Highest value equals the storage maximum | **indeterminate** |
| High voxel inside the lung mask, or within 5 mm of it; no mask | **indeterminate** |
| Encoding confirmed by the source, all high voxels more than 5 mm away, nothing else wrong | **eligible for human review**, not accepted |

The check never names a cause. Size and position cannot tell metal, contrast, artifact or a scaling fault apart. The 5 mm band is a technical choice, not a clinical one.

## 5. Synthetic tests

46 tests, all passed (`tests/test_high_hu_design.py`). Reference: 8,000 lung voxels of 1 mm³, 300 at −951, 100 at −950, 50 at −949 HU.

| Test | Known answer, reached |
|---|---|
| High value (4,096, 12,000 or 57,342 HU) outside the lung | 300 of 8,000 below −950; 400 of 8,000 at or below; LAA-950 5 % exactly; LAV-950 0.4 mL; volume 8 mL. Stored voxels unchanged |
| Same scan in engine 1.0.0 | still refused, as intended |
| Same high voxel plus dark streak | LAA-950 28.625 %; **same check result**. The check cannot see the streak |
| High voxel inside, 1 mm, 5 mm and 6 mm away; 200 spread through the lung | inside, boundary, boundary, outside; inside |
| Unsigned, signed and fractional storage at −951, −950.5, −950, −949.5, −949 | exact |
| 11 scaling faults, 14 single defects, 3 combinations | each gives its own code |

## 6. Needed before any rule could be used

1. Original DICOM with Bits Stored, sign, scaling and padding, per vendor and software generation.
2. Agreement with an independent reader on every voxel of such series.
3. Review of flagged CTs and masks by a qualified person.
4. A measurement of how far artifacts change lung density around metal.
5. A new engine version and the lead's approval.
