# Parenchyma workstream: comparative measurement methodology (A–D) and the research criterion

Status: 2026-12-24. Frozen in `configs/parenchyma_feasibility_v1.json` before selection and measurement. The one amendment, made before any case was selected, is recorded in the config. Code: `src/lung_ct/parenchyma/methods.py` (new). **Method B calls the frozen engine's definitions unchanged.**

## 1. Inputs

- **CT:** the local NIfTI in HU, on its native grid. Its sha256 must equal the CT hash in the segmentation manifest, so the masks are known to come from that exact file.
- **Masks (saved TotalSegmentator 2.18.0, no new segmentation):**
  - lobes (`total`);
  - `lung_airways` = airway lumen; `lung_airways_wall`; `lung_arteries`; `lung_veins` (task `lung_vessels`);
  - `trachea`, `aorta`, `heart` (`total`).
- Every mask must have the CT's shape and affine.

## 2. Exact mask operations

Notation:
- `lung` = union of the 5 lobes; a shared voxel is kept by the first lobe in RUL, RML, RLL, LUL, LLL order.
- `erode` = `scipy.ndimage.binary_erosion(·, iterations=1)`, 6-connected cross.
- `dilate` = `binary_dilation(·, iterations=1)`, 6-connected.

| Method | Mask | Purpose |
|---|---|---|
| **A** | `lung` | conventional whole lung or lobe, no internal exclusion |
| **B (frozen)** | `erode(lung)` AND NOT `dilate(airway_lumen)` | existing emphysema methodology (`densitometry.measure` "valid lung"), unchanged |
| **C** | `lung` AND NOT X | parenchyma without segmented airways, vessels or mediastinal structures; no boundary erosion |
| **D** | B AND NOT X | as C, but keeping B's outer-boundary erosion and dilated-lumen exclusion |

Here **X = airway_lumen ∪ airway_wall ∪ lung_arteries ∪ lung_veins ∪ trachea ∪ aorta ∪ heart**, each exactly as segmented (no dilation).

**Rules:**
- **No voxel is removed because of its HU value.** Removal comes only from a segmentation mask, or from the frozen erosion and lumen dilation in B and D.
- **D ⊆ B** and **D ⊆ C ⊆ A**, so every difference has a known source.
- **Double counting is avoided.** X is a union, so a voxel claimed by both an airway and a vessel mask is removed once.
  - Removed voxels are attributed once, in the order erosion → airway → vessel → mediastinal, so the categories add up exactly to the removed total. This is checked per region and per method.
  - Separately reported: raw airway and vessel volumes inside the lung, and their overlap.
  - The `lung_vessels` task writes one label per voxel, so its airway and vessel classes cannot overlap. In PQ1, overlap between all four classes was 0 inside the lung. The small airway–vessel overlap in D (0.4–1.9 mL) comes from B's one-voxel dilation of the lumen reaching into vessel voxels.
- Lobar values use the same masks as the whole lung. Whole-lung values pool voxels.

**Choices to note:**
- D removes the airway wall as well as B's dilated lumen; B removes only the dilated lumen.
- C uses the masks without dilation. The C–D difference is therefore erosion plus the lumen-dilation ring.
- Trachea, aorta and heart are in X for completeness. In PQ1 none of them overlapped the lobe masks: 0 mL removed.

## 3. Measures (per method; whole lung and each lobe)

| Measure | Definition |
|---|---|
| Measured volume | measured voxels × voxel volume / 1000 (mL) |
| Segmented volume | voxels of the lobe(s) as segmented |
| Removed volume, by category | erosion / airway / vessel / mediastinal, attributed once (§2) |
| Airway and vessel volume removed (any), overlap | raw, before attribution |
| Voxels below −950 HU, LAV-950 | strict `<`, as the frozen method |
| LAA-950 (%) | 100 × voxels < −950 / measured voxels; also reported with `≤` (`laa950_le_pct`) and for LAA-910 |
| Mean, median, SD, Perc15 | `densitometry._stats` unchanged (Perc15 = numpy percentile, 'linear') |
| Changes | LAA-950 differences B−A, C−A, D−B, D−A and C−B, in percentage points and relative % |

## 4. Research classification criterion (configurable)

| Item | Value |
|---|---|
| Criterion | **whole-lung LAA-950 > 15 %** (strict `>`; 15.0 % exactly is "not above"). Config `research_criterion`. |
| Origin | proposed by the clinical lead as a **research** criterion |
| Status | **not a validated clinical or diagnostic threshold.** It is reported per method, next to the continuous values, which remain the primary output. |
| Labels | `above_research_criterion` / `not_above_research_criterion` / `not_measured` |
| **Physician confirmation required** | whether the 15 % is meant for a conventional whole-lung measurement (A, or the frozen B) or for a vessel- and airway-excluded parenchymal measurement (C or D). With the same voxels, C and D give higher LAA-950 than A and B (`06_feasibility_results.md`), so the choice can change the class of a scan near 15 %. |
| Also to confirm | strict `>` vs `≥`; `<` vs `≤` −950 HU; whole lung only or also per lobe |

The legacy 6 % checklist rule (`emphysema/legacy.py`) is unrelated and unchanged.

## 5. Feasibility selection (frozen, `selection` in the config)

1. **Frame:** EM3 pool rows measured with full-mode masks and lumen airway exclusion; QC ok; HU valid; laterality verified; no coverage cut; no missing lobes.
2. **Exclude every protected patient.** Sources (read only to exclude; counts only):

   | Category | Patients |
   |---|---|
   | Cohort C | 726 |
   | Cohort A | 60 |
   | EM3 reserve | 60 |
   | Cohort B (sample, existing pairs, reading list) | 60 |
   | Patients readers saw before EM3 | 50 |
   | Patients with received reader grades | 4 |
   | Physician pilot pages | 13 |
   | Demonstration pages | 5 |
   | **Union** | **956** |

3. Require all saved masks.
4. One scan per patient (seeded).
5. **Strata** by the saved frozen-method value `proxy_laa950_pct`: low < 5 %, intermediate 5–15 %, high ≥ 15 %. Per stratum, the first soft-kernel and the first sharp-kernel scan in a seeded random order (seed 20261224).
6. **Automated reliability check** before measurement: masks on the CT grid, lobes non-empty, lumen, arteries and veins non-empty inside the lung. A failing scan is replaced and the replacement reported.
7. **Not used for selection:** report labels, reader grades, model scores, physician pages.
8. Cohort C was not accessed beyond its id list; none of its patients has a file on disk.
