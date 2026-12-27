# Study 2 in one page: do AI and lung density see different things?

*Draft concept sheet, 2026-12-27, for students and faculty. Planning only; not approved.*

**Background.** LAA-950 counts very dark lung. A 3D vision-language model has learned from many CT scans and their reports. It scores how well a scan fits a phrase such as "emphysema".

**The question.** Judged by independent physicians: are both together better than the better one alone?

**Known from other studies**
- AI can detect and grade emphysema. Networks trained for this task followed visual grading better than density measures in their own studies. One has public model files.
- Image networks were already combined with density measures, to predict lung function or COPD.
- A preprint of December 2026, not yet peer reviewed, compared several of our candidate models with radiologist labels. We found no comparison with density measures in it.

**Our early results.** In 278 patients, with labels from reports and not from physicians, adding density to the best AI model changed its performance (AUROC) by +0.007 (−0.012 to 0.046). **This does not show a benefit.** The interval also has a known fault.

**What the study could add.** A fair test: the methods are chosen and locked first, then tested once in separate patients who were read by two blinded physicians.

**What we need**
- New patients for development and other new patients for the test. Patients of Study 1 are not used.
- Proof, as far as possible, that the AI was not trained on the test patients. "We do not know" is not proof.
- Probably 150–250 or more patients with emphysema in the test, and as many without.
- About 250 hours of reading. Permission. A statistician.

**Proceed, reduce or postpone?** *Our suggestion: keep it as a plan and postpone.* Start only if a suitable test source and two readers are confirmed. A small descriptive analysis is possible, but could not show added value.

**What the study cannot show.** Not that the AI makes a diagnosis. Not that it beats specialized emphysema networks, unless one is tested on the same patients.

More: [protocol draft](P02_qct_vlm_complementarity/02_protocol_DRAFT.md)
