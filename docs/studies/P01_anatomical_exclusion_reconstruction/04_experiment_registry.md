# P01 experiment registry

> **DRAFT / PROPOSED — NOT FROZEN OR AUTHORIZED FOR EXECUTION**
> **Every entry is BLOCKED.** Each needs its own approval. Times are planning assumptions for people, after access exists.

| ID | Stage | Question | Needs first | Output | Assumed time |
|---|---|---|---|---|---|
| P1-E01 | Literature and definition | Which region and which difference matter? | Faculty answers ([75](../../parenchyma/75_clinical_questions.md)) | Signed-off definition sheet, δ | 2–3 weeks |
| P1-E02 | Local anatomical review | Are the existing masks usable? | A trained reviewer | Counts of pass, fail, unsure (38 rows) | 1–2 weeks |
| P1-E03 | Governance and source | Which source is available and allowed? | Sponsor | Approved access and storage plan | **Months, uncertain** |
| P1-E04 | Feasibility | Failure rate, spread, reading time | E01–E03 | Precision inputs; go or stop | 3–4 weeks |
| P1-E05 | Freeze and selection | – | E04, statistician | Frozen protocol, screening counts, locked list | 2–3 weeks |
| P1-E06 | Anatomical validity | Do masks match human review? | E05, two reviewers | Overlap, boundary error, wrongly excluded low-density volume | 4–6 weeks |
| P1-E07 | Main measurement | P1-RQ1, RQ2, RQ5 | E05 | Locked values for A–D | 1–2 weeks |
| P1-E08 | Reconstruction pairs | P1-RQ3 | E05, confirmed pairs | Locked paired values | 1–2 weeks |
| P1-E09 | Blinded reading | P1-RQ4 | E05, readers | Locked reference, then comparison | 6–8 weeks |
| P1-E10 | Report | – | E06–E09 | Manuscript, whatever the direction | 6–8 weeks |

## Details

**P1-E01.** *Success:* one written region definition, δ, and decisions on scar, bullae and slice thickness. *Stop:* faculty wants a region that no existing method provides; then a new method needs its own approval.

**P1-E02.** *Endpoint:* share of rows with a relevant airway, vessel or edge error. *Stop:* frequent serious errors; the study waits for better masks. *Confounder:* the reviewer may know the LAA-950 value; it must be hidden.

**P1-E03.** *Success:* written permission, sponsor, storage, and proof that slice thickness, kernel and acquisition identifiers survive de-identification. *Stop:* no source with patients near 5 %, or terms that do not permit publication.

**P1-E04.** *Inputs:* a small new set, up to 15 institutional cases if permitted. *Endpoints:* share measurable; standard deviation of C minus A; excluded share *f*; departure from the predicted change; minutes per reading. *Go:* the needed sample is reachable. *Change of plan:* the change is predictable within a margin fixed beforehand. Then propose a technical note. *Not allowed:* any accuracy statement.

**P1-E05.** *Success:* frozen before any C or D value of the main cohort exists. *Stop:* a stratum cannot be filled; reduce or merge strata **before** the freeze, never after.

**P1-E06.** *Reference:* manual review or drawing in a random subset per stratum, plus a separately reported subset with edge disease. *Endpoints:* agreement between two people, overlap and distance per structure, low-density lung removed by mistake (mL and points). *Falsifies:* the assumption that Method C removes only non-lung structures.

**P1-E07.** *Main endpoint:* weighted mean of C minus A. *Falsifies:* the expectation of a clinically relevant change, if the interval lies within ±δ. *Confounders:* severity mix, slice thickness, scanner maker, mask errors. *Resources:* ordinary computer for measurement; graphics card for the segmentation of new scans.

**P1-E08.** *Main endpoint:* contrast within patients. *Falsifies:* the idea that exclusion reduces the kernel effect, if the interval lies above zero. The pilot data point that way. *Confounders:* different geometry, unconfirmed acquisition, uneven refusals. *Stop:* fewer than 50 confirmed pairs; then report descriptively.

**P1-E09.** *Main endpoint:* AUROC difference C minus A. *Reading load:* about 56 hours for 140 patients at 12 minutes per reading. *Stop:* one reader only; then no accuracy statement. *Confounder:* the "trace" rule.

**P1-E10.** Negative and inconclusive results are reported. No result is held back because of its direction.

## Existing work that is not in this list

The runs behind [60](../../parenchyma/60_criterion_5pct_results.md), [67](../../parenchyma/67_software_comparison_stage1_results.md), [76](../../parenchyma/76_borderline_feasibility.md) and [77](../../parenchyma/77_kernel_exclusion_pairs.md) are finished development work. They are not repeated and do not count as any stage above.
