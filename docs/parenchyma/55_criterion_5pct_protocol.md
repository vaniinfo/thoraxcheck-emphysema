# 55. Protocol: the 5 % criterion on existing development scans

*Design frozen 2026-12-26. **Executed the same day after approval, without change: results in `60`.** Machine-readable version: `configs/criterion_5pct_analysis_v1.json`, SHA-256 `3ec2f0e3a1246bc909272b4de0184913be697553d6caa898b2936e80342b6c0b`. Any later change needs version 2 with a reason.*

## 1. Question

How does the clinician-proposed 5 % whole-lung criterion behave on our development scans when the voxel rule, the 5 % rule or the measured region changes?

This describes our method. It does **not** test whether 5 % identifies emphysema: there is no physician reference.

## 2. Data

- **Main analysis:** the 33 scans. **Addendum:** the 5 scans, always in a separate table.
- Only saved voxel counts are read. No CT, no new segmentation, no new scan.
- Not used: Cohorts A, B and C, report labels, physician answers, model scores.

**What we already knew when writing this.** This is not a blind design:
- 26 of the 33 scans are below 1 %. Three are between 10.9 and 12.7 %. The other four are between 1 % and 10.9 %.
- All 5 addendum scans are below 3 %.
- So at most a few scans can be near 5 %. **Few or no crossings are expected, and that would not show that the methods agree near 5 %.**

## 3. Main results: continuous values

For Methods A–D and each scan: LAA-950 below −950 HU, LAA-950 at or below −950 HU, low-attenuation volume, lung volume and Perc15.

Paired differences: inclusive minus strict; B−A, C−A, D−A, D−B, D−C. Each is reported as median, middle half, range, and number of scans up, down and unchanged, with a 95 % bootstrap interval for the median.

## 4. Second: the criterion

| Name | Voxel counted if | Scan meets it if |
|---|---|---|
| **K1, as published** (reference) | ≤ −950 HU | ≥ 5 % |
| K2 | < −950 HU | > 5 % |
| K3 | < −950 HU | ≥ 5 % |
| K4 | ≤ −950 HU | > 5 % |
| H15, history only | < −950 HU | > 15 % |

- Decided from whole voxel counts, not rounded percentages. The current engine compares a value rounded to three decimals; that could misplace a scan lying exactly on the line.
- Whole lung only.
- Reported: how many scans meet each definition, and which change side between methods or between definitions.
- **Near band 4–6 %**, fixed now. Every scan in it is listed by research code in the local results.

## 5. Regions

Ten regions: whole, right, left, upper, lower and the five lobes. Continuous values and differences only. The 5 % criterion is not applied to regions.

## 6. Why a scan changes side

- **Because of the measured region:** the change is divided among edge, airway lumen, airway wall and vessels, using the exact counts from `11`.
- **Because of reconstruction:** not part of this protocol. The paired scans are Cohort B, which is protected. This needs a separate approval and its own frozen design. We already know the average kernel effect there is about 9 points, almost twice the criterion.

## 7. Rules for reading the result

- No scan is called normal, abnormal, or positive for emphysema. Wording: "at or above" or "below the proposed research criterion".
- No threshold is chosen or adjusted from these data.
- Kernel and LAA-950 level are mixed in these scans, so results are listed by kernel and not corrected.
- Anatomical review is pending. When it is done, the tables are repeated without failed scans, and both versions are kept.

## 8. Running it

A small new script, a test on synthetic counts, and under a minute of computing. It stops if the counts do not reproduce the published A–D values exactly. Results go to a new folder; nothing frozen changes.

**Needs:** approval to execute, and the choice of K1 as the reference definition.
