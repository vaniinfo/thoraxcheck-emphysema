# Parenchyma workstream: vessel and airway segmentation capability inventory

Status: 2026-12-24. Read-only inspection of the installed software, model folders and saved masks. **No model was downloaded and no segmentation was run.** "Documented" means stated in the installed code or config. "Observed" means counted in saved masks; the observed mask quality is in `05_segmentation_quality.md`.

## 1. Installed models: documented capability

| Model / task (installed) | Structures relevant to parenchyma measurement | Not provided | Source checked |
|---|---|---|---|
| **TotalSegmentator 2.18.0, task `total`** (Dataset291–295; internal resampling 1.5 mm, `--fast` 3 mm) | 5 lobes; `trachea`; `pulmonary_vein` (class 53, central veins at the left atrium); `aorta`; `heart`; `superior_vena_cava`; brachiocephalic trunk and veins; `atrial_appendage_left` | bronchi; intrapulmonary arteries or veins; pulmonary artery trunk (not a `total` class in v2) | `totalsegmentator/map_to_binary.py` `class_map["total"]` |
| **TotalSegmentator 2.18.0, task `lung_vessels`** (Dataset117 "lung_airways_arteries_veins", 282 subjects, trainer `nnUNetTrainerSkeletonRecall`, weights v2.5.0; internal resampling **0.703 × 0.703 × 1.0 mm**, cropped to the five lobes; not a commercial-licence task) | `lung_airways` (airway lumen), `lung_airways_wall`, `lung_arteries`, `lung_veins` | It does not separate bronchial generation or segment, and gives no airway–vessel pairing. The extent of the trachea or main bronchi inside `lung_airways` is not documented, so it was checked in the masks (`05`). | `map_to_binary.py` `class_map["lung_vessels"]`, `map_tasks_config.py` |
| TotalSegmentator `lung_vessels_LEGACY` (Dataset258) | `lung_vessels`, `lung_trachea_bronchia` | — | listed in the code; **weights not installed** |
| TotalSegmentator `heartchambers_highres`, `pulmonary_artery_landmarks` | include the pulmonary artery | — | **commercial licence**; not installed, not proposed |
| **NV-Segment-CT (VISTA3D)**, revision afb51518 | `lung` (20), 5 lobes (28–32), `trachea` (57), `airway` (132), `pulmonary vein` (119), `aorta`, `heart`, SVC, brachiocephalic veins | no pulmonary artery class; no intrapulmonary arterial or venous tree; no airway wall | `configs/nvsegment_ct_v1.json` `class_names` |
| MedPSeg (one airway run, `runs/P8_medpseg_*`) | airway (single exploratory case) | — | run folder only; not inventoried further |

**Neither installed model family gives a validated "all vessels" mask.** The `lung_vessels` task is the only installed source of intrapulmonary arteries, veins and airway walls. NV-Segment-CT has an airway and a central pulmonary-vein class, but no arterial tree.

## 2. Saved masks on disk (counted 2026-12-24; ids not listed)

| Mask set | Scans | What it contains |
|---|---|---|
| `data/derived/<scan>/segmentation/total/`, full mode, roi_subset lobes + trachea + aorta + heart (+ liver) | **229 CT-RATE** | lobes, trachea, aorta, heart |
| `data/derived/<scan>/segmentation/lung_vessels/` | **229 CT-RATE** (the same 229) + 10 COVID-19-CT-Seg | `lung_airways`, `lung_airways_wall`, `lung_arteries`, `lung_veins` (all four in every case); the two sets of 229 are the same scans (checked); 10 CT-RATE segmentation runs `P2_seg_*` (2026-11-16 to 2026-12-21) plus 1 COVID run, TotalSegmentator 2.18.0, `fast: false` |
| `data/derived/<scan>/segmentation/total/`, lobes + trachea only | 247 CT-RATE | no vessels or airways beyond the trachea |
| `<datasets>/ct_rate/calib400/derived/<scan>/total/` | 400 CT-RATE | **fast-mode (3 mm)** lobes, trachea, aorta, heart, liver; no `lung_vessels` |
| NV-Segment-CT multi-class outputs `runs/P2_nvsegment_*` | 10 + 36 + 3 + 3 CT-RATE runs (overlapping), 10 COVID | 132-class label maps incl. `airway` (132) and `pulmonary vein` (119) |
| Saved `pulmonary_vein` (TotalSegmentator class 53), SVC or pulmonary artery masks | **0** | not saved anywhere |

## 3. What the saved masks allow (initial comparison)

| Requirement from the brief | Available from saved masks? |
|---|---|
| Whole lung, 5 lobes | **Yes** (229 full-mode + 400 fast-mode) |
| Trachea | **Yes** (all) |
| Bronchial airways (lumen) and airway wall | **Yes, 229** (`lung_vessels`) |
| Intrapulmonary arteries and veins | **Yes, 229** (`lung_vessels`) |
| Mediastinal vessels | **Partly:** aorta and heart for the 229. Pulmonary artery trunk, central pulmonary veins and SVC are **not saved**; they lie mostly outside the lobe masks, so their effect on lung measurements is expected to be small, but this is **unverified**. |

**Conclusion:** the 229 CT-RATE scans with full-mode lobes plus all four `lung_vessels` masks are sufficient for an initial comparison. No new segmentation is needed for the feasibility step. The 400 calib400 scans are not suitable: they have fast-mode lobes and no vessel or airway-wall masks.

## 4. Documented capability vs observed coverage

The documented class names say what each model is **meant** to segment. They do not say how far into the periphery the trees reach, or how well. Observed coverage (volumes, connectivity, HU inside the masks, leakage, overlap) for the six feasibility scans is in `05_segmentation_quality.md`. **No claim is made that all vessels or airways are excluded:** distal vessels and airways below the model's resolution, or missed by it, remain in the "parenchyma" of methods C and D.
