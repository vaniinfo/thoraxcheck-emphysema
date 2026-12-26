# Page version and hash manifest (physician pilot pages)

*Status: FINAL. The final build (pack v4, viewer v10.2, study UI v2) was accepted by the research lead on 2026-12-24 (brief "ThoraxCheck
— Final Clinical Demonstration Review"). It is now the approved page set for the physician pilot. The previous record, pack EM19 (manifest
SHA-256 `d87679133f479673…`), is preserved unchanged as the superseded version, together with the amendment history (docs 08 and 09). Nothing has been sent.*

Intake (`scripts/pilot_response_intake.py --pack …`) accepts a returned CSV only if its `page_sha256` matches the
`page_sha256_before_stamp` of that pack. Answers from different versions therefore cannot be mixed (tested: a v4 CSV is REJECTED against EM19).

## Versions

| | Previous record (preserved, superseded) | Placeholder build (kept, never sent) | **Approved final build** |
|---|---|---|---|
| Pack | `runs/EM19_pilot_pack_v3_20261222_001025` | `runs/EM32_pilot_pack_v4_ui2_20261224_074207` | `runs/EM32_pilot_pack_v4_ui2_20261224_085227` |
| Manifest SHA-256 | `d87679133f479673…` | `3418fa66bef79eaa…` | `4d3c73558feea99e90681fa205ccfd8a08febe2bd20d438ae8609312f24e0e9d` |
| Viewer build | study_viewer_v9_1_canvas2d_axial25_mip10_marks | study_viewer_v10_1_… | study_viewer_v10_2_pacs_canvas2d_axial25_mip10_marks |
| Study UI | v1 | v2 | v2 (doc 09) |
| Contact sentence | none | `[study contact]` placeholder | the study contact address given by the lead (in the pages; not written in this public document) |

The form is `configs/emphysema_review_form_v1_1.json` (SHA-256 `d7133027113a73bc…`) in every version, unchanged.

## Pages of the final build (first 16 hex digits; full values in the run manifests)

The source CT hashes are only in the run manifests: they would identify the dataset files. The CT file of each page is the same in all versions.

| Reading | Stage | Pair | EM19 file | EM19 page hash | v4 file | v4 page hash |
|---|---|---|---|---|---|---|
| EMR01 | A |  | `fb90f5d8fb7c7bd2` | `296f7524ea684eb2` | `7673760d5e6ad6b0` | `28d14a1c0a8766ca` |
| EMR02 | A |  | `942a2b819c2ffd19` | `9d6c60f5fc648158` | `e05dcd4d78ce4bb9` | `c10c8d32e032ffb9` |
| EMR03 | A |  | `2d2bf0b65547efbd` | `1238aba8f853bf8b` | `0020fa612144f580` | `5cc321f382f16c3d` |
| EMR04 | A |  | `c67076659de9865c` | `cbea9793e102102c` | `994dabadbcaaf59c` | `3a2f5ea97635e296` |
| EMR05 | A |  | `077594e3d70c7b87` | `527e16a4a4a892f3` | `a099497b1dba0e55` | `fb97722c27621a36` |
| EMR06 | A |  | `7075bc29dac167b7` | `69756fb0ba95cc7c` | `b75d892439635d87` | `19f3617bbd927295` |
| EMR07 | A |  | `d89cf37a4e2f2a3d` | `1fbefc4525cbb955` | `40f8a44db210844f` | `72c4ad6643b86065` |
| EMR08 | A |  | `2f3c320935c9487b` | `5baa5e4463a514e1` | `a03b7ed328a8c35e` | `8f8075d1b107a7d8` |
| EMR09 | A |  | `37be9bcb03d2a178` | `72cf187a4dc3bebd` | `759dd40f505a6b2f` | `d63133dd60c94f89` |
| EMR10 | A |  | `6e3759d8b9b1aac8` | `f06fddb66ce83a01` | `f3a0e7c7b889fe80` | `f923c5cfd5074afa` |
| EMR11 | A |  | `9703625c46e48f7e` | `73833992fe5fe391` | `df8b3a6794ad4236` | `e0f771631f9a5412` |
| EMR12 | A |  | `64bb496cf932d510` | `bd00e46b5833ca3f` | `94bf5b65d7d6fafd` | `8a0e1e67c7401e64` |
| EMR13 | A |  | `1019996be088e355` | `0345b09a72828c6f` | `f4725a760db8251a` | `8a265b90ce4ae532` |
| EMR14 | A |  | `d0021cf265f70169` | `dcf45fe6f3cf325b` | `31192c22927dde67` | `f87964bca356a63c` |
| EMC01 | C | EMC02 | `081695d8b47f6086` | `67d4b2a123aa6123` | `6407a216931609b5` | `1de55ba183890935` |
| EMC02 | C | EMC01 | `147afd8673f21520` | `dada30bffdbf9a23` | `87f58221018215d4` | `559dfdecca55ea85` |

## Final B0 physician ZIP (from the final build)

- `runs/EM33_physician_zip_B0_ui2_20261224_085602/ThoraxCheck_emphysema_reading_pilot_2cases_v2.zip`
- 93,488,222 bytes; SHA-256 `b3592f4627dd86e15fb1ae70c02e059abf275c218325522e8202b4aedb02752b`
- START_HERE.pdf `de2b1714d350f193…`; Case_01.html = EMR01 `7673760d5e6ad6b0…`; Case_02.html = EMR03 `0020fa612144f580…`. The case pages are byte copies of the final-build pages.
- Preserved and superseded once this ZIP is approved: `runs/EM29_physician_usability_zip_20261222_060151/` (EM19 pages) and `runs/EM33_physician_zip_B0_ui2_20261224_075202/` (placeholder build, never sent).
- Remaining batches staged internally (not sent): `runs/EM34_pilot_staging_ui2_20261224_085615`.

## Verification against the actual delivery ZIP (2026-12-24)

Read from the ZIP file itself:
- the ZIP SHA-256 equals the delivery manifest;
- the members are exactly START_HERE.pdf, Case_01.html and Case_02.html;
- Case_01.html equals the final-build EMR01 page and Case_02.html the EMR03 page, both by file SHA-256 and by the page hash embedded in each page;
- START_HERE.pdf equals the delivery manifest;
- both pages report viewer build study_viewer_v10_2_pacs_canvas2d_axial25_mip10_marks.

Every returned CSV must be checked with `pilot_response_intake.py --pack runs/EM32_pilot_pack_v4_ui2_20261224_085227`.
