# Research supervisor checkpoint reporting standard

> Extended by `docs/RESEARCH_SUPERVISOR_REPORTING.md` (2026-12-21), which adds the review-package layout and the sharing rules. Both apply.

Set by the project lead on 2026-12-21. It applies to every major research checkpoint.

**Audience.** An independent AI research supervisor with **no access** to this repository, its run outputs or earlier sessions. The report must let that reviewer check the methodology, interpret the results, find errors and recommend next steps. **The purpose is independent review, not showing that the research succeeded.**

## Deliverables (all three at each checkpoint)

| | Output | Form |
|---|---|---|
| A | Executive checkpoint summary | concise Markdown, pasteable as is: the main results, limitations and decisions |
| B | Detailed scientific checkpoint | comprehensive Markdown: methodology, complete results, statistics, supporting evidence |
| C | Supporting evidence package | a folder with CSV result tables, figures, raw model response examples, configurations and statistics outputs |

## Required content

1. **Research context:** objectives, research questions, phase and scope, approved decisions, changes to the plan.
2. **Methodology, per experiment:**
   - hypothesis or question;
   - dataset and reference standard;
   - patients, scans, positives and negatives;
   - cohort designation;
   - model, version and configuration;
   - preprocessing and anatomical coverage;
   - exact prompts;
   - controls;
   - metrics;
   - deviations from the protocol.
3. **Results in tables:**
   - baseline and experimental results;
   - absolute and relative differences;
   - CIs;
   - significance and multiplicity;
   - missing data and exclusions;
   - failure rates;
   - patient-level examples;
   - inter-reader agreement;
   - negative and inconclusive findings.

   Every number is verified against the run files.
4. **Visual evidence:** original images, overlays, actual model inputs, crop and coverage comparisons, paired reconstructions, successes and failures, reader-interface screenshots. Only images approved for sharing, de-identified.
5. **Raw model behaviour:** for each important LVLM finding, the prompt, the image-selection method, the raw response, the parsed response, the reference and any discrepancy. Never only the post-processed output when the raw response contradicts itself.
6. **Interpretation**, separated into: observed results; supported conclusions; possible explanations; unverified hypotheses; unexpected findings; alternative interpretations. Agreement or consistency is not correctness. A negative finding is stated only within the tested conditions.
7. **Implementation and QA:**
   - files changed;
   - tests (passed / failed / skipped);
   - known defects and open QA issues;
   - running jobs;
   - resource failures;
   - changes made without approval.
8. **Limitations:** training-data overlap, leakage and prior exposure, the reference standard, sample size, acquisition variability, preprocessing, the models, the statistics, confounders.
9. **Decisions requiring approval:** options, recommendation, rationale, implications, effort and GPU needs, risks of acting and of not acting. Work does not continue past an approved checkpoint without authorisation.
10. **Final verification:**
    - numbers checked against artifacts;
    - denominators;
    - consistency with earlier checkpoints;
    - corrected historical statements;
    - completed vs proposed work;
    - remaining blockers.

## Project rules that apply

- No PHI, credentials or restricted clinical data in any package.
- CT images, overlays and reader-page screenshots go into a shared package only after the lead approves; until then they are listed as "prepared, pending approval".
- Readers appear by role only.
- The lead does the sharing. Nothing is sent to an external service by the pipeline or by Claude Code.
