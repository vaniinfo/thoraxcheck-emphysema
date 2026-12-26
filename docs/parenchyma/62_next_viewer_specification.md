# 62. Specification for the next viewer version (proposal)

> **Update 2026-12-26:** built as v1.16, candidate status: `65`. The text below is the specification as written.

*2026-12-26. **Nothing is implemented.** Viewer v1.15 and engine 1.0.0 stay frozen. The next version gets its own files, tests and freeze record.*

## 1. Why

v1.15 still shows "> 15 %", does not state its counting rule beside the result, and compares a **rounded** value with the limit.

## 2. Changes

| # | Now (v1.15) | Next version |
|---|---|---|
| 1 | fixed 15 % | criterion read from a configuration file; **default 5 %** |
| 2 | "> 15 %" | the full rule in words: "at or above 5 % of voxels at or below −950 HU (published form)" |
| 3 | counting rule not beside the number | always shown: "counted: at or below −950 HU" or "below −950 HU" |
| 4 | method letter and name | name, letter and a one-line description of what is left out |
| 5 | methods A–D in one list | two groups: **"Whole-lung measurement"** (A) and **"Refined measurement"** (B, C, D) |
| 6 | "above / not above" | "at or above" / "below **the proposed research criterion**" |
| 7 | compares a value rounded to three decimals | compares whole voxel counts |
| 8 | 15 % mentioned in several texts | history only in the information panel |

**Unchanged:** all continuous values, ten regions, ROI, histogram, layout, controls, colours. LAA-950, low-density volume and Perc15 stay the main results. The criterion comes after them, in smaller type.

## 3. Configuration

```json
{"id": "laa950_ge_5pct_v1", "metric": "whole-lung LAA-950",
 "voxel_rule": "<=", "voxel_hu": -950, "scan_rule": ">=", "value_pct": 5,
 "applies_to": "whole lung", "reference_method": null,
 "status": "proposed research criterion, not validated", "source": "COPDGene 2019; clinical lead 2026-12-26"}
```

- `reference_method` stays empty until the clinical lead decides. Until then, all four methods are shown and none is called the right one.
- The configuration and its hash are printed on the page and in the CSV export.
- The value is set when the page is built. **The reader cannot change it on the page**, so nobody can adjust it to fit a scan.
- Changing the counting rule must change the displayed LAA-950, its label and the criterion together.

## 4. Texts

**Beside the criterion:**
> Proposed research criterion: 5 % of the whole lung. Not a diagnosis.

**With methods B, C or D:**
> The 5 % value comes from published studies that measured the lung differently. It has not been validated for this refined region.

**Sharp kernel, or kernel not recorded:**
> This image type can raise LAA-950. The 5 % criterion should not be applied.

**Never used:** normal, abnormal, positive, negative, emphysema present or absent. No red or green marking.

## 5. Acceptance tests

1. Exactly 5 %: "at or above". One voxel fewer: "below".
2. A scan at 4.9996 % is "below", although it rounds to 5.000.
3. Switching the counting rule changes value, label and CSV together.
4. No criterion for regions, lobes or ROI.
5. Continuous values equal v1.15 for the same rule, scan and method.
6. The forbidden words do not appear in the page.
7. All existing browser tests pass, and v1.15 still rebuilds byte for byte.
8. A physician reads the new texts before the version is frozen.

## 6. Needs approval

- Building it, as viewer v1.16 with engine 1.1.0 (new criterion block; no change to Methods A–D).
- Whether the sharp-kernel notice should hide the criterion or only warn. **Recommendation: hide it, and keep the continuous value.**
