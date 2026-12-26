# 69. Protocol proposal: scans near 5 %

**Amendment proposed on 2026-12-26: `76` §5 (sampling, exact groups, failures, clinical difference). The text below is unchanged.**

*2026-12-26. **Protocol only (D34).** No scan was selected, downloaded, segmented or measured for it. A frozen configuration and a new approval are needed before any step.*

## 1. Question

How often, and by how much, does the choice of method (A–D) or counting rule move a scan across 5 % **when the scan is near 5 %**?

`60` could not answer this. No scan lay between 4.13 and 10.22 % under any method or rule, and the highest soft-kernel value was 3.01 % (Method D; 2.90 % with Method A).

**What the study cannot answer:** whether 5 % is the right value, whether a scan shows emphysema, or how common borderline scans are.

## 2. Scans

| Item | Rule |
|---|---|
| Source | public development data only |
| Excluded | Cohorts A, B and C, the held-back and candidate reserves, institutional data, and the 33 + 5 scans already analysed |
| Unit | one scan per patient, chosen by a written rule before any measurement |
| Main group | smooth kernel, inspiration, no contrast, slices of 3 mm or thinner, native HU |
| Sharp kernel | a **separate** group, reported apart and never pooled |
| Not recorded | kernel unknown: excluded. Contrast or inspiration not recorded: allowed only if stated for each scan and reported as a subgroup |

## 3. Strata

**Baseline used only to place a scan:** Method A, whole lung, at or below −950 HU, engine 1.1.0, exact counts. Fixed in advance. Method A is chosen because it is the simplest region and the planned comparator for other software.

| Stratum (Method A) | Patients | Share |
|---|---:|---:|
| below 1 % | 8 | 11 % |
| 1 to below 3 % | 10 | 14 % |
| **3 to below 5 %** | **17** | **24 %** |
| **5 to below 8 %** | **17** | **24 %** |
| 8 to 15 % | 10 | 14 % |
| above 15 % | 8 | 11 % |
| **Total** | **70** | |

**Selection**
1. List all eligible patients. Put them in random order with a stored seed.
2. Measure Method A in that order and place each scan in its stratum.
3. Take the first scans in each stratum until it is full. Stop at the screening limit (section 5).
4. **Methods B, C and D are calculated only after the list is closed.**

**Never used for selection:** report text or labels, Method B–D results, visual impression, or whether a scan would cross 5 %.

## 4. Why 70

This is a **feasibility** size, not a power calculation.

| Purpose | Precision with 34 patients (3–8 %) | With all 70 |
|---|---|---|
| Limits of agreement between two methods, uncertainty of each limit | ± 0.58 SD | ± 0.41 SD |
| No crossing seen: highest rate still compatible (95 %) | 10.3 % | 5.1 % |
| 7 of 34 cross (21 %): 95 % interval | 10 to 37 % | – |

So 34 patients can show whether crossings near 5 % are rare or common. They cannot give an exact rate, and **no crossing in 34 would not prove that the methods are equivalent.**

## 5. Feasibility: the main problem

**Finding the scans is harder than measuring them.** Nobody can know LAA-950 before the lung has been segmented. Labels must not be used to find candidates, so every candidate must be downloaded and segmented.

Of our 24 soft-kernel scans, 0 were at 3 % or above with Method A. The true share could still be up to 14 % (95 % limit).

| If this share of patients lies between 3 and 8 % | Patients to screen for 34 |
|---:|---:|
| 10 % | about 340 |
| 5 % | about 680 |
| 2 % | about 1,700 |

**Proposal: two steps.**
1. **Screen 100 random eligible patients.** This gives the share in each stratum, the failure rate, time and storage.
2. The lead then decides: continue, accept fewer patients, or use another source with more emphysema, such as COPDGene (application required).

If a stratum cannot be filled, its true number is reported. No scan is added by other means.

## 6. Analysis, fixed in advance

1. **Main:** B − A, C − A, D − A and D − B in points, for the 34 patients between 3 and 8 %. Median, range and 95 % limits of agreement with bootstrap intervals over patients.
2. Crossings of 5 %, up and down separately, from exact counts, for each pair of methods and for both counting rules. Wilson intervals.
3. For each crossing: distance from 5 %, and which step caused it.
4. All strata: does the difference grow with LAA-950?
5. Failures and exclusions with reasons. Results before and after human QA of the masks.
6. Sharp kernel: the same tables, separate; the criterion is not applied.

**No pass limit** is set. Whether a difference matters is a clinical question and must be answered before the results are seen.

## 7. Enrichment and generalisation

- **The strata are filled on purpose.** The share of scans above 5 %, or the share of crossings among all 70, says nothing about patients in general.
- A rate for the source population needs weighting by the screening shares. It then has a wide interval.
- Selecting by Method A favours scans whose **Method A** value is near 5 %. A scan near 5 % only under Method D can be missed.
- One public source, few scanners, automatic masks. Results may not hold elsewhere.
- **These 70 become development data.** They cannot be used later for an independent test.

## 8. Needed before the start

| Step | From |
|---|---|
| Approval to download and segment, first for 100 patients | project lead |
| Check of the protected lists by someone who may see them, so that no protected patient enters | project lead |
| What size of difference would matter clinically | clinical lead |
| Frozen configuration with seed, committed before the first download | after approval |
| Human QA capacity: 70 scans | study team |
