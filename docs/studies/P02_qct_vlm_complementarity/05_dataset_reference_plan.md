# P02 data and reference plan

> **DRAFT / PROPOSED — NOT FROZEN OR AUTHORIZED FOR EXECUTION**
> Version 0.2, 2026-12-27 (S10, S11).
> No application, download, registration or contact was made.

## 1. Requirements

| Requirement | Development | Locked test |
|---|---|---|
| Physician labels, blinded to QCT and VLM | Yes | Yes |
| Exposure of each exact model version | Documented | **Documented and acceptable for the primary claim.** Unknown: secondary analysis only, with label |
| Never used by us | No | **Yes** |
| Hospital different from development | – | Preferred |
| Enough emphysema and enough healthy or doubtful cases | Yes | Yes |
| Confirmed reconstruction pairs | No | For P2-RQ4 |

## 2. Candidate sources

| Source | Development | Test | Reason |
|---|---|---|---|
| **New institutional CT** | Possible | **Candidate** after checks of origin, duplicates and earlier sharing | "Never published" does not prove "never used". Needs ethics review, agreement and storage. One hospital only |
| **COPDGene** | Possible | Possible | Many patients with emphysema. Exposure of both VLMs is **unknown**. A question to the authors would need approval. Existing grades come from trained analysts (S28); release not verified. Not external for networks trained on it (S37, S46) |
| **NLST** | Not advised | **No** for COLIPRI | COLIPRI was pretrained on its images |
| **CT-RATE training or validation part** | Exposed | **No** | Training, prompt choice and published tests |
| **RAD-ChestCT** | – | Weak | Published test set for these models; labels from reports |
| **MESA** | – | Uncertain | Needs a sponsor; CT availability not verified |
| **Protected cohorts of this project** | **No** | **No** | Excluded from this plan |

Access details: [84](../../parenchyma/84_faculty_proposal_and_access.md) and [36](../../emphysema/36_external_datasets_COPDGene_MESA.md).

**Preferred combination:** development at one source, locked test at another. If only one source is available, split by patient before any result and call the test "internal". A different hospital alone does not prove that data are unseen.

## 3. Reference

- Two blinded physicians, a third for disagreements ([shared plan](../01_shared_reader_reference_plan.md)).
- Original answers stay stored and are analyzed.
- Not accepted as reference: report labels, LAA-950, model output, or a language model.
- Existing trained-analyst grades may be a secondary reference, and are named as such.

## 4. Order of locking

1. Exposure table and patient list.
2. Frozen models and settings.
3. Model outputs for the test, without reference.
4. Readers' answers, then adjudication.
5. Joining, by a person who tuned nothing.

## 5. Relation to P01

**Separate patients.** No patient of the P01 main cohort serves in P02 development or test, and the reverse. P01 selects patients by LAA-950. That method is under test in P02, so the comparison would be biased.

Only two exceptions can be proposed. Each needs approval **before any result exists**:
1. a separately defined common **feasibility or development** group, which belongs to neither main cohort nor test;
2. a common test whose sampling fits both protocols from the start. The present P01 sample does not.

Details: [shared plan](../02_shared_validation_and_cohort_separation.md) §4. *Correction:* version 0.1 suggested that the 140 P01 patients could serve P02 development and save about 56 reading hours. That conflicted with the shared plan and is withdrawn.

## 6. Data handling

Images, reports, scores and readings stay in approved storage. Public files hold group results only. Nothing goes to an online service.
