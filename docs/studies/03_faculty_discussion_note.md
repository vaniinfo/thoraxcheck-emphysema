# Two proposed emphysema studies: note for a faculty discussion

*Draft, 2026-12-27. For discussion only. No study has been approved, and no patient data has been requested.*

## What we would like to find out

On CT, emphysema looks dark. A computer can report the share of very dark lung, called LAA-950. We propose two separate studies.

| | Study 1: measurement | Study 2: added value of AI |
|---|---|---|
| **Question** | How much does LAA-950 change when airways and vessels are left out, and does this change with the image reconstruction? | Do LAA-950 and an AI model that reads the whole scan agree better with physicians *together* than the better one *alone*? |
| **Already known** | Airways and vessels are usually left out. Sharp images raise LAA-950. 5 % is a common research value, not a diagnosis | AI can detect emphysema. Visual reading and LAA-950 often disagree |
| **What we could add** | The size of the effect on the same scan, near 5 %, with masks checked by people | A fair test in patients the AI has not seen, judged by blinded physicians |
| **Our evidence so far** | In 33 scans the change was very small. In 45 pairs, leaving out vessels did **not** reduce the effect of sharp images | With labels taken from reports, the combination was **not shown** to be better than the best AI model alone |
| **Main weakness** | Masks not reviewed. Hardly any patients near 5 % | No physician reading. Models were trained on data from the same source |
| **Maturity** | Higher: the measurement exists and was checked for calculation errors | Lower: needs new patients and more readers |

Neither study would show that a measurement diagnoses emphysema. A small or negative result is possible in both.

## Eight decisions we need

1. **Lung region.** Which tissue belongs to the measured lung? What about scars at the edge and bullae?
2. **Vessels and airways.** How far should they be removed, and who checks the outlines by hand?
3. **Scan quality.** Which image type, slice thickness, breath and contrast are acceptable?
4. **Important difference.** How many percentage points would matter to you? Is 5 % useful as a reference line only?
5. **Institutional cases.** Is a small feasibility exercise (about 15 cases) possible, and what permission does it need? It would test the workflow, not accuracy.
6. **Second reader.** Who could read independently, and who decides disagreements?
7. **Larger source.** Who could sponsor access to a cohort such as COPDGene? Can two reconstructions of the same scan be confirmed?
8. **Statistics.** Who reviews the design? May the two studies share readings, and under which rules?

## People and time

| Role | Main tasks |
|---|---|
| Faculty lead | Clinical questions, sponsorship, ethics, permission |
| Two radiologists and a third reader | Blinded readings: about 56 hours for Study 1 and 180 for Study 2, assuming 12 minutes each |
| Student | Image and mask checks, literature, AI methods under supervision |
| Statistician | Sample size, frozen analysis plan, joining of the data |
| Project lead | Program, documentation, data protection |

**Illustrative 16 weeks for Study 1. The clock starts only after approval and data access, which may take months.**

| Weeks | Step | Continue only if |
|---|---|---|
| 1–2 | Final decisions, reader training | Questions 1–4 answered |
| 3–5 | Feasibility | Masks acceptable; needed number of patients is realistic |
| 6–7 | Freeze of the plan, patient selection | Statistician agrees |
| 8–9 | Measurements locked | Failures counted |
| 8–14 | Blinded readings and mask review | Two readers finished |
| 15–16 | Analysis and first draft | All data locked |

This is tight. Sixteen weeks do not include Study 2, which would start later.

## Where such work might be submitted

Study 1: medical physics or thoracic imaging journals, for example *Medical Physics*, *European Journal of Radiology* or *Academic Radiology*; if small, as a technical note. Study 2: radiology AI journals, for example *Radiology: Artificial Intelligence* or *European Radiology*. These are ideas, not expectations of acceptance.

## Open on our side

- Review of one example case, then **38 anatomical checks**: not done.
- **31 usability checks** of the viewer: not done.
- A local demonstration page is ready for a supervised look (`local/human_review/START_HERE_v1_18.html`, on the project computer only). The viewer version is a proposal and has not been accepted.
