# Browser and page QA, Phase 4 (brief §3; interim brief §8, §9), 2026-12-21

Technical checks only. They are not clinician usability feedback, not a check of anatomical correctness, and not a check of any answer's correctness.

## 1. The 46 checklist pages (M20, policy v3_14)

Summary run: `runs/QA_M20_v3_14_browser_20261221_203229/` (`page_qa_summary.json`, `.md`), produced by `scripts/summarise_page_qa.py` from the check logs.

| Test (Edge, integrated GPU) | Pages | First pass: passed | Failed | After documented re-checks: passed |
|---|---|---|---|---|
| Slab viewer (`test_slab_viewer.py`, 16 checks each) | 46 | 46 | 0 | 46 |
| Segmentation viewer (`test_seg_viewer.py`, 8 checks each) | 46 | 43 | 3 | 46 |

### Categories requested in brief §3 (final state)

| Category | Count |
|---|---|
| Total pages | 46 |
| Passed both tests | 46 |
| Failed | 0 |
| Browser errors (page errors recorded by the tests) | 0 |
| Missing images | 0 |
| Rendering errors | 0 |
| Slab alignment failures (slab ≠ direct calculation from the original file) | 0 |
| Annotation / overlay failures | 0 (2 on the first pass; test defect, see below) |
| Performance limits exceeded | 0 |
| Timeouts | 0 (1 on the first pass; see case029) |

**Page sizes:** 47.8–249.8 MB (median 95.7 MB).

### The three first-pass failures

| Page | First pass | Cause | Class | Re-check |
|---|---|---|---|---|
| case039 | 7 / 8: left/right check found no lung pixels (nl = nr = 0) | The test looked only at the **middle axial slice**. This scan covers chest and abdomen (664 mm), so the middle slice lies below the lungs | **test defect** (not a page or segmentation fault) | corrected test, 8 / 8 (`V12_…case039…_202149`) |
| case063 | 7 / 8: middle slice had 126 left-lung and 4 right-lung pixels; the right-lung mean column fell on the wrong half | Same cause: a 785 mm scan whose middle slice catches only the lung bases | **test defect** | corrected test, 8 / 8 (`…_202317`) |
| case029 | 0 / 1: "scan loaded" timed out (600 s); peak private memory 1,191 MB | It passed 8 / 8 at 18:11 (`…_181108`). The 18:19 attempt ran while the PX06 MedGemma GPU job was active. The rerun at 20:12 with the GPU nearly idle (2,062 MiB used, 7 % utilisation) passed 8 / 8 (`…_201252`), with similar memory (peak private 1,278 MB). An attempt at 18:49 was invalid (wrong segmentation folder passed by the operator; `INVALID_NOTE.json`) | **resource-related, probable.** Not proven: the timeout was not reproduced under load | rerun, 8 / 8 |

No timeout is counted as a segmentation failure.

### Laterality test correction (interim brief §8)

- **Code.**
  - The pure function `lung_ct.qc.laterality.display_laterality` classifies the outcome.
  - `scripts/test_seg_viewer.py` now checks two things:
    - (1) **the label files in world coordinates**, using the left- and right-lobe centroids along the RAS x axis;
    - (2) **up to 5 axial slices that contain lung**: the slice with the largest lung area, plus slices at 20/40/60/80 % of the lung's head-foot range.
- **Rule.** The per-slice rule is unchanged and not relaxed: left mean column > width / 2 > right mean column.
- **Outcomes it distinguishes:** orientation markers wrong; label files swapped; display swapped; no usable slice (invalid or incomplete segmentation). Slices with no lung or only one lung are reported but neither pass nor fail.
- **Regression tests** (`tests/test_laterality.py`, 8 new): standard chest; chest + abdomen with a middle slice below the lungs; only lung-free slices; swapped display; both lungs on one side of the centre (the rule is not relaxed); wrong markers; swapped label files (both storage orders); missing masks.
- **Results.**
  - case039: the middle slice had no lung; 5 / 5 sampled slices pass; file check: right-lobe centroid 149.8 mm toward the patient's right.
  - case063: passes.
  - The unchanged control case044 also passes (8 / 8).

## 2. Physician pilot pages (EM10, form v1.1, page format v1.5 proposed)

| Page set | Browser | Result |
|---|---|---|
| 14 stage A pages (EMR01–14) | Edge | 13 / 13 checks each, all passed (Phase 4 build run) |
| 2 stage C pages (EMC01–02) | Edge | 12 / 12 each, passed |
| EMR01 (stage A) | **Chrome** | 13 / 13, passed (`V14_study_test_EMR01_chrome_igpu_20261221_202906`) |
| EMC01 (stage C) | **Chrome** | 12 / 12, passed (`…EMC01_chrome_igpu_20261221_202921`) |
| Disclosure audit (`scripts/audit_reader_pages.py`) on all 18 html files | — | 0 findings; stage A pages identical outside payload, id, hash and geometry |

Two earlier Chrome attempts were **invalid**: the operator passed the reading id instead of the scan id to `--scan-id`. They are marked with `INVALID_NOTE.json`.

**Annotation workflow verified by the test:**
- Mark region is off at start.
- A mark is placed by dragging on Axial 2.5 mm.
- At most 5 marks; marks are refused on MIP.
- "Delete last" and "Clear all" work.
- Each mark is written to the CSV with view, mode, image number, centre (mm and voxel) and radius.
- Answers and marks survive a reload.

## 3. E27b (E27 rebuilt with policy v3_14 and score wording)

| Test | Result |
|---|---|
| ROI viewer (`test_roi_viewer.py`) | 11 / 11, passed (`V13_roi_test_viewer_case014_E27b_v8_v3_14_edge_igpu_20261221_202959`) |
| Slab viewer | 16 / 16, passed (`V11_slab_test_viewer_case014_E27b_…_203019`) |

The "Below −950 HU (inner lung)" outline equals (lung eroded 1 voxel minus airways dilated 1 voxel) & HU < −950, computed from the original files: 17,814 outlined pixels, 0 differ.

## 4. Open QA items

- **Performance on low-end hardware not tested.** All runs used the integrated GPU of the development machine.
- **The case029 cause is "probable", not proven.** Proving it would need a deliberate load test.
