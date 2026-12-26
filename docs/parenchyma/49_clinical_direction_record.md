# 49. Clinical direction update, 2026-12-26

*Record of clinical feedback received through the project lead. The clinician is called "the clinical lead"; no name or correspondence is stored here.*

## 1. Feedback and what it means

| # | Feedback | Consequence | Where |
|---|---|---|---|
| F1 | The tool is useful; wanted for a student project on emphysema quantification | new workstream R06, with a workflow | `57` |
| F2 | Remove tissue bordering the lung, keep lung parenchyma | Method D only partly does this; proposal written | `54` |
| F3 | Exclude pulmonary vessels and airways | matches the intent of Methods C and D | `54` |
| F4 | Vessel exclusion should raise the percentage | confirmed in 33 of 33 scans | `54` §3 |
| F5 | Airway lumen exclusion should lower it | confirmed in 30 of 33 scans | `54` §3 |
| F6 | Reconsider 15 %; use the published 5 % criterion | 5 % recorded as the new proposed research criterion | §2 |
| F7 | Clarify where the viewer comes from | origin document | `53` |
| F8 | Which commercial programs exist? | comparison | `52` |
| F9 | Validate against published methods and established software | staged plan | `56` |
| F10 | Investigate PACS integration | architecture proposal only | `58` |

## 2. The research criterion

| | Earlier | Now |
|---|---|---|
| Value | whole-lung LAA-950 > 15 % | **whole-lung LAA-950 ≥ 5 %** |
| Origin | proposed within the project | proposed by the clinical lead; published research definition (COPDGene 2019) |
| Status | kept as history; still written in engine 1.0.0 and viewer v1.15 | **proposed research criterion, not validated for our measured region** |

- 5 % is supported by published use, not by a published derivation (`50` §4).
- It is not validated for Method D or any other vessel-excluded lung.
- The published definition uses "at or below −950 HU" and "5 % or more". Our main value uses "below −950 HU". Both are stored. **Recommended reference definition: as published** (`55`, K1).
- LAA-950, low-attenuation volume and Perc15 stay the main results. The criterion is secondary.

## 3. What does not change

- Viewer v1.15 and engine 1.0.0 are frozen. **Their text still names 15 %.** The demonstration should say so aloud, or wait for a new version approved by the lead.
- All earlier results, documents and the 15 % analyses stay as written.
- No scan is relabelled.
