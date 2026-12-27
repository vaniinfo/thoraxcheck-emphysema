# P02 data and reference plan

> **DRAFT / PROPOSED — NOT FROZEN OR AUTHORIZED FOR EXECUTION**
> No application, download, registration or contact was made.

## 1. Requirements

| Requirement | Development | Locked test |
|---|---|---|
| Physician labels, blinded to QCT and VLM | Yes | Yes |
| Patients not in the training data of the models | Preferred; disclose | **Required, or stated as unknown** |
| Never used by us | No | **Yes** |
| Hospital different from development | – | Preferred |
| Enough emphysema and enough healthy or doubtful cases | Yes | Yes |
| Confirmed reconstruction pairs | No | For P2-RQ4 |

## 2. Candidate sources

| Source | Development | Test | Reason |
|---|---|---|---|
| **New institutional CT** | Possible | **Best candidate for exposure,** if never published | Needs ethics review, agreement and storage. One hospital only |
| **COPDGene** | Possible | Possible | Many patients with emphysema. Exposure of both VLMs is **not reported**: ask the authors. Existing grades come from trained analysts (S28); release not verified. Not external for networks trained on it (S37) |
| **NLST** | Not advised | **No** for COLIPRI | COLIPRI was pretrained on its images |
| **CT-RATE training or validation part** | Exposed | **No** | Training, prompt choice and published tests |
| **RAD-ChestCT** | – | Weak | Published test set for these models; labels from reports |
| **MESA** | – | Uncertain | Needs a sponsor; CT availability not verified |
| **Protected cohorts of this project** | **No** | **No** | Excluded from this plan |

Access details: [84](../../parenchyma/84_faculty_proposal_and_access.md) and [36](../../emphysema/36_external_datasets_COPDGene_MESA.md).

**Preferred combination:** development at one source, locked test at another. If only one source is available, split by patient before any result and call the test "internal".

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

P01 and P02 could read the same **new** patients once. This saves about 56 of 180 reading hours in the illustrative sizes, if all 140 P01 patients also served P02. Conditions: both protocols frozen first, overlap disclosed, and no P01 test result used for a P02 choice. P01 selects patients by LAA-950 level. **That selection would bias the P02 comparison, because LAA-950 is itself under test there.** Shared patients therefore suit P02 *development* better than the P02 test.

## 6. Data handling

Images, reports, scores and readings stay in approved storage. Public files hold group results only. Nothing goes to an online service.
