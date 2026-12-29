# 63. Comparison with other software: readiness and protocol (proposal)

> **Update 2026-12-26:** stage 1 is done: `67`. QIDW access is uncertain: `70`. Stage 2 as described here is not approved.
>
> **Update 2026-12-29:** a small pilot with other segmentation programs is done: `91`–`94`.

*2026-12-26. Nothing was installed, requested or downloaded. It extends `56` §5 and uses `52`.*

## 1. What the "1.2 points" of Kirby 2020 mean

Checked in the full text ([doi](https://doi.org/10.1002/mp.14130), PMC7944589).

| Question | Answer |
|---|---|
| Statistic | **reproducibility coefficient**: 1.96 × √(2 × variance between programs). Two programs measuring **the same images** should differ by less than this in about 95 % of cases |
| Value | 1.2 points of LAA-950; 95 % interval 1.0–1.4; single programs 0.9–1.5 |
| Not to be confused with | **average difference** of one program from the mean of the others: up to ±0.46 points |
| Programs | 8 (4 academic, 4 commercial), anonymous; a ninth withdrew |
| People | 50 COPDGene participants, 10 in each GOLD grade 0–4 |
| Images | full inspiration, smooth kernels (B31f, Standard, B), slices 0.625–0.75 mm, 200 mAs |
| Voxel rule | below −950 HU |
| Region | each program's own. Asked to remove at least trachea and main bronchi, and vessels "without instruction on the amount". No noise filter |
| Not included | repeat scans, other kernels, lobes, accuracy |

**Consequences**
- It describes agreement on well-controlled scans. The authors say the findings may apply only to similar standardised studies.
- **We do not adopt it as our tolerance.** It is a published yardstick to put beside our result.
- It is not a margin around 5 %, and it does not show that any program is right.
- `56` proposed ±0.5 and ±1.5 points as targets. These are engineering suggestions and are **withdrawn as pass limits** until the lead sets limits with a reason.

## 2. Readiness

| Candidate | Ready? | Missing |
|---|---|---|
| **3D Slicer + SlicerCIP** (open source) | **nearest** | approval to install; test that our masks load in the right position |
| Chest Imaging Platform, command line | partly | a working Windows build or a container was not checked. Gives Perc15, which we did not find in the SlicerCIP module |
| Commercial software at the institution | unknown | **ask which product and version is already there** |
| Other vendors | not ready | contact, terms, price; region rule mostly not disclosed |
| **QIBA / QIDW reference scans** (the 50 people above) | data exist | free registration described by RSNA; user agreement not public; not confirmed that the set is still available |

## 3. Protocol

**Stage 1. Same scan, same mask (SlicerCIP).** Tests arithmetic only.
- Input: 10 development scans and the synthetic scans with known answers.
- Our Method A–D masks are loaded; the program calculates LAA-950 below −950 HU and the volume.
- Expected: identical counts. Any difference is explained before stage 2.

**Stage 2. Same scan, own mask.** Tests segmentation and region together.
- Input: the same series for both, proven by file hash. One series per person.
- Preferred data: the QIBA set. Institutional scans only after ethics approval. CT-RATE scans never go to a vendor.
- 50 people, spread over low, middle and high LAA-950, at least 15 of them between 3 and 8 %.

**Rules for both stages**
1. **Main comparison: Method A. Method D is always reported beside it** (`56` §5). For the QIBA set, all four methods are reported, because those programs removed an unknown amount of vessels.
2. Compare the **same counting rule**. If the other program does not state its rule, report both of ours.
3. Record version, settings, noise filter and kernel handling. Defaults first, noise filter off second.
4. The person running the other software does not see our values.
5. Failures are counted and shown. Results with and without corrected masks are kept apart.
6. Our method is not changed because of the result.

**Analysis**
- Average difference and 95 % limits of agreement, with intervals, resampling people.
- The reproducibility coefficient, calculated as in Kirby, so the numbers can be compared.
- Mean and largest absolute difference; separately for scans between 3 and 8 %.
- 5 % criterion: number of scans on different sides, and how far each is from 5 %.
- Lobes and Perc15 as secondary results.
- Largest differences: compare the masks to find the cause.

**No program is the truth.** Agreement means interchangeable, not correct.

## 4. Needed to start

| Step | From |
|---|---|
| Install 3D Slicer and SlicerCIP | approval |
| Register at QIDW and read the agreement | approval; an account in the name of a person |
| Which emphysema software does the institution have? | clinical lead |
| Limits of agreement that would be acceptable, with the reason | clinical lead and project lead, **before** stage 2 |
