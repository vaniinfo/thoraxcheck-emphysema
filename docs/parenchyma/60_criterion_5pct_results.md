# 60. Results: the 5 % criterion on development scans

*2026-12-26. Protocol `55`, design `configs/criterion_5pct_analysis_v1.json` (hash checked at the start of the run). Run `K5_criterion_5pct_20261226_082047`, local. Script `scripts/criterion_5pct_analysis.py`. Descriptive only: **no physician reference, no clinical accuracy.***

## 1. Answer

- **No scan changed side**, whichever method (A–D) or counting rule was used.
- **This does not show that the choice is harmless near 5 %.** No scan lies between 4.2 % and 10.5 %, so the experiment **cannot assess borderline cases**.
- 3 of 33 scans are at or above 5 %. **All three used a sharp kernel**, which is known to raise LAA-950 (about 9 points in our earlier paired scans). None of the 24 soft-kernel scans reaches 5 %.

## 2. Data check

The saved tables hold whole-number counts of voxels below −950 HU, at or below −950 HU, and in total, for each lobe and mask step. This is enough for exact results. No CT was read. All 912 published values (792 + 120) were reproduced exactly. No scan and no value was missing for the whole lung or the lobes.

## 3. LAA-950, whole lung, 33 scans

| Method | Below −950 HU, median (range) | At or below −950 HU, median (range) | 95 % interval of that median |
|---|---|---|---|
| A, whole lobes | 0.276 % (0.000–12.666) | 0.292 % (0.000–12.893) | 0.061–0.525 |
| B, edge trimmed, airway lumen out | 0.264 % (0.000–12.836) | 0.271 % (0.000–13.069) | 0.027–0.494 |
| C, airways and vessels out | 0.268 % (0.000–13.163) | 0.273 % (0.000–13.401) | 0.027–0.514 |
| D, all removed | 0.280 % (0.000–13.390) | 0.285 % (0.000–13.634) | 0.029–0.524 |

Intervals: bootstrap over scans, as fixed in the protocol. Perc15 median: −880 HU (A) to −882 HU (D).

## 4. Does it matter whether −950 HU itself is counted?

| Method | Voxels exactly at −950 HU, median (range) | Added to LAA-950, points: median (range) |
|---|---|---|
| A | 1,033 (1–70,109) | 0.015 (0.000–0.325) |
| B | 923 (0–68,754) | 0.015 (0.000–0.329) |
| C | 924 (0–68,938) | 0.016 (0.000–0.343) |
| D | 923 (0–67,837) | 0.016 (0.000–0.346) |

Usually negligible here, but **up to 0.35 points in scans with much low-density lung**. That is as large as the effect of the measurement method, so the rule must always be stated.

## 5. The criterion

| | A | B | C | D |
|---|:--:|:--:|:--:|:--:|
| K1: ≤ −950 HU, **at or above 5 %** (as published) | 3 / 33 | 3 / 33 | 3 / 33 | 3 / 33 |
| K4: ≤ −950 HU, strictly above 5 % | 3 / 33 | 3 / 33 | 3 / 33 | 3 / 33 |
| K3: < −950 HU, at or above 5 % | 3 / 33 | 3 / 33 | 3 / 33 | 3 / 33 |
| K2: < −950 HU, strictly above 5 % | 3 / 33 | 3 / 33 | 3 / 33 | 3 / 33 |
| Earlier 15 % rule | 0 / 33 | 0 / 33 | 0 / 33 | 0 / 33 |
| Scans between 4 and 6 % | 0 | 0 | 0 | **1** |
| Highest value below 5 % (K1 counting) | 3.80 % | 3.97 % | 3.95 % | 4.13 % |
| Lowest value above 5 % | 11.23 % | 10.55 % | 11.72 % | 11.07 % |

3 / 33 is 9 %. This is a property of this sample, not a frequency of disease.

**Crossings:** 0 up and 0 down for every pair of methods, and 0 between any two rules. The three scans now meet a criterion that they did not meet at 15 %. That is the effect of the new threshold, not of the measurement.

## 6. What each step changes (points of LAA-950, at or below −950 HU)

| Step | Median | Range | Up / down |
|---|---|---|---|
| Vessels removed | +0.018 | 0.000 to +0.534 | 33 / 0 |
| Airway lumen removed (with one-voxel ring) | −0.023 | −0.115 to +0.003 | 3 / 30 |
| Airway wall removed | +0.003 | 0.000 to +0.078 | 33 / 0 |
| **Edge trimmed** | +0.002 | **−0.682 to +0.240** | 19 / 14 |
| Trachea, aorta, heart | 0 | 0 | no effect |

Each value is the average over all possible orders of the steps, so the steps add up to D − A.

| Pair | Median | Range | Up / down / same |
|---|---|---|---|
| B − A | −0.016 | −0.687 to +0.176 | 8 / 25 / 0 |
| C − A | −0.009 | −0.069 to +0.527 | 11 / 22 / 0 |
| D − A | −0.009 | −0.167 to +0.743 | 12 / 21 / 0 |
| D − B | +0.018 | 0.000 to +0.599 | 28 / 0 / 5 |
| D − C | +0.002 | −0.693 to +0.254 | 24 / 4 / 5 |

- Vessel removal always raised the value. It moved one scan into the 4–6 % band together with the other steps.
- **Edge trimming has the largest single effect, and it is a decrease.** In that scan the edge layer holds much low-density lung (`54` §4).
- The counts of "up" and "down" differ slightly from `10`, which compared rounded values.

## 7. Regions (exploratory)

The 5 % criterion is **not** applied to regions. Values: at or below −950 HU.

| Region | A, median (max) | D, median (max) | D − A, median (range) |
|---|---|---|---|
| Right / left lung | 0.26 (13.4) / 0.30 (12.3) | 0.26 (14.1) / 0.32 (13.1) | −0.007 (−0.248 to +0.741) / −0.003 (−0.079 to +0.783) |
| Upper / lower lobes | 0.18 (13.6) / 0.22 (12.2) | 0.14 (14.5) / 0.18 (12.9) | −0.001 (−0.343 to +0.900) / −0.013 (−0.141 to +0.729) |
| Right upper | 0.17 (13.8) | 0.15 (14.6) | −0.006 (−0.666 to +0.797) |
| Right middle | **0.42 (16.1)** | **0.45 (17.0)** | +0.001 (−0.062 to +0.964) |
| Right lower | 0.17 (13.4) | 0.15 (14.1) | −0.013 (−0.211 to +0.764) |
| Left upper | 0.25 (14.1) | 0.21 (14.9) | 0.000 (−0.085 to +0.984) |
| Left lower | 0.26 (10.8) | 0.21 (11.5) | −0.009 (−0.119 to +0.688) |

Method choice changes a single lobe by up to 1 point. Perc15 was not saved for right, left, upper and lower regions, so it is missing there.

## 8. Five-scan addendum (separate; never added to the 33)

All five used a soft kernel.

| | A | B | C | D |
|---|---|---|---|---|
| Below −950 HU, median (range) | 0.098 % (0.007–2.323) | 0.087 % (0.007–2.301) | 0.088 % (0.007–2.391) | 0.093 % (0.007–2.433) |
| At or below, median (range) | 0.102 % (0.007–2.553) | 0.091 % (0.007–2.538) | 0.092 % (0.007–2.635) | 0.098 % (0.008–2.684) |
| Voxels at −950 HU, maximum | 29,760 | 29,294 | 29,655 | 29,241 |
| At or above 5 % (all four rules) | 0 / 5 | 0 / 5 | 0 / 5 | 0 / 5 |
| Above 15 % | 0 / 5 | 0 / 5 | 0 / 5 | 0 / 5 |

No crossings; none in the 4–6 % band. With five scans, an interval has no useful meaning and is not given.

## 9. Limits

- Development scans from one public source; 26 of 33 have less than 1 % low-density lung.
- Kernel and LAA-950 level are mixed: the three highest scans are all sharp-kernel.
- Masks have not been checked by a person. The tables will be repeated without scans that fail.
- The threshold was not tuned, and no scan was added to obtain borderline values.
- **To study 5 % properly we need smooth-kernel scans between about 3 and 8 %** (`56` §5).

## 10. Amendment, 2026-12-26 (independent review)

The text above is unchanged. Details: `71`.
- "No scan between 4.2 and 10.5 %" holds for the inclusive rule. Under **all** methods and both rules, the empty range is **4.13 to 10.22 %**.
- "No scan changed side" does not mean that the methods are equivalent.
- The three scans at or above 5 % are sharp-kernel scans. They are not shown to be false positives.
- D − B: 28 up, 5 unchanged with exact counts. The older "24 up, 9 unchanged" used rounded values.
