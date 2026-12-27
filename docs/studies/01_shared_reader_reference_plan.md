# Shared reader and reference plan

> **DRAFT / PROPOSED — NOT FROZEN OR AUTHORIZED FOR EXECUTION**
> Version 0.2, 2026-12-27 (S11).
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
- **Eligibility is fixed before the first case:** qualification, chest CT experience, and a passed practice set.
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

## 4. Designated scan

- One scan per patient, chosen by a fixed rule before reading: soft kernel, thinnest slices, complete lung.
- Actual scan quality is recorded for each scan. A label such as "standard" is not enough.
- In paired data the reference belongs to the patient. If both images are read, this is a separate analysis.
- The anatomical review stays separate and cannot change an interpretation.

## 4b. Order of locking

1. Case list, exclusions and random order are locked.
2. Measurements and model outputs are produced and locked by the technical team. Readers cannot see them.
3. Each reader finishes and locks all answers.
4. Agreement between readers is calculated from the locked answers.
5. The third reader reads the selected cases.
6. The final reference is locked.
7. Only then are measurements, model outputs and reference joined, by the statistician or a named person who did not tune the methods.

## 5. Adjudication (proposal; faculty decides)

**The third reader is asked when**
- the two answers on presence differ, or one of them is "cannot decide";
- one reader says "absent" or "trace" and the other a higher grade;
- the centrilobular grades differ by two steps or more, or one reader could not grade;
- the paraseptal answers differ.

The third reader first answers alone, then may see the two earlier answers without names. Only the first, independent answer enters the rules below.

| Item | Two readers agree | With three answers | No solution |
|---|---|---|---|
| **Presence** | That answer. Twice "cannot decide" goes to the third reader | At least two equal answers decide | Three different answers: "cannot decide" |
| **Centrilobular grade** | That grade. One step apart, without a third reading: the lower grade; repeated with the higher one | Middle value of the three grades | Fewer than three grades: two equal grades decide, otherwise "cannot decide" |
| **Paraseptal** | That answer | At least two equal answers decide; three different grades: the middle one | "Cannot decide" |

- The two scales are never mixed, added or averaged.
- **The presence rule and the grade rule must not contradict each other.** If they do (for example "present" and "absent" as grade), the case is listed and the third reader corrects the record before the lock.
- A third reading that was needed but not done is "not adjudicated". This is missing, not "cannot decide".
- **"Trace":** faculty chooses before the freeze whether it counts as present. The other choice is always shown as well.
- Original answers are never overwritten. Results are reported for reader 1, reader 2 and the final reference.
- LAA-950, earlier reports, language models and teacher models never decide a reading.

## 6. Agreement measures

| Answer | Measure |
|---|---|
| Presence | Counts in a full table, percent agreement, kappa **and** AC1 (kappa becomes unstable when one answer is rare) |
| Centrilobular grade | Weighted kappa; weights fixed beforehand |
| Paraseptal | Its own table and weighted kappa; never pooled with the centrilobular scale |
| Lobes | Per lobe, grouped by patient; exploratory |

- **Between readers:** first answers only, before the third reading.
- **Within one reader:** the repeated subset, at least 4 weeks later. The first answer stays the one that counts.
- Every measure has an interval from bootstrap samples of patients. Samples in which it cannot be calculated are counted and reported.
- Missing answers and "cannot decide" are counted separately.

## 7. Workload (assumption: 12 minutes per reading; to be measured)

| Study | Patients | Two readers | Third reader (25 %) | Repeats (10 %, both) | Second image of 75 pairs | Hours |
|---|---:|---:|---:|---:|---:|---:|
| P01 | 165 | 330 | 41 | 32 | 150 | about 111 |
| P02 | 450 (150 + 300) | 900 | 112 | 90 | 150 | about 250 |
| P02, larger | 550 (150 + 400) | 1,100 | 138 | 110 | 150 | about 300 |

The mask reference of P01 comes on top: 240–480 hours for 60 cases (assumption). The earlier figures of 56 and 180 hours counted only the two first readings for 140 and 450 patients.

## 8. Other clinical data

Lung function, if approved and available, is a secondary clinical comparison. It is not a reference for emphysema on CT.
