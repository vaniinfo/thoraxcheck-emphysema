# 64. Lung-edge experiment: protocol (proposal)

> **Update 2026-12-26:** stage 1 is done: `66`. The targeted method failed two criteria. No method is adopted, and stage 2 is not approved.

*2026-12-26. **Not implemented, not run.** It turns the concept in `54` §7 into a test.*

## 1. Question

Which edge method removes the most non-lung tissue while losing the least real edge lung?

In our 33 scans, edge trimming had the largest single effect on LAA-950: up to 0.68 points **down** (`60`). We cannot say if that was an error removed or emphysema lost. **This experiment is designed to tell the two apart.**

## 2. The four methods

| Arm | Rule | Fixed in advance |
|---|---|---|
| E0 | segmentation as it is | – |
| E1 | one voxel removed (Methods B and D today) | – |
| E2 | everything within *d* mm of the outer surface removed | *d* = 0.5, 1.0, 1.5 mm; 1.0 is the main one |
| E3 | targeted: remove tissue joined to the chest wall, diaphragm or mediastinum, and mixed voxels in a 1.0 mm band; keep low-density edge lung | dense limit and band width, set on synthetic data only |

Vessel and airway removal is the same in all arms. Fissures are not an outer edge.

## 3. How to tell non-lung tissue from edge lung

LAA-950 alone cannot decide: a method that deletes emphysema and one that deletes chest wall can give the same number. So every **removed voxel** is sorted against a reference:

| Removed voxel is | Meaning |
|---|---|
| non-lung in the reference | **correct** |
| lung, normal density | loss of lung |
| lung, at or below −950 HU | **loss of possible emphysema** (the most serious error) |
| marked "uncertain" by the reader | reported apart, never counted as right or wrong |

Main results, both required:
1. **Non-lung tissue removed**, % of all non-lung tissue in the mask.
2. **Edge lung lost**, mL and %, with low-density edge lung shown separately.

LAA-950 change is a secondary result.

**An air-filled false edge** (skin folds, gas in bowel, sharp-kernel artefact next to a rib) is also low in density. That is why the reference must come from a person, not from HU.

## 4. Stage 1: synthetic lungs (exact truth)

- Lung of known shape with a blurred edge like that of a real scan.
- Planted: chest wall inside the mask (1, 2, 4 mm); paraseptal emphysema (rows of 3–10 mm air spaces, wall under 1 mm) touching the edge; a large bulla; a dense scar at the edge; a rim artefact.
- **Voxel sizes:** 0.7 mm in plane with slices of 0.7, 1.0, 1.5, 3.0 and 5.0 mm. Smooth and sharp blur, two noise levels.
- **Same object, different voxel sizes:** a good method gives the same answer. E1 is expected not to: it removes 0.7 mm at the sides but 3 mm at the top with 3 mm slices.
- E2 with 1 mm removes nothing at the top when slices are 3 mm. **Rule: if slices are thicker than *d*, the scan is reported as "edge not resolvable" and not corrected.**

**Go on only if** E3 loses less planted emphysema than E1 at every voxel size up to 1.5 mm, and its bias in LAA-950 is known. If not, use E2 with a separate edge report.

## 5. Stage 2: real scans (needs readers)

- Development scans only; no Cohort A, B or C. **All settings fixed after stage 1.**
- 12 scans: the 6 with the largest difference between Methods C and D, and 6 at random. The scan with 77 mL of low-density edge comes first. Chosen by edge volume, not by disease label.
- For each scan, 12 patches of 30 × 30 mm along the edge: apex, side, front, back, diaphragm, mediastinum; right and left.

| Reference needed | By whom |
|---|---|
| True lung edge drawn in each patch: lung, non-lung, uncertain | trained reader (R1), without seeing any method |
| Same patches again, all or at least a third | thoracic radiologist (R2), independently |
| Label for low-density edge areas: **paraseptal emphysema, bulla, artefact, uncertain** | thoracic radiologist |
| Rule for disagreement | third reading or discussion, written before the start |

144 patches in total. Agreement between the readers is reported first: **no method can be judged finer than the readers agree.**

**Analysis:** results per scan, then averaged over scans, because patches of one scan are not independent. E3 against E1 as the main comparison; intervals by resampling scans. By location (apex and base separately) and by slice thickness. With 12 scans this is a **pilot**: it shows direction and size, not proof.

## 6. Stopping and decision

- Stop if readers disagree on more than a third of the low-density edge areas. Then the definition must be settled first.
- E3 is proposed for a new engine version only if it removes at least as much non-lung tissue as E1 **and** loses less low-density edge lung in both stages.
- No setting is changed after stage 2 has started. No choice is made from the 5 % criterion, report labels or a wish for higher or lower LAA-950.

## 7. Needed

Approval of stage 1 (synthetic, no patient data); two readers for stage 2; a drawing tool; answers to the questions in `54` §9.
