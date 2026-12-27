# P01 experiment registry

> **DRAFT / PROPOSED — NOT FROZEN OR AUTHORIZED FOR EXECUTION**
> Version 0.2, 2026-12-27 (S08, S09).
> **Every entry is BLOCKED.** Each needs its own approval. Times are planning assumptions for people, after access exists.

| ID | Stage | Question | Needs first | Output | Assumed time |
|---|---|---|---|---|---|
| P1-E01 | Literature and definition | Which region and which difference matter? | Faculty answers ([75](../../parenchyma/75_clinical_questions.md)) | Signed-off definition sheet, δ | 2–3 weeks |
| P1-E02 | Local anatomical review | Are the existing masks usable? | A trained reviewer | Counts of pass, fail, unsure (38 rows) | 1–2 weeks |
| P1-E03 | Governance and source | Which source is available and allowed? | Sponsor | Approved access and storage plan | **Months, uncertain** |
| P1-E04 | Feasibility | Failure rate, spread, reading time | E01–E03 | Precision inputs; go or stop | 3–4 weeks |
| P1-E05 | Freeze and selection | – | E04, statistician | Frozen protocol, screening counts, locked list | 2–3 weeks |
| P1-E06 | Anatomical reference | P1-RQ6: how much do mask errors change LAA-950? | E05, two reviewers and a third | Reference masks; false exclusion, retained structures, change in LAA-950 | 8–12 weeks (240–480 hours for 60 cases) |
| P1-E07 | Main measurement | P1-RQ1, RQ1b, RQ2, RQ5 | E05 | Locked values for A–D | 1–2 weeks |
| P1-E08 | Reconstruction pairs | P1-RQ3 | E05, confirmed pairs | Locked paired values | 1–2 weeks |
| P1-E09 | Blinded reading | P1-RQ4 | E05, readers | Locked reference, then comparison | 6–8 weeks |
| P1-E10 | Report | – | E06–E09 | Manuscript, whatever the direction | 6–8 weeks |

## Details

**P1-E01.** *Success:* one written region definition, δ, and decisions on scar, bullae and slice thickness. *Stop:* faculty wants a region that no existing method provides; then a new method needs its own approval.

**P1-E02.** *Endpoint:* share of rows with a relevant airway, vessel or edge error. *Stop:* frequent serious errors; the study waits for better masks. *Confounder:* the reviewer may know the LAA-950 value; it must be hidden.

**P1-E03.** *Success:* written permission, sponsor, storage, and proof that slice thickness, kernel and acquisition identifiers survive de-identification. *Stop:* no source with patients near 5 %, or terms that do not permit publication.

**P1-E04.** *Inputs:* a small new set, up to 15 institutional cases if permitted. *Endpoints:* share measurable; spread of C minus A; excluded share *f* and excluded low share *l ÷ N*; share of patients in the narrow strata of the source; minutes per reading and per reference mask. *Go or no-go:* table in the [protocol](02_protocol_DRAFT.md) §10, with limits fixed before the start. *Change of plan:* if the change is small and mask errors do not matter, propose a technical note or a section of a validation paper. *Not allowed:* any accuracy statement.

**P1-E05.** *Success:* frozen before any C or D value of the main cohort exists. *Stop:* a stratum cannot be filled. Merge strata **before** the freeze, never after.

**P1-E06.** *Reference:* corrected or newly drawn masks by two independent reviewers. Looking at an overlay is not enough. *Sets:* random core and a separate challenging set. *Falsifies:* the assumption that Method C removes only non-lung structures. *Stop:* the two reviewers differ more from each other than the program differs from them.

**P1-E07.** *Main endpoint:* weighted mean of C minus A. *Beside it:* share of patients with a change above δ. *Falsifies:* the expectation of a clinically meaningful change, if the mean and nearly all single changes stay below δ. *Confounders:* severity mix, slice thickness, scanner maker, mask errors. *Resources:* ordinary computer for measurement; graphics card for the segmentation of new scans.

**P1-E08.** *Main endpoint:* contrast within patients. *Falsifies:* the idea that exclusion reduces the kernel effect, if the interval lies above zero. The exploratory pilot data point that way. *Groups:* pure kernel pairs and mixed-reconstruction pairs, never pooled as one kernel effect. *Confounders:* unconfirmed acquisition, uneven refusals. *Stop:* fewer than 50 confirmed pairs; then report descriptively.

**P1-E09.** *Main endpoint:* AUROC difference C minus A. *Reading load:* about 111 hours for 165 patients, with third reader, repeats and 75 pairs (assumptions in the [statistical plan](03_statistical_analysis_plan_DRAFT.md) §9). *Stop:* one reader only; then no accuracy statement. *Confounder:* the "trace" rule.

**P1-E10.** Negative and inconclusive results are reported. No result is held back because of its direction.

## Existing work that is not in this list

The runs behind [60](../../parenchyma/60_criterion_5pct_results.md), [67](../../parenchyma/67_software_comparison_stage1_results.md), [76](../../parenchyma/76_borderline_feasibility.md) and [77](../../parenchyma/77_kernel_exclusion_pairs.md) are finished development work. They are not repeated and do not count as any stage above.
