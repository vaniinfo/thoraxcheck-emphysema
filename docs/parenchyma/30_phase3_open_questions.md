# 30. Phase 3: decisions required

*2026-12-25. Earlier open items still open: Q-C1 (which method the 15 % criterion is for), Q-P2-3 (now answered by the Level 1 / Level 2 plan, `26`), Q-P2-4 (no scans near 15 %; cohort not expanded).*

| # | Question | Options | Recommendation |
|---|---|---|---|
| Q-P3-1 | Accept the frozen addendum rules (`25`) as the project's revised E4 / E1 rules for future public-data work? | (a) Accept as is; (b) accept with changes before any further use; (c) keep them for this addendum only | (c) until the visual review of the flagged scans is done, then (a) or (b) |
| Q-P3-2 | PQ-95 (metal reach into the lung) and PQ-98 (possible corruption; heart mask spanning about 50 cm): local human review | (a) Review both on the study workstation and record the outcome; (b) leave them excluded | (a). Neither is measured until then |
| Q-P3-3 | Pool the addendum (5 scans) with the 33 for future analyses? | (a) Report separately only; (b) a labelled combined analysis next to the unchanged 33-scan result | (a) for now. All 5 have low LAA-950 and would not change any conclusion |
| Q-P3-4 | QCT engine 1.0.0 for future measurements, in place of the Phase 2 script path? | (a) Yes, for new runs, with the frozen code kept for historical comparison; (b) not yet | (a). It reproduced all 33 + 5 measurements exactly and fixes the histogram double count |
| Q-P3-5 | Delivery format | (a) Standalone HTML (current); (b) folder package with binary data and file choice (`28`) | (a) as default and fallback; (b) only if size becomes the problem, after a usability test |
| Q-P3-6 | Demonstration package (`28` §4): approve the selection rule, the three scans and the README text? Confirm permission to show the embedded CT images to the named physicians? | approve / change / defer | Defer sending until Level 1 / 2 QA and the usability checklist are done |
| Q-P3-7 | Public DICOM test set to compare the new loader with an independent reader (SimpleITK) | (a) A small public phantom or DICOM sample; (b) LIDC-IDRI DICOM, used only as a loader test (LIDC is paused); (c) wait for institutional data | (a) or (b), with the lead's approval; no download was made |
| Q-P3-8 | Analysis plan: how to handle kernel and dose for LAA-950 (`22`) | (a) Stratify by kernel and report dose; (b) restrict to soft kernels; (c) a separately validated harmonisation method (new work) | (a) for now; (c) only as a separate, validated project |
| Q-C1 (open) | Which method (A / B vs C / D) is the 15 % whole-lung criterion meant for? Is it ever meant for lobes? | clinical lead | — |

## Decisions (2026-12-25)

The lead's decisions are recorded in `32`. In short: Q-P3-1 approved for future development runs (Phase 2 cohort and results preserved); Q-P3-2 both scans stay excluded until local human review; Q-P3-4 engine 1.0.0 approved for new development work (frozen engine kept); Q-P3-5 standalone HTML default, binary folder option kept for unusually large scans; Q-P3-6 the three cases provisionally approved, subject to visual QA and sharing permissions; Q-C1 still unresolved.
