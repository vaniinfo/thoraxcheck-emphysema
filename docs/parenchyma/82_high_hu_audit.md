# 82. Where are the very high values in the 21 refused scans?

*2026-12-26. Task Q02 (D47); publication of totals D48. Rules and program were committed before a scan was opened (`021e14a`, `configs/high_hu_audit_v1.json`). **No LAA-950 was calculated and no scan was readmitted.** Nobody has looked at the images.*

> **Correction of 2026-12-26 (R02, D50), details in `86`.** The statement "16-bit without extra scaling" in §3 had not been tested: the check read a header that NiBabel always clears. A proper recheck of the 21 file headers confirms slope 1 and intercept 0 in 21 of 21. No other result changes. The original DICOM encoding stays unconfirmed, and all 21 scans stay refused.

## 1. Answer

**In 18 of 21 scans all values above 4095 HU lie more than 5 mm from the automatic lung mask.** In 2 they reach into the mask, in 1 they lie at its edge. **The origin of the values cannot be confirmed in any scan**, because the original DICOM headers are not available. All 21 stay refused.

## 2. What was checked

The exclusion check of `76` was run again first: all 21 were allowed, none was skipped. Cohort B was not touched. Only saved CT, lobe masks, the conversion record and four scanner fields (maker, slope, intercept, unit) were read.

| Position of values above 4095 HU | Scans |
|---|---:|
| Inside the lung mask | 2 |
| Outside, within 5 mm | 1 |
| Only farther away | 18 |
| Cannot be judged | 0 |

In 7 of the 21, some high values lie inside or within 20 mm of the mask.

| Grouping of the high voxels | Scans |
|---|---:|
| One main cluster (at least 90 % of them) | 4 |
| Up to 10 clusters | 8 |
| More than 10 clusters | 9 |

They are few: a median of 685 voxels, 0.65 mL, or 0.001 % of the scan volume, on 11 % of the slices.

## 3. What the records say

| Item | Siemens, 14 scans | Philips, 7 scans |
|---|---|---|
| Recorded intercept, slope | −8192, 1 | −1024, 1 |
| Unit recorded as HU | yes | not recorded |
| Fits | the extended scale that Siemens describes (`81` §3) | more than 12 bits are needed; not explained by the records |
| Values at or below −2000 HU replaced during conversion | 12 of 14 | 0 of 7 |
| Position: inside / edge / farther | 2 / 1 / 11 | 0 / 0 / 7 |

In all 21 files: checksum and HU range match the conversion record, 16-bit without extra scaling, no invalid number, mask and CT on the same grid, no value at a storage limit.

**"Fits" is not proof.** Bits Stored and sign are missing for every scan, so all 21 count as *partly known*.

## 4. Result of the proposed check (`81`), for information only

| Result | Scans |
|---|---:|
| Refused | 0 |
| **Indeterminate** | **21** |
| Eligible for human review | 0 |

Reasons: encoding not confirmed (21), high value in the mask (2), high value within 5 mm (3, which includes the 2).

## 5. What this does and does not mean

- For most of these scans the present limit reacts to something away from the lung.
- It does not show metal, contrast or an artifact, and does not exclude one. Streaks can reach the lung from outside.
- The masks are automatic, coarse (3 mm) and unreviewed. A mask that wrongly leaves out dense lung would also give "outside".
- The replaced low values cannot be recovered from the saved files.
- The result does not apply to the 15 refused pairs of `77`. They were not examined.

## 6. What would settle it

| Needed | From |
|---|---|
| DICOM headers: Bits Stored, High Bit, sign, slope, intercept, unit, padding, software version | the source hospital, or comparable institutional scans after approval |
| The original values before conversion | same |
| A look at the high areas and the nearby lung | a qualified person, on the study workstation |

Record: `scripts/high_hu_audit.py`; run `runs/HA1_high_hu_audit_20261226` (local); 53 s; no download, segmentation or model.
