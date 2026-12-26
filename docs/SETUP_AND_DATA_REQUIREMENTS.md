# Setup and data requirements

For a researcher who receives this repository without the local data. The repository has the code; it has no CT data, masks,
model weights, scan identifiers or historical run outputs.

## 1. Set up

Python 3.11 on Windows (the link script uses Windows directory junctions; the unit tests do not need them).

```
python -m venv .venv
.venv/Scripts/python.exe -m pip install wheel
.venv/Scripts/python.exe -m pip install --no-build-isolation -e .[test]
.venv/Scripts/python.exe scripts/check_setup.py
.venv/Scripts/python.exe -m pytest -q
```

`check_setup.py` lists what is present, what is missing and which work can run. Run it first: it also creates
`runs/test_logs/`, which the viewer tests write to. Do not set `PYTHONPATH`.

Works without any data: the test suite, the QCT engine on arrays, the DICOM loader on synthetic series, and a complete v1.15
viewer page from synthetic data (`scripts/test_parenchyma_roi.py`, needs Edge or Chrome).

## 2. Connect authorised data

1. Copy `config/paths.example.toml` to `config/paths.local.toml` and set the folders. `<archive>` and `<datasets>` in the
   documents stand for these locations.
2. Run `python scripts/link_external_data.py`. It links data and earlier runs read-only.
3. Put the case-id map at `config/case_ids.local.json` (or set `THORAXCHECK_CASE_IDS`). It is restricted and comes from the
   project lead. Format: `config/case_ids.example.json`.

**Case labels.** Documents, configs and scripts name dataset scans as `case012` (patient) or `case012_a_2` (scan). Scripts turn
a label into the dataset id through the map (`scripts/_case_ids.py`). Without the map they stop with a message; an exclusion
list is never silently skipped. Numbers from 90001 up are synthetic examples.

## 3. What each part needs

| Work | Data | Models / environment | Other |
|---|---|---|---|
| Unit, synthetic DICOM, engine and audit tests | none | core | Node.js for the ROI core tests |
| 33-scan engine regression | CT-RATE volumes, saved masks, run PQ2 | core | |
| Five-scan addendum | the same, runs PQ3 and P1_qc | core | case-id map |
| v1.10–v1.15 page rebuilds | CT-RATE volumes, saved masks, run PQ2 or PQ3A | core, Edge or Chrome | |
| EM1 densitometry, cohorts, reconstruction studies (EM1–EM12) | CT-RATE volumes and tables, saved masks | core | case-id map for the cohort scripts |
| CT-CLIP, COLIPRI scores (PX04, D3) | CT-RATE volumes | own environments; CT-CLIP and COLIPRI weights | case-id map (D3) |
| NV-Reason-CT, MedGemma prompt tests (PX05–PX08) | CT-RATE volumes | `vlm` environment; gated weights | case-id map |
| New segmentation | CT volumes | TotalSegmentator or NV-Segment-CT environment | lead's approval |
| Pilot packs, demonstration pages, review packages | cohort runs (EM3, EM8, EM19) | core | case-id map; reader-name list; lead's approval |
| Real-DICOM validation | not selected (O-2) | core | lead's approval |

CT-RATE is gated (CC BY-NC-SA 4.0): each user accepts its terms. Licences: `THIRD_PARTY.md`.
Cohort C is protected: no download, model run, report reading or image access (`docs/emphysema/37`).

## 4. Not in the repository

| Item | Effect |
|---|---|
| `scripts/build_blinded_viewer.py` (frozen; a usage line contains a scan id) | Use the code-identical successor `scripts/build_blinded_viewer_v2s1.py` (`docs/BLINDED_VIEWER_VERSIONS.md`) |
| `scripts/vendor/niivue-0.69.0.umd.js` (NiiVue, BSD-2-Clause) | Needed by `build_viewer_page.py` and the blinded viewer builder. Copy it from the lung_ct archive |
| CT-CLIP package and weights (CC BY-NC-SA 4.0) | Needed by the CT-CLIP scripts; install them outside Git (`THIRD_PARTY.md` section 5) |
| Three single-patient or history documents (see `docs/migration/held_file_review.csv`) | References to them point to local files |
| Individual-scan rows, reader grades and scan-level report labels in result documents | Marked "withheld (D5)" in place |
