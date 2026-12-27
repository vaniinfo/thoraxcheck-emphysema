# Validation layers, cohort separation and shared infrastructure

> **DRAFT / PROPOSED — NOT FROZEN OR AUTHORIZED FOR EXECUTION**
> Version 0.2, 2026-12-27 (S11).

## 1. Three validation layers

Passing one layer says nothing about the next.

```mermaid
flowchart TD
    A["Original CT: density values and geometry"] --> B["Lung, airway and vessel masks"]
    B --> C["LAA-950 by Methods A to D"]
    C --> D["Comparison with independent readers"]

    V1["Layer 1: computational agreement<br/>same image, same mask, other software<br/>STATUS: done on small sets"] -.-> C
    V2["Layer 2: anatomical validity<br/>masks against human review<br/>STATUS: not done"] -.-> B
    V3["Layer 3: clinical comparison<br/>two blinded physicians<br/>STATUS: not done"] -.-> D
```

| Layer | What exists | What it does not show |
|---|---|---|
| 1. Computation | All 14 same-mask cases (4 synthetic, 10 development scans) gave identical counts in other software ([67](../parenchyma/67_software_comparison_stage1_results.md)). 11 DICOM series were decoded identically by an independent reader ([61](../parenchyma/61_dicom_and_numerical_validation.md)) | That the masks are right or the values mean disease |
| 1b. Physical size | One phantom: 3 of 5 limits passed, 2 failed, cause unknown ([78](../parenchyma/78_phantom_size_check.md)) | Accuracy is **not** established |
| 2. Anatomy | Nothing. 38 review rows are pending | – |
| 3. Clinical | Nothing. No blinded reading under protocol exists | – |

## 2. Cohort separation

```mermaid
flowchart LR
    subgraph OLD["Existing data: seen, never independent"]
      D1["Development scans<br/>33 + 5, 79 measured near 5 %, 278 with scores"]
      D2["Cohort B: 60 pairs<br/>no further use"]
    end
    subgraph LOCKED["Protected: not used by P01 or P02"]
      A1["Cohort A"]
      C1["Cohort C and reserves"]
    end
    subgraph NEW["New patients: need approval, permission and a sponsor"]
      F["Feasibility cases<br/>belong to no main cohort and no test"]
      P1T["P01 main cohort"]
      P1P["Confirmed same-acquisition pairs"]
      P2D["P02 development"]
      P2T["P02 locked test"]
    end
    D1 -- "design ideas only" --> F
    D2 -- "design ideas only" --> F
    F -- "precision and workflow only" --> P1T
    F -- "precision and workflow only" --> P2D
    P2D -- "frozen model only" --> P2T
```

## 3. What the two studies can share

| Shared | Condition |
|---|---|
| DICOM reading, original density values, geometry checks | Existing versions; no change now |
| Acquisition checks and the refusal rule at 4095 HU | Unchanged; refused scans are counted and reported |
| Versioned masks | Same version in both studies, recorded per scan |
| Method of the anatomical review | Same form and rules; separate patients |
| Reader form and adjudication rules | Frozen once, before either study reads |
| Data agreements, storage, access list | One governance file per data source |

## 4. Rules for separate patients

**Default: new patients, separate for every role, and separate hospitals where feasible.**

| Role | P01 main cohort | P01 mask reference | P02 development | P02 locked test |
|---|---|---|---|---|
| P01 main cohort | – | Yes, a subset | **No** | **No** |
| P02 development | **No** | **No** | – | **No** |
| P02 locked test | **No** | **No** | **No** | – |

1. **No P01 test patient in P02 development, and the reverse.**
2. **The P01 sample is not a P02 test.** It is selected by LAA-950, which P02 tests.
3. No P01 result is used for P02 fitting, choice of a method, a region, a feature or a cutoff, and the reverse.
4. All images of one patient stay in one group: reconstructions, repeat scans, duplicates and bootstrap copies.
5. **Two exceptions can be proposed,** with approval before any result exists:
   - a separately defined common feasibility or development group, which belongs to no main cohort and no test;
   - a common test whose sampling and questions fit both protocols from the start.
6. Both plans are frozen first, as far as they are affected. Any overlap is disclosed in both papers, with numbers and roles.
7. Lobar results are the most likely duplicate content. P1-RQ5 reports **measurement** by lobe; P2-E7 reports **model performance** by region.

*Version 0.1 allowed shared patients more freely, and the P02 data plan contradicted it. This version replaces both.*

## 5. Not changed by this plan

Engines 1.0.0, 1.1.0 and 1.2.0; the 4095 HU limit; all viewer versions; reader pages. Viewer v1.18 stays a proposed candidate. It hides the 5 % comparison when a technical check failed ([90](../parenchyma/90_checkpoint_2026-12-27.md)); the lead accepted this narrow behavior on 2026-12-27 (D56). Everything else about v1.18 is still open.
