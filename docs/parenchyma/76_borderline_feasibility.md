# 76. Scans near 5 %: what our existing scans can offer, and amendment to protocol 69

*2026-12-26. Audit approved as P04 (D46); publication of totals D45. Protocol `69` is kept as it was. The design was committed before the run (`0aee691`, `configs/borderline_feasibility_v1.json`).*

> **Amendment of 2026-12-26 (Q05, D49). It replaces the wording below where they differ. The counts are unchanged.**
> - **Exploratory:** 79 of 100 attempted scans were measured. They are *not* confirmed as suitable for the criterion of viewer v1.17: the masks are coarse, and contrast, thickness and breath are not fully recorded.
> - **"The scans we already have are not enough" is too broad.** Correct: *the scans measured so far do not fill the groups.* 66 suitable patients were not measured, and no statement is made about them or about CT-RATE as a whole.
> - **The "about 1,300 patients" is arithmetic from one single patient, not a forecast.** It means *measured* patients. With the refusals seen here (21 of 100), about 1,700 scans would have to be attempted. For groups with no patient there is no estimate.
> - The 21 refusals may bias the shares. In 18 of them the high values lie away from the lung mask; their origin is not confirmed (`82`).
> - **Why an outside source is still preferable:** it is chosen for COPD, so moderate and high values are expected more often, and acquisition is recorded better. Neither has been checked for a data release (`84`).

## 1. Answer

**The scans we already have are not enough.** Among 79 measured patients, one lies between 3 and 8 %. The study needs 34. At this rate about 1,300 patients would be needed for the 17 patients between 3 and 5 % (plausible range 250 to 7,600). None was found at or above 5 %, so no estimate is possible for that group, only a minimum.

## 2. What was available

| Step | Scans or patients |
|---|---:|
| Scans on disk in the development frame | 483 scans, 468 patients |
| Removed: protected or already seen by readers | 230 |
| Removed: already used in the 33 + 5 scan analyses frame | 40 |
| Patients left | 198 |
| Quality check not passed | 5 |
| Sharp kernel: separate group, not measured | 27 |
| **Suitable, soft kernel** | **166** |
| Taken in a fixed random order (limit 100) | 100 |
| Refused by the program (highest HU above 4095) | 21 |
| **Measured** | **79** |

Only Method A was calculated, at or below −950 HU. Methods B–D, report labels and reader impressions were not used.

## 3. Result

| Method A | Patients | Share (95 % interval) |
|---|---:|---|
| below 1 % | 75 | 94.9 % (87.7–98.0) |
| 1 to below 3 % | 3 | 3.8 % (1.3–10.6) |
| 3 to below 5 % | 1 | 1.3 % (0.2–6.8) |
| 5 to below 8 % | 0 | 0 % (0–4.6) |
| 8 to below 15 % | 0 | 0 % (0–4.6) |
| 15 % or more | 0 | 0 % (0–4.6) |

An automatic check flagged 18 of the 79 for a possibly shallow breath; all 18 were below 1 %. Without them, one of 61 lies between 3 and 8 %.

**Cost:** under 4 minutes on this computer (28 CPU-minutes), no graphics card, no download.

## 4. Limits

- **Coarse masks.** All 166 scans have only the fast 3 mm lung masks. They are good enough for this count, not for a study of the lung edge.
- **21 refusals.** HU values this high fit metal, or a scanner setting with a wider HU range. The cause was not checked. The rule protects against wrong HU and was not changed. If refusal is related to disease, the shares above are biased.
- **Metadata.** Contrast and slice thickness are not recorded in this dataset. No scan could pass the full check of viewer v1.17 (`73`).
- **Earlier use.** These are development scans. An older, rougher density value exists for them; it was not read. They can never be an independent test.
- One hospital source. The shares do not describe patients in general.

## 5. Amendment 1 to protocol 69 (proposal; needs approval)

| Topic | Amended rule |
|---|---|
| Sampling | one scan per patient, random order with a stored seed, taken in order until a group or the limit is full |
| Groups | <1; 1 to <3; 3 to <5; 5 to <8; 8 to <15; ≥15 %. **Lower limit included, upper limit not.** Placed by exact voxel counts, never by a rounded percentage. This replaces "8 to 15" and "above 15" |
| Measurement for placing | Method A, whole lung, at or below −950 HU. B–D only after the list is closed |
| Comparable scans | soft kernel; spacing and thickness ≤3 mm; no contrast; full inspiration; **all recorded**. A scan with a missing item goes into a separate "incomplete" group |
| Sharp kernel | separate group, never pooled, never compared with 5 % |
| Masks | the same full-resolution segmentation for every scan. Fast masks are not mixed in |
| Enrichment | groups are filled on purpose. Shares and crossing rates describe the sample only. A population rate needs weights from the screening counts, with its wide interval |
| Failures | counted in every group and step with the reason, including refusals for high HU. No replacement by hand |
| Clinical difference | obtained in writing (`75`, question 6) **before** any B–D result is calculated |
| Protection | Cohorts A, B, C, the reserves, institutional data and the 33 + 5 scans stay out. The exclusion is made by membership only, without opening reports or images |
| Stop | if a group cannot be filled, its true number is reported |

## 6. Options

| | Option | For | Against |
|---|---|---|---|
| 1 | **Apply for a source with more emphysema, such as COPDGene** (`79`) | many patients with emphysema; known acquisition | application, institution and time needed |
| 2 | Screen new CT-RATE patients | free, quick to start | likely more than 1,000 downloads and segmentations; thickness and contrast not recorded |
| 3 | Computer-made cases: change known scans to lie near 5 % | exact, immediate | shows the arithmetic only, not real disease |
| 4 | Drop the question; always show A–D together | no cost | the question stays open |

**Recommendation: 1.** Meanwhile keep showing the methods side by side. Option 2 is no longer recommended as first step: the "screen 100 patients" of protocol 69 has in effect been done with existing scans.

**Two smaller decisions:** whether to test a separate rule for scans with HU above 4095 (it also cost 15 of 60 pairs in `77`), and whether to compare fast with full masks on scans that have both.
