# Parenchyma workstream: segmentation quality of the saved masks (4 feasibility scans)

Status: 2026-12-24, run `runs/PQ1_parenchyma_feasibility_20261224_231704`. Automated mask metrics were computed on all four scans. The values below are **ranges across the 4 scans**; per-scan values stay local in the run folder, under research codes.

**Visual inspection status: NOT DONE by the assistant.** Local QC figures were generated for each scan, in four views: axial at the lung centroid, axial at 70 % of lung height, coronal and sagittal through the centroid. Each view shows CT beside CT + masks. The slices were fixed by rule, not chosen by looking. The figures are in `runs/PQ1_…/_study_team_only/screens/PQ-xx_qc.png`. **The assistant did not open them**, because viewing a CT image would send it off this machine, which the project rules forbid. A study-team member needs to review them locally, using the checklist in §4. They are not in any shareable package.

## 1. Automated observations (ranges over 4 scans)

| Check | Observed | Reading |
|---|---|---|
| Masks on the native CT grid | 4/4 (shape and affine match; otherwise the case would have failed) | alignment with native geometry: **yes** |
| Lobe overlap voxels | 0 in 4/4 | — |
| **Arteries inside the lung** | 2.2–2.9 % of lung volume | — |
| **Veins inside the lung** | 2.6–3.2 % of lung volume | — |
| Arteries + veins, per lobe | 4.0–6.5 % of lobe volume; lower lobes highest in every scan | consistent with gravity-dependent vessel calibre; **not** a validation |
| Median HU of vessel-mask voxels inside the lung | arteries −531 to −405; veins −534 to −421 | Blood is about +40 HU. A median near −450 means the masks include many partial-volume edge voxels and thin peripheral vessels. They are not a tight lumen. |
| Vessel-mask voxels below −950 HU | arteries 0.08–2.8 %; veins 0.12–3.4 %. Higher (2.7–3.4 %) in the two intermediate-LAA sharp-kernel scans. | The vessel masks also cover some low-attenuation lung. Removing them removes a little LAV too. The likely cause (noise, emphysema next to vessels, over-segmentation) is **not established**. |
| Vessel connectivity (26-connected) | arteries 31–57 components, largest 98.7–99.6 % of voxels; veins 27–52 components, largest 95.6–99.5 % | mostly one connected tree each, plus small fragments |
| Vessel mask outside the lobes | arteries 64–113 mL; veins 79–135 mL | hilar and mediastinal segments; outside the lobe masks, so not removed by any method |
| **Airway lumen inside the lung** | 10–31 mL (0.25–0.52 % of lung); 25–55 mL outside the lobes (trachea and main bronchi) | — |
| Airway lumen, HU inside the lung | median −900 to −715; 11–36 % of lumen voxels below −950 | Small-airway lumen is partial-volume dominated, so most lumen voxels are not below −950. |
| Airway lumen connectivity | 45–72 components, largest 99.5–99.7 % | one tree plus fragments. **Distal extent (number of generations) was not measured in PQ1.** |
| Airway wall inside the lung | 35–102 mL (0.9–1.5 % of lung); 0.3–5.4 % of wall voxels below −950 | — |
| Airway–vessel overlap inside the lung | **0 mL** for every pair of the four classes | One label map, so overlap is impossible by construction; there is no double counting. |
| Trachea, aorta, heart inside the lobe masks | **0 mL** in 4/4 | The lobe masks already exclude these mediastinal structures, so the mediastinal exclusion removed nothing. |
| Dense residual in method C parenchyma (> −500 HU) | 1.3–2.2 % of C voxels | an upper bound on unsegmented vessels (plus partial volume, scarring or atelectasis). **Description only, never used to remove voxels.** |

## 2. What this means for the brief's questions

| Question | Answer from PQ1 (4 scans, automated) |
|---|---|
| Missing or incorrectly segmented vessels | Some unsegmented dense tissue remains: 1.3–2.2 % of C voxels are above −500 HU. Vessel masks include partial-volume edges and some voxels below −950. **Not all vessels are excluded, and the masks are not tight.** |
| Missing distal airways | Not quantified. The lumen inside the lung is small (10–31 mL), and most lumen voxels are above −950 HU. Distal airways below the model's 0.7 × 0.7 × 1.0 mm working resolution remain in the "parenchyma". |
| Incorrect exclusion of lung parenchyma | Possible at vessel edges: 0.1–3.4 % of vessel-mask voxels are below −950. Needs the visual review. |
| Leakage outside the lungs | Vessel and airway masks extend outside the lobes (hilum, mediastinum, trachea), as designed. Only the part inside the lobes is removed. Leakage of the **lobe** masks was not assessed beyond the QC flags (visual review). |
| Alignment with native geometry | yes (4/4, enforced) |
| Vessel and airway overlap | 0 (single label map); 0.4–1.9 mL overlap only between B's dilated lumen and vessels (method D) |
| Differences across lobes | Vessel share is higher in the lower lobes (5.3–6.5 %) than in the upper lobes (4.0–5.6 %), so vessel exclusion changes lower-lobe LAA slightly more in relative terms (`06`). |
| Kernel and slice thickness | 3 sharp-kernel scans at 1.5 mm, 1 soft-kernel at 1.0 mm. The sharp scans had more vessel-mask voxels below −950. **Kernel, scanner and emphysema level are confounded** in 4 scans, so no kernel effect can be estimated. |

## 3. Limitations

- Four scans from one centre (CT-RATE), from the saved masks of one model version. Exploratory.
- No physician reference for vessels or airways. "Observed coverage" is described by automated metrics, not compared with a ground truth.
- The `lung_vessels` model works at 0.7 × 0.7 × 1.0 mm. Thinner vessels and airways are not resolved.
- **We do not claim that all vessels or airways are excluded** by methods C or D.

## 4. Checklist for the local visual review (study team)

For each `PQ-xx_qc.png`:
1. Do the green (airway), red (artery) and blue (vein) masks follow the visible structures?
2. Are visible vessels left unmasked inside the lung?
3. Do masks spill into the surrounding lung?
4. Are distal airways visible but unmasked?
5. Does the white lung outline follow the pleura, without the mediastinum or the chest wall?
6. Do the amber below −950 regions lie inside the parenchyma, and not in the airway lumen?
7. Anything lobe-specific?

Record one line per scan, using research codes only.
