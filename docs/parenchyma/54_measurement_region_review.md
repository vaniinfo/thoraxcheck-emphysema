# 54. The measured lung region: review of Methods A–D and a proposal

*2026-12-26. Review of the code as it is (`src/lung_ct/parenchyma/methods.py`, `src/lung_ct/qct/engine.py`, `configs/qct_engine_v1.json`). No method was changed, no new method was coded and nothing was measured. All numbers are from `10` and `11` (33 development scans).*

## 1. Does Method D match what the clinical lead asked for?

**Partly. It is the closest existing method, but not a full match.**

| Clinical request | Method D today | Match |
|---|---|---|
| Keep lung parenchyma | the five segmented lobes, minus the exclusions below | yes |
| Remove tissue bordering the lung | removes a **fixed layer one voxel deep** all around, whatever the tissue is | **no**: it trims, it does not recognise tissue |
| Exclude airway lumen | segmented lumen, plus one voxel around it | yes, for segmented airways |
| Exclude airway wall | segmented wall | yes, for segmented walls |
| Exclude pulmonary arteries and veins | both segmented trees | yes, for segmented vessels |
| All vessels and airways removed | small ones remain; the masks have not been reviewed by a person | **not shown** |
| Do not lose real emphysema | nothing protects low-density tissue at the lung edge | **no** |

**Recommendation until a better boundary method is approved:** show Method D next to Method C. The two differ by the edge layer and the ring around the airways, so a large difference between them flags a scan whose edge must be looked at.

## 2. What each method does, exactly

| Step | A | B (frozen) | C | D |
|---|---|---|---|---|
| Start | five lobe masks joined | same | same | same |
| Edge | – | one erosion step (6 neighbours) | – | one erosion step |
| Airway lumen | – | lumen grown by one voxel | lumen as segmented | grown lumen |
| Airway wall | – | only where the grown lumen covers it | yes | yes |
| Arteries, veins | – | – | yes | yes |
| Trachea, aorta, heart | – | – | yes (no effect: never inside the lobe masks) | yes (no effect) |

- **Overlaps are counted once.** Exclusions are joined before they are removed. For the report, each removed voxel is assigned to one cause in a fixed order: edge, airway, vessel, mediastinal.
- **LAA-950 uses strictly below −950 HU.** The value at or below −950 HU is stored beside it.
- **No voxel is removed because of its HU value** in any method.

## 3. The clinical lead's expectations against our data

| Expectation | Observed (33 scans, each step alone) |
|---|---|
| Removing vessels raises LAA-950 | **Confirmed:** up in 33 of 33. Median +0.017 points, maximum +0.51 |
| Removing airway lumen lowers LAA-950 | **Confirmed in 30 of 33.** Median −0.024 points; the other three rose by 0.001 at most |
| Removing airway wall | up in 33 of 33, small (maximum +0.09) |
| Trimming the edge | **no fixed direction:** up in 17, down in 16; from −0.67 to +0.22 |

The steps are small because most of these scans have little low-density lung. They grow with LAA-950 (`10` §4).

## 4. Three different things happen at the lung edge

| What | Should it be removed? | What one-voxel erosion does |
|---|---|---|
| **Tissue wrongly included** (chest wall, diaphragm, mediastinum, hilum) | yes | removes only the outer voxel; a thicker mistake stays |
| **Partial-volume voxels** (lung and chest wall mixed) | yes, ideally | removes most of them, at an uncontrolled depth |
| **Real edge lung, including paraseptal emphysema** | **no** | removes it as well |

Erosion removed a median of 215 mL (101–342 mL) per scan. Usually the layer was slightly denser than the lung. **In one scan it held 77 mL below −950 HU**, and one lobe moved across the old 15 % line because of it. No physician has looked at that scan yet, so we do not know if this is paraseptal emphysema, a bulla or a segmentation error.

**Uneven voxels.** One step removes one voxel in each direction. With 0.7 × 0.7 × 3.0 mm voxels that is 0.7 mm at the sides but 3.0 mm at the apex and base. The apex is a common place for paraseptal emphysema.

## 5. Risks in the vessel and airway masks

- **Too loose:** median density inside the vessel masks is about −450 HU, so they include lung around the vessels. In one scan up to 3.4 % of the vein mask was below −950 HU.
- **Leak:** if the airway mask spreads into emphysema, real emphysema disappears from the result. This was seen with other software (L02 in `51`).
- **Too short:** small vessels stay in the measured lung. A median of 2.3 % of Method C lung is above −500 HU, for whatever reason.
- **Double trimming:** the airway wall is removed both by growing the lumen and by the wall mask, and the ring can include healthy lung.

## 6. Options for the edge

| | Fixed voxel erosion (now) | Erosion by distance in mm | **Proposed: tissue-aware edge with a protected report** |
|---|---|---|---|
| Rule | one voxel | all voxels closer than *d* mm to the surface | remove outside tissue and the mixed layer; keep and report low-density edge lung |
| Same depth in all directions | no | yes, within the limits of the voxel size | yes, same limits |
| Same depth between scans | no | yes | yes |
| Removes thick segmentation errors | no | no | yes, if connected to the chest wall or mediastinum |
| Protects paraseptal emphysema | no | no | yes, and shows how much was at stake |
| Uses HU to decide | no | no | **yes: this needs care, see below** |
| Work and testing | done | small | larger |

**A limit of distance erosion.** With 3 mm slices and a 1 mm distance, no layer is removed at the apex and base, because the nearest outside voxel centre is 3 mm away. Thick slices cannot support a thin, even trim. Such scans should be flagged, not "corrected".

## 7. Proposed method ("Method E", concept only)

1. **Correct the lung outline.** Find dense voxels in the mask that touch the chest wall, diaphragm or mediastinum. Remove them only if they join tissue outside the lung. Dense areas inside the lung (consolidation, scar, nodules) stay.
2. **Define an edge band in millimetres** from the outer surface. The depth comes from image sharpness and voxel size, **fixed before any LAA-950 is computed**. Fissures are not an outer surface and are not trimmed. Mediastinal and chest-wall surfaces are recorded separately.
3. **Sort the band.** Voxels that are clearly mixed with outside tissue are removed. All others stay.
4. **Remove airways and vessels** as in Method D, but measure the ring around the lumen in millimetres too.
5. **Always report the edge separately:** volume of the band, its low-density volume, and LAA-950 with and without it.
6. **Raise a flag** when the band holds a relevant amount of low-density lung. A person then decides between paraseptal emphysema, bulla and error. No automatic decision.

**Known bias to test first.** If only dense edge voxels are removed and light ones kept, LAA-950 can only rise. The effect must be measured on synthetic lungs with a known answer, against the alternative of removing the whole band. If the bias cannot be bounded, the simple distance trim with a separate edge report is the better choice.

**Sharp kernels** can create false low values next to the chest wall. The method must therefore be tested on both kernels before it is trusted.

## 8. How it would be tested (needs approval)

1. Synthetic lungs: known volume, known LAA-950, a mixed edge layer, planted paraseptal emphysema, voxels from 0.7 to 3 mm.
2. Development scans only, with the depth already fixed.
3. Radiologist review of the edge on scans where C and D differ most. The scan described in section 4 comes first.
4. Only then a new engine version. Engine 1.0.0, Methods A–D and viewer v1.15 stay as they are.

## 9. Questions for the clinical lead

1. Should areas of scar, consolidation or collapse count as lung parenchyma? Today they do.
2. Should large bullae count as emphysema? Today they do, if they are inside the lung mask.
3. Is it enough to remove the vessels that can be segmented, with the remaining small ones stated?
