# 45. Anatomical QA of the 38 scans: practical guide

*2026-12-26. For the study team. All 38 rows are PENDING; no person has reviewed a scan. This guide keeps the scan selection, checks and codes of `33`. It changes only how pages are opened and where answers are recorded.*

## 1. Start

1. Open `local\human_review\index.html` in Edge or Chrome on the study workstation. If it is missing, run `.venv\Scripts\python.exe scripts\build_qa_review_index.py`.
2. Choose a scan. The demonstration scans come first, then the 12 detailed-review scans (★), then the rest.
3. Choose your role, then press **Open the QC page**.
4. Answer each check, add your initials and the date, and tick the confirmation box.
5. When you stop, press **Export completed reviews (CSV)**.
6. Add the answers to the register:
   `.venv\Scripts\python.exe scripts\build_qa_review_index.py --import "<path of the exported CSV>"`

**The register is now `local\human_review\anatomical_qa_register.csv`.** Do not write into the archive register named in `33`: the archive is read-only, and its register is part of the v1.15 freeze record. The import refuses incomplete reviews and never replaces a recorded answer.

`local\` is not in Git and has no backup. Copy the folder to a second local drive after each session.

**Never** screenshot, e-mail or upload a QC page, or paste it into an AI tool.

## 2. Who can assess what

| Check | Trained student (Level 1) | Radiologist or chest physician (Level 2) |
|---|---|---|
| Lung coverage | yes | if flagged |
| Left and right orientation | yes, using heart, aortic arch and liver | any doubt |
| Obvious over- or under-segmentation | yes | any concern |
| Outline follows the lung edge | gross errors only | accuracy at chest wall, mediastinum, diaphragm |
| Lobes | only that five are present | whether boundaries follow the fissures |
| Pulmonary arteries and veins | only that central vessels are coloured | whether arteries and veins are correct |
| Airway lumen and wall | only that central airways are coloured | accuracy and leakage |
| Measured region after exclusions | no | yes, with methods C and D |
| Low-attenuation overlay | no | yes: lung tissue, edge, airway, noise or artifact |
| Image quality and artifacts | describe in the comment | decide whether density can be trusted |

A student's PASS means "nothing obviously wrong". It does not validate the anatomy.

- **Level 1:** all 38 scans, about 2 minutes each: about 1¼ hours in total.
- **Level 2:** the 12 ★ scans, about 10 minutes each: about 2 hours. Add every scan flagged in Level 1. PQ-52 and PQ-74 are recommended.

These times are planning estimates from `33`; nobody has timed a review.

## 3. Steps in the QC page

The page opens on native slices with the main outlines on.

| Step | Do | Look for |
|---|---|---|
| 1 | Go to the first and last axial image | both lungs start and end inside the scan |
| 2 | Read the edge letters | heart and aortic arch on L, liver on R |
| 3 | Scroll all axial images, then Coronal and Sagittal | outlines on the anatomy; colour where it does not belong; missing lobes, vessels or airways |
| 4 (Level 2) | **Outlines ▾**: one outline at a time | lung edge, fissures, arteries (red), veins (blue), airway lumen (green), airway wall (lime). The detailed ones are under **More outlines** |
| 5 (Level 2) | **Measured lung** list: method C, then D | **Measured parenchyma**, then **Not measured and below −950 HU**: how much lung tissue was removed |
| 6 (Level 2) | **Below −950 HU (measured)** | in lung tissue, or along edges, in the trachea or in noise |
| 7 | **Clear all overlays** | noise, motion, streaks, metal |

## 4. Codes

| Code | Meaning | Lung outline | Vessels and airways |
|---|---|---|---|
| PASS | acceptable | follows the lung edge | colour on visible vessels and airways |
| CONCERN | questionable | a few mm of spill, or a small piece missing | a segment uncoloured, or masks slightly too wide |
| FAIL | clear failure | runs over heart, liver or chest wall, or a lobe is missing | large areas of plain lung coloured, a main bronchus missing, or arteries and veins swapped centrally |
| CANNOT_ASSESS | the image does not allow an answer | | |

Any code other than PASS in Level 1 goes to the qualified reader. A failed check is recorded, not repaired: measurements are not changed because of it.

**Examples.** The index shows drawings of the first three codes. No real scan can be given as an example of a pass or a failure, because no person has judged one. From automated checks only:

| Use | Scans | Evidence |
|---|---|---|
| Start here | PQ-88, PQ-74, PQ-05 | no automated warning |
| Look closely | PQ-21 | automated flag: many vessel-mask voxels are below −950 HU, so masks may be too large |
| | PQ-73 | most dense tissue left after exclusions: missed vessels, or dense lung |
| | PQ-71 | right middle lobe crosses 15 % between methods; 3 mm slices |
| | PQ-46, PQ-61, PQ-94 | metal within 50 mm of the lung |
| Clear failure | none among the 38 | the nearest case is PQ-98, excluded before measurement: possible corrupted series, and an implausibly long heart mask |

After the qualified reader has finished, replace this table with reviewed examples.

## 5. Not covered by the index

PQ-95 (metal streaks) and PQ-98 (possible corruption) have no QC page and stay excluded. The questions for the qualified reader are in `33` §8.
