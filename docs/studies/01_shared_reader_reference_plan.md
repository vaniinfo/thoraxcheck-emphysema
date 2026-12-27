# Shared reader and reference plan

> **DRAFT / PROPOSED — NOT FROZEN OR AUTHORIZED FOR EXECUTION**
> No reader page is changed, no material is sent, and no answer is opened by this document.

It extends the concept in [docs/emphysema/50](../emphysema/50_clinical_validation_concept.md). The wording of the visual categories comes from [docs/emphysema/03a](../emphysema/03a_fleischner_definitions.md).

## 1. Two separate reviews

| | Anatomical review | Interpretation review |
|---|---|---|
| Question | Is the outline of lung, airway and vessel correct? | Is emphysema visible, which type, and how much? |
| Reviewer sees | CT with mask outlines | CT only |
| Reviewer does not see | LAA-950 values, model scores, reports | Masks, LAA-950, model scores, reports, the other reader's answers |
| Unit | Region or structure in one reconstruction | One patient, one designated reconstruction |
| Used in | P1-E06 | P1-E09, P2-E1 to P2-E7, P2-E9 |

The same person should not do both reviews on the same case. If that cannot be avoided, the interpretation review comes first and is locked.

## 2. Readers

- **Two** physicians with chest CT experience read every case independently.
- A **third** reads the cases named in section 5. That reader is also blinded to QCT, models and reports.
- Nobody who built the methods or chose the cases reads.
- Each reader trains on separate practice cases that are never analyzed.
- Order is random and different for each reader.
- A random subset is read again after at least 4 weeks, to measure how consistent one reader is.

## 3. What the form should record (proposal for a separately versioned form)

| Item | Answers | Notes |
|---|---|---|
| Emphysema present | yes / no / cannot decide | "Cannot decide" is a result, not a missing value |
| Confidence | fixed steps, wording to be decided | Kept apart from presence |
| Centrilobular grade | absent, trace, mild, moderate, confluent, advanced destructive | One ordered scale |
| Paraseptal | absent, mild, substantial | **Separate** scale |
| Panlobular | not seen / suspected | Term is reserved in the Fleischner text; not placed on the centrilobular scale |
| Lobes involved | each of five lobes: yes / no / cannot decide | Exploratory |
| Bullae (larger than 1 cm) | yes / no, and side | Matters for the lung edge |
| Scar or fibrosis at the lung edge | yes / no / cannot decide | Matters for Methods B and D |
| Image suitable for reading | yes / limited / no, with reason | Kept even when "no" |

**Definitions that need a faculty decision before use**
- The Fleischner percentages for the centrilobular grades refer to a *lung zone*. The source does not define the zone boundaries.
- How a small apical finding is handled.
- Whether "trace" counts as present. **This changes the main result of both studies.** Both readings must be reported.

LAA-950 is never used to define any of these answers. That would make the comparison circular (as in S40 of the [literature record](00_literature_search_2026-12-27.md)).

## 4. Order of locking

1. Case list, exclusions and random order are locked.
2. Measurements and model outputs are produced and locked by the technical team. Readers cannot see them.
3. Each reader finishes and locks all answers.
4. Agreement between readers is calculated from the locked answers.
5. The third reader reads the selected cases.
6. The final reference is locked.
7. Only then are measurements, model outputs and reference joined, by the statistician or a named person who did not tune the methods.

## 5. Adjudication

- Sent to the third reader: different answers on presence; any "cannot decide" on presence; a difference of two or more centrilobular grades.
- The third reader first gives an independent answer, then may see the two earlier answers without names.
- Majority decides. If there is no majority, the reference is "cannot decide".
- Original answers are never overwritten. Results are reported for reader 1, reader 2 and the final reference.
- No language model or teacher model decides or replaces a reading.

## 6. Agreement measures

| Answer | Measure |
|---|---|
| Presence | Counts in a full table, percent agreement, kappa **and** AC1 (kappa becomes unstable when one answer is rare) |
| Centrilobular grade | Weighted kappa; weights fixed beforehand |
| Paraseptal | Its own table and weighted kappa; never pooled with the centrilobular scale |
| Lobes | Per lobe, grouped by patient; exploratory |

Bootstrap samples in which kappa cannot be calculated are counted and reported.

## 7. Workload (assumption: 12 minutes per reading; to be measured)

| Study | Illustrative size | Two readings | Hours in total |
|---|---|---|---|
| P01 | 140 patients | 280 | 56 |
| P02 | 450 patients (150 development, 300 test) | 900 | 180 |

The third reader and the repeated subset are extra. **P02 needs about three times the reader time of P01**; this is one reason to treat it as the later study.

## 8. Other clinical data

Lung function, if approved and available, is a secondary clinical comparison. It is not a reference for emphysema on CT.
