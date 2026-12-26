# 25. HU-range and orientation exclusion audit, and the separate addendum

*2026-12-25, Phase 3 section 2 (Q-P2-1 and Q-P2-2 approved with safeguards). Evidence run `runs/PQ3_exclusion_review_20261225_142435` (script `scripts/parenchyma_exclusion_review.py`; no LAA or −950 quantity computed). Rules `configs/parenchyma_phase3_addendum_v1.json`, frozen after the evidence review and **before** any addendum measurement (SHA-256 2d35bed0…, recorded in `runs/test_logs/addendum_config_frozen_sha256.txt`). Addendum run `runs/PQ3A_addendum_20261225_144650` (script `scripts/parenchyma_phase3_addendum.py`). **The 33-scan Phase 2 analysis is unchanged.***

## 1. What was reviewed

The 7 scans that Phase 2 excluded under E4 (HU range, 5 scans) and E1 (QC record, 2 scans). Evidence per scan:
- the DICOM metadata (manufacturer, kernel, rescale, orientation, patient position);
- the conversion record (padding replaced, flips);
- dense voxels above +3071 HU: their components, location and distance to the lung;
- voxels below −1024 HU by location;
- reference tissues (air outside the body, trachea, aorta, heart);
- artifact reach: share of the lung within 20 / 50 mm of metal in the body;
- corruption signs: non-finite values, constant planes, plane-to-plane jumps of the median body HU;
- geometry against the metadata;
- for the E1 scans, organ positions in patient (RAS) coordinates.

The same evidence was collected for all 42 frame scans, so the thresholds could be compared with the measured scans.

## 2. Correction to the Phase 2 record

Phase 2 listed the two E1 scans as "awaiting a laterality check". In fact, both had **failed** the project's existing anatomical check in the verified QC run:
- PQ-75: heart centroid close to the lung midline;
- PQ-98: liver not below the heart.

Phase 2 used the earlier, unverified QC record, which only said "not verified". The decision is the same (excluded). The description in `10` §1 was incomplete.

## 3. Frozen rules (summary)

**Rule A replaces only the E4 upper bound (4095 HU):**
- A maximum above +4095 HU is not a reason to exclude.
- A scan stays excluded if any of these holds:
  - dense voxels (> +3071 HU) lie inside the lung;
  - the reference tissues are implausible (outside-body air median not in −1050 to −900 HU, or aorta median not in −100 to +500 HU), which suggests an invalid HU conversion;
  - artifact reach is material: ≥ 0.1 % of the lung within 20 mm of metal, or ≥ 20 % within 50 mm, or > 0.5 % of the lung below −1024 HU;
  - there is a corruption sign: non-finite values, constant planes, or a plane-to-plane median jump > 200 HU;
  - the geometry disagrees with the metadata.
- Any lung within 50 mm of metal is flagged for Level 2 visual QA.

**Rule B replaces the E1 record for left / right.** Laterality is resolved when all of these hold:
- B1: the metadata and geometry agree (axis-aligned affine, standard ImageOrientationPatient, PatientPosition recorded, no flip at conversion);
- B2: the three-lobe lung is on the patient's right;
- B3: the liver is right of the trachea;
- B4: the trachea is above the heart;
- B5: no corruption or geometry finding.

A heart centroid near the midline, or a liver dome above the heart centroid, is recorded as a flag, not used as a laterality test. Otherwise the scan is "pending local human review" and is not measured.

**Transparency:** the numeric thresholds in A were chosen after seeing the evidence of the 42 frame scans. They are a pragmatic rule for this addendum, not validated cut-offs. Across the 42 scans:
- plane-to-plane jumps were ≤ 73 HU in every measured scan, against 461 HU in one excluded scan;
- lung voxels below −1024 HU were ≤ 0.06 % everywhere except one excluded scan (2.1 %).

## 4. Audit result (research codes; technical evidence only)

| Scan | Phase 2 reason | Category | Key evidence | Decision |
|---|---|---|---|---|
| PQ-66 | E4 | legitimate extended range | one small dense object far from the lung; extended-range rescale; reference tissues normal; no artifact reach | **eligible** |
| PQ-94 | E4 | metal | small dense objects, none within 20 mm of the lung; under 1 % of the lung within 50 mm; references normal | **eligible**; Level 2 QA flag |
| PQ-61 | E4 | metal | dense objects, none within 20 mm of the lung; under the 50 mm limit; references normal | **eligible**; Level 2 QA flag |
| PQ-46 | E4 | metal; pixel padding (replaced at conversion) | dense objects; reach below both limits; references normal | **eligible**; Level 2 QA flag |
| PQ-95 | E4 | metal; pixel padding; possible saturation of metal values (outside the lung) | above the limits for lung within 20 mm and 50 mm of metal and for lung below −1024 HU | **remains excluded**: the artifact may materially affect the lung; pending local human review |
| PQ-75 | E1 | laterality record only | B1–B5 pass (three-lobe lung right, liver right, standard orientation, HFS); flag: heart centroid near the midline | **eligible** (laterality resolved by metadata, geometry and anatomy; visual confirmation in Level 1) |
| PQ-98 | E1 | corruption suspected | B1–B4 pass, but the median body HU jumps between adjacent planes, and the heart mask is implausibly long | **remains excluded**: possible corrupted or stitched series, or segmentation failure; pending local human review |

No scan was excluded solely for legitimate high HU. No case of invalid HU conversion or geometry error was found among the 7.

## 5. Addendum (measured separately)

- 5 scans eligible under the frozen rules; **5 measured**, 0 excluded at measurement. The unchanged PQ2 requirements E2, E3 and E5–E9 were applied.
- Code path: the PQ2 worker, unchanged, with only the E4 upper bound lifted to the int16 limit and the E1 record replaced by rule B.
- Frozen method B was identical to the frozen engine on all 5 scans.
- QCT engine 1.0.0 cross-check: identical on all 5 scans (voxels, mean, median, SD, Perc15, removed voxels and LAA, every method and region).

**Aggregate (n = 5; per-scan values only in the run and in the package's `local_only/`):**
- all 5 are soft-kernel scans;
- whole-lung LAA-950 is below 3 % under every method in every scan, so all 5 are below the proposed 15 % research criterion under every method (agreement 5 / 5);
- no lobe lies on different sides of 15 % between methods;
- D − B is ≥ 0 in all 5 scans, as in Phase 2.

**Interpretation:** the addendum adds five scans with low LAA-950 values. It does not change any Phase 2 conclusion and does not inform the region near 15 %. It is reported next to, not pooled into, the 33-scan analysis.

## 6. Pending

- Level 1 visual QA of the 5 addendum scans (`26`). Their QC pages: `runs/PV6_addendum_qc_pages_v112_*/`. Level 2 for the three flagged metal scans (PQ-46, PQ-61, PQ-94) and for PQ-75 (laterality confirmation).
- Local human review of PQ-95 (artifact reach) and PQ-98 (possible corruption). They stay excluded until then.
