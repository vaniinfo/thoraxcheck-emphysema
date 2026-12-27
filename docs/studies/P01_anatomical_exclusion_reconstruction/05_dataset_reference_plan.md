# P01 data and reference plan

> **DRAFT / PROPOSED — NOT FROZEN OR AUTHORIZED FOR EXECUTION**
> No application, download, registration or contact was made.

## 1. What the study needs

| Need | Why |
|---|---|
| Patients across the LAA-950 range, above all 4 to 6 % | P1-RQ2 cannot be answered without them. At a hypothetical share of 1 % per narrow stratum, 2,500 suitable patients must be measured to find 25 |
| A complete list of eligible patients | Otherwise no weighted statement about the source |
| Original images with recorded kernel, thickness, breath and contrast | Suitability |
| Two reconstructions of one confirmed acquisition | P1-RQ3 |
| Manual reference for lung edge, airways and vessels in a subset | Layer 2 |
| Two independent physicians and a third | Layer 3 |
| Terms that allow group results to be published | Reporting |

## 2. Candidate sources

*"Not verified" = not confirmed from public information. Details of access: [84](../../parenchyma/84_faculty_proposal_and_access.md), [36](../../emphysema/36_external_datasets_COPDGene_MESA.md).*

| Source | Suits | Access | Pairs | Visual grades | Open points |
|---|---|---|---|---|---|
| **COPDGene** (candidate) | Main cohort; many patients with emphysema | Controlled; NIH application with sponsor and signing official; perhaps also an ancillary study proposal | **Exist in the study:** S35 used sharp and soft images of 101 participants and later dose pairs. Presence in the released files **not verified** | By trained analysts (S28); release **not verified** | Header fields after de-identification; cloud-only use; storage rules |
| **NLST** | P1-RQ3 only | Controlled; terms **not verified** | Used by several groups (S15, S17: 1,000 same-session pairs in one study) | None for emphysema known to us | Low dose; smokers only; **not** usable as an unseen test in P02 |
| **MESA** | Broader population, fewer patients with much emphysema expected | Needs a study sponsor and a data agreement | Not verified | Visual subtypes were read in one sub-study; release not verified | CT availability and cost not verified |
| **Institutional CT** | Feasibility, perhaps the main cohort | Ethics review, data agreement, approved storage | Possible if raw reconstructions are stored; ask | New reading needed | Everything is open ([57](../../parenchyma/57_student_research_workflow.md)) |
| **Public airway and vessel reference sets** | Layer 2 | Listed in [37](../../parenchyma/37_segmentation_reference_inventory.md); nothing downloaded | No | No | Few patients with emphysema; licenses to check |
| **Existing CT-RATE development scans** | Planning only | Present | 60 pairs, already used | No physician grades | Almost no patients near 5 %. **Not independent** |

## 3. Preferred route

1. Ask a faculty sponsor about COPDGene and about institutional CT **at the same time**, because either may take months.
2. Before applying, ask the data holder three questions: Are both reconstructions included? Are acquisition identifiers kept? Can visual grades be shared?
3. If COPDGene lacks pairs, consider NLST for P1-RQ3 only.

## 4. Reference standard

| Layer | Reference | Independent of |
|---|---|---|
| Computation | Another decoder and program, same mask | Our code |
| Anatomy | Corrected or newly drawn masks by two reviewers; looking at overlays is not enough | Our segmentation model. No teacher-model masks |
| Clinical | Two blinded physicians, third for disagreements | LAA-950, masks, reports, models |

Existing COPDGene grades come from trained analysts. They would be a useful secondary reference, and must be named as such.

## 5. Data handling

- One screening log with counts only in public files.
- Patient lists, identifiers and values stay in approved storage. Groups smaller than the data holder's limit are not published.
- No image, mask, report or single-patient value goes to an online service.
- Cohorts A and C, the reserves and any further use of Cohort B are outside this plan.
