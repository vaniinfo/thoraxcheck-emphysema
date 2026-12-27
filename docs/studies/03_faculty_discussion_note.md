# Two proposed emphysema studies: note for a faculty discussion

*Draft 2, 2026-12-27. For discussion only. No study has been approved, and no patient data has been requested.*

One-page summaries: [Study 1](05_concept_sheet_P01.md) · [Study 2](06_concept_sheet_P02.md)

## What we would like to find out

On CT, emphysema looks dark. A computer can report the share of very dark lung, called LAA-950. We propose two separate studies.

| | Study 1: measurement | Study 2: added value of AI |
|---|---|---|
| **Question** | When airways and vessels are left out, how much does LAA-950 change in a single patient, and how much of this comes from mistakes in the computer's outlines? | Do LAA-950 and an AI model agree better with physicians *together* than the better one *alone*? |
| **Already known** | Airways and vessels are usually left out. Sharp images raise LAA-950. Leaving out dense tissue raises the percentage by simple arithmetic | AI can detect and grade emphysema, also with specially trained networks. Visual reading and LAA-950 often disagree |
| **Our early results** | In 33 scans the typical change was very small. In 45 image pairs, leaving out vessels did **not** reduce the effect of sharp images | With labels taken from reports, the combination was **not shown** to be better than the best AI model alone |
| **What could be new** | Human-checked outlines, and their effect on the result of each patient | A fair test in separate patients, judged by blinded physicians |
| **Main weakness** | Outlines not reviewed. Hardly any patients near 5 % | No physician reading. A preprint of December 2026 is close |
| **Our suggestion** | **Go on to a small feasibility stage** | **Plan only, start later or not at all** |

"What could be new" rests on a limited search by one AI-assisted screener.

## Three different checks

1. **Is the calculation right?** Tested on small sets. Other software gave the same counts.
2. **Are the outlines right?** **Not tested.**
3. **Does the number agree with physicians?** **Not tested.**

Neither study would show that a measurement diagnoses emphysema. 5 % is a research reference, not a diagnostic limit.

## Ten decisions we need

1. **Lung region.** What belongs to the measured lung? What about scars at the edge and bullae?
2. **Reference outlines.** Who draws or corrects airways and vessels, and in how many scans? This may take 240–480 hours for 60 scans.
3. **Scan quality.** Which image type, slice thickness, breath and contrast are acceptable?
4. **Important difference.** How many percentage points matter to you?
5. **Main result of Study 1.** The average change, or the share of patients with an important change?
6. **"Trace" emphysema.** Does it count as present?
7. **Institutional cases.** Is a small exercise (about 15 cases) possible, and what permission does it need? It would test the workflow, not accuracy.
8. **Readers.** Who could read independently, and who decides disagreements?
9. **Larger source.** Who could sponsor access? It needs patients near 5 % and confirmed image pairs. These patients are rare: if they are 1 % of a group, 2,500 must be measured to find 25.
10. **Study 2.** Go on, reduce, or stop? A statistician should advise on both studies.

## People and time

| Role | Main tasks | Study 1 | Study 2 |
|---|---|---|---|
| Faculty lead | Clinical questions, sponsorship, ethics | | |
| Two radiologists and a third | Blinded readings, about 12 minutes each (assumption) | about 111 hours | about 250 hours |
| Two outline reviewers | Reference outlines | 240–480 hours | – |
| Student | Image checks, literature, supervised methods work | | |
| Statistician | Size, frozen plan, joining of the data | | |
| Project lead | Program, documentation, data protection | | |

**Study 1, only after approval and data access, which may take months:**

| Step | Weeks | Continue only if |
|---|---|---|
| Decisions, reader training | 1–2 | Decisions 1–6 made |
| Feasibility | 3–6 | Outlines acceptable; enough patients near 5 % |
| Freeze, patient selection | 7–9 | Statistician agrees |
| Measurement, readings, reference outlines | 10–20 | Two readers finished |
| Analysis, first draft | 21–24 | All data locked |

## When to stop

- **Study 1:** the change is small in nearly all patients and mistakes in the outlines do not matter. Then a short technical note is enough.
- **Study 2:** no separate test patients, fewer than two readers, or another group publishes the answer.

Stopping early would be a good use of the plan, not a failure.

## Open on our side

- Review of one example case, then **38 anatomical checks**: not done.
- **31 usability checks** of the viewer: not done.
- A demonstration page is ready for a supervised look, on the project computer only. The viewer is a proposal and has not been accepted. Only one safety rule is settled: it hides the 5 % comparison when a technical check has failed.
