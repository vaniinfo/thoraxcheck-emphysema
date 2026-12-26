# 21. Phase 2 interpretation: corrections and the PQ-71 lobar crossing

*2026-12-25, Phase 3 section 1. No number changed. Docs `10`, `11` and `18` were corrected in place; each has a dated correction note at its end. The delivered Phase 2 review package (`review_packages/parenchyma_phase2/`) is a historical snapshot and was not edited; the Phase 3 package carries the corrected text.*

## 1. Corrections

| Was | Now | Why |
|---|---|---|
| "predominantly near-normal sample", "near-normal lungs", "The sample is near-normal" | "predominantly low LAA-950 values"; "lungs with very low LAA-950" | LAA-950 alone does not show that a lung is normal. Fibrosis, small-airway disease, other disease or poor inspiration can coexist with a low LAA-950, and no clinical read was used |
| "One lobe changes class" listed among whole-lung findings | Whole-lung classification agreement and lobar threshold crossings are reported separately | They answer different questions; the 15 % criterion is a proposed whole-lung research criterion |
| Lobar values compared with 15 % without qualification | Lobar values are compared with 15 % only to show where a method change moves a value across that number. The criterion is **not assumed to apply to individual lobes** | No lobar threshold was proposed by the clinical lead or validated |
| Statements on the vessel effect without range | "Observed only up to about 13 % whole-lung LAA-950; not extrapolated to more extensive emphysema" | The sample has no scan above 13.4 % under any method |

**Retained:** the 15 % LAA-950 whole-lung value stays as a **proposed research criterion** of the clinical lead. It is not a validated or diagnostic threshold, and which method it is meant for is still open (Q-C1).

## 2. Two separate results

**Whole-lung classification agreement.** 33 of 33 scans are on the same side of 15 % under methods A, B, C and D (all below). Agreement is complete, but it is uninformative: there is only one class, so kappa is not defined. The sample contains no scan near 15 %.

**Lobar threshold crossing.** Among 165 lobes (33 × 5), one lobe lies on different sides of 15 % depending on the method. It is the right middle lobe of PQ-71 (§3). One other lobe (PQ-21, right middle lobe) is above 15 % under all four methods. The proposed criterion does not apply to lobes, so neither lobe is "classified".

## 3. PQ-71 right middle lobe (documented separately)

**Observed (run `runs/PQ2_parenchyma_existing_masks_20261225_074000`, `cases/PQ-71.json`):**
- Method B is just below 15 %; methods A, C and D are above. The four values lie within about 1.3 percentage points.
- The whole-lung value of PQ-71 is well below 15 % under every method.
- Exact values are in the run file and in the Phase 3 package's `local_only/` folder, not in this public document.

**Why B differs (decomposition from the Phase 2 component table, exact, not estimated):**
- B removes about 5 % of the lobe's volume; most of it is the frozen 1-voxel edge erosion (the rest is the dilated airway lumen).
- The eroded edge voxels have more low-attenuation voxels than the rest of the lobe. Removing them lowers the lobe's LAA-950 by about half a point (Shapley contribution of erosion, A → D: −0.51 points).
- Arteries and veins raise it (about +0.35 points each), as in every other scan (`11`).

**Scan factors that make this lobe sensitive (technical facts):**
- The right middle lobe is the smallest and thinnest lobe; an edge layer is a larger share of it.
- PQ-71 has 3 mm head-foot spacing. One 6-connected erosion step removes a 3 mm layer at the top and bottom of the lobe and a 0.34 mm layer at its sides, so the removed share depends on the lobe's shape and the slice spacing.
- Sharp kernel (Philips L), which raises noise and LAA-950 (`22`).

**Not known:** why the edge voxels have lower attenuation. Possible explanations include lobe-mask errors at the fissures, partial volume with the adjacent lobe or the chest wall, or real subpleural low attenuation. No image has been reviewed. The lobe is in the Level 2 visual QA set (`26`).

**Not concluded:** that any method is "right" for this lobe; that the lobe is or is not emphysematous; that the effect generalises. One lobe in one scan is an example of method sensitivity, not an estimate of how often crossings happen.

## 4. Not extrapolated

All observed method effects (direction, size, share from vessels) come from scans with whole-lung LAA-950 up to about 13 %. Lungs with more extensive emphysema have a different HU distribution and different vessel and airway calibre. The effects may differ there. This sample cannot tell.
