# 28. Offline delivery: folder package vs standalone HTML; demonstration package

*2026-12-25, Phase 3 sections 7 and 8. Prototype and benchmark `runs/PV5_offline_delivery_20261225_150143` (script `scripts/parenchyma_offline_package_prototype.py`). Local only. Nothing uploaded, no public service, nothing sent. The standalone HTML remains the fallback.*

## 1. Options tested

| Variant | What the physician receives | How it opens |
|---|---|---|
| **Standalone** (current) | One HTML file per scan; CT and labels embedded as base64 text | Double-click |
| **Folder + script data** (`folder_js`) | Small viewer HTML (about 71 KB) + one `.data.js` file holding the same base64 data | Double-click; the page loads the data file with a `<script>` tag, which browsers allow from a local folder |
| **Folder + binary data** (`folder_bin`) | Small viewer HTML + `<code>.ct.gz` + `<code>.lab.gz` (the exact lossless gzip bytes, no base64) + README | Double-click, then **choose or drop the two data files once**. A page opened from a local folder may not read neighbouring files by itself (browsers block `fetch` / XHR on `file://`). The page checks both files' SHA-256 against values written into the HTML |

All three use the same v1.12 viewer code; only the data loading differs (prototype, not a new page type). No local web server, terminal or developer tools are needed for any of them.

## 2. Results (headless Edge 159, 1920 × 1080, one run per variant)

| Scan | Variant | Total size | Time to ready, s | JS decode, ms | Private memory, MB | HU + label checksum = build | Overlay counts = standalone |
|---|---|---:|---:|---:|---:|---|---|
| PQ-05 | standalone | 79.8 MB | 1.47 | 590 | 845 | yes | yes |
| PQ-05 | folder_js | 79.8 MB | 2.27 | 612 | 970 | yes | yes |
| PQ-05 | folder_bin | **59.9 MB** | 1.29* | 478 | 808 | yes | yes |
| PQ-21 | standalone | 201.4 MB | 2.68 | 1,232 | 1,334 | yes | yes |
| PQ-21 | folder_js | 201.4 MB | 5.29 | 1,210 | 1,568 | yes | yes |
| PQ-21 | folder_bin | **151.1 MB** | 2.22* | 944 | 1,226 | yes | yes |

\* The file choice was automated in the test (the picker appeared after 0.67 s and 0.95 s). A person choosing the files adds their own time. The in-page SHA-256 check ran and passed in both folder_bin runs.

**Observed:**
- folder_bin is 25 % smaller than the standalone page (it has no base64 overhead). Its decode was about 19–23 % faster (no base64 step) and its process memory 37–108 MB lower.
- folder_js has no size advantage. It was slower to open (the browser parses one very large script) and used more memory.
- HU preservation and overlay alignment were identical in every variant: exact checksums, and the same overlay voxel counts as the standalone page.

## 3. Assessment

| Criterion | Standalone | folder_js | folder_bin |
|---|---|---|---|
| Size | baseline | same | −25 % |
| Initial load | good | slower | good, plus one manual file choice |
| Memory | baseline | higher | slightly lower |
| Ease of opening | double-click, one file | double-click; files must stay together | double-click plus choosing two files; files must stay together |
| Browser security restrictions | none met | none met (script tag from the same folder) | `fetch` blocked on `file://`, so a picker is required; the checksum guards against the wrong files |
| Offline | yes | yes | yes |
| HU preservation; overlay alignment | exact | exact | exact |
| Tested browsers | Edge, Chrome | Edge | Edge (Chrome, Firefox and Safari not tested) |

**Recommendation (for the lead's decision):**
- Keep the **standalone HTML as the default and fallback**. It is the only option that needs no extra step.
- Consider folder_bin only if file size becomes the limiting factor, e.g. many scans on one USB stick or e-mail limits. It also lets the viewer be updated without re-sending the data. Before any use, a person must test the file-choosing step on a physician-style laptop (`27`), and it must be checked in Chrome.
- Drop folder_js: it has no benefit.

**Not established:** how physicians cope with choosing two files; behaviour on hospital-managed browsers (policies can block local files); Firefox and Safari. The prototype folders contain CT data and stay local.

## 4. Physician demonstration package (prepared; **not distributed**)

**Folder (local; contains CT images):** `<archive>\runs\PD1_physician_demo_package_20261225_143511\`
- `pages/`: three v1.12 clinical pages, opening on the 2.5 mm display slab;
- `README_for_physicians_DRAFT.md`: a short explanation for physicians, awaiting the lead's approval;
- `NOT_SENT_README_STUDY_TEAM.txt`: the conditions for delivery;
- `demo_selection.json`: the selection record.

**Selection:** by the rule `configs/parenchyma_demo_selection_v1.json`, frozen before it was computed.
- Technical eligibility: no automated QA flag; head-foot spacing ≤ 1.5 mm; CTDIvol ≥ 3 mGy. 17 of 33 scans are eligible, 15 of them soft-kernel. All 16 ineligible scans have an automated QA flag (most often the description-only "dense residual > 3 %" flag); the spacing and dose criteria excluded no further scan.
- Threshold crossing was never a selection reason.

| Demo | Scan | Rule | Facts |
|---|---|---|---|
| DEMO-A | PQ-05 | soft kernel with the most low-attenuation lung | soft kernel |
| DEMO-B | PQ-52 | largest whole-lung D − B among eligible scans | sharp kernel |
| DEMO-C | PQ-74 | soft kernel at the median LAA-950 rank | soft kernel |

PQ-21 (automated QA flag; also very low dose) and PQ-71 (automated QA flag; also 3 mm spacing) are not technically eligible. They remain the earlier clinical example pages in `runs/PV4_...\clinical\`.

**Content:**
- Measurements and the CT review are primary; no 3D view is included.
- The README states that the method excludes **segmented** vessels and airways only.
- It labels the 15 % value as a proposed whole-lung research criterion, not valid for lobes.
- It explains that display settings never change the numbers.

**Delivery is conditional on:**
1. Level 1 and Level 2 visual QA of these three scans (all three are currently PENDING; PQ-05 is also in the Level 2 set);
2. the manual usability checklist (`27`);
3. the lead's confirmed permission to show the embedded CT images to the named physicians;
4. the lead's approval of the README text.
