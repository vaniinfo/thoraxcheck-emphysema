# Next steps — independent scientific review handoff (2026-12-26)

Read CLAUDE.md, STATUS.md, HANDOFF.md, DECISIONS.md and the latest local research documents 49–64 first. This handoff supersedes the older proposed 15% research criterion, not historical records. Reconcile with newer local commits and completed work; do not repeat completed experiments. If local instructions conflict or the working tree is dirty, preserve local work and stop for clarification rather than reset, overwrite or force merge.

## T01 — Scientific review amendments
Accept the development threshold analysis and DICOM tests as technical verification, not anatomical or clinical validation. Verify all numbers against local artifacts before recording: zero crossings between A–D does not establish equivalence; reported gap 4.2–10.5% limits inference near 5%; all three scans meeting 5% were sharp-kernel, not established false positives. Vessel/airway exclusion is established methodology, not novelty alone. The 5% research definition is not universal or validated for the refined denominator. Agreement is not accuracy or interchangeability without justified limits. Reconcile rounded versus exact B-to-D counts. Distinguish 18 full-engine comparisons from four arithmetic-only GE comparisons, if confirmed. Preserve dated historical records.

## T02 — Viewer v1.16
Implement new version per local document 62; preserve v1.15 and engine 1.0.0. Default research criterion >=5%, explicit strict < and inclusive <= -950 HU conventions, exact counts not rounded percentages, continuous metrics, clearly defined A–D, modified-denominator caveat. Suppress threshold classification for sharp/unknown kernel or other unsuitable acquisition; no diagnostic labels or lobar/ROI diagnostic threshold. Ensure selected HU convention consistently drives percentage, low-attenuation volume, overlay, ROI and CSV. Preserve existing controls, versioned config/provenance and tests. Build only from permitted existing artifacts; no distribution; human QA pending.

## T03 — Synthetic boundary refinement
Approve stage 1 of local document 64 only. Freeze configurations, endpoints and acceptance criteria before execution; separate development and evaluation configurations. Compare E0 original, E1 one-voxel erosion, E2 physical-distance erosion, E3 targeted refinement. Include no emphysema, peripheral/paraseptal and central emphysema, bullae, dense scar/consolidation, chest wall/diaphragm contamination, external low-density artifacts, anisotropic spacing, smooth/sharp simulations and noise levels. Measure non-lung removed/residual, genuine lung and low-density lung removed, total and low-attenuation volume error, LAA-950 bias against truth, spacing/reconstruction dependence. Quantify preferential dense-voxel removal bias. Do not optimize toward higher LAA or 5% agreement. No automatic adoption of erosion if E3 fails. No real-scan stage 2 or production method changes.

## T04 — Independent software comparison
Approve installation of 3D Slicer and compatible Chest Imaging Platform after source/dependency/license review, on D: outside Git. Verify HU, masks, geometry, volume and export. Start with synthetic known-answer cases, then same-CT/same-mask comparison per local document 63 on up to 10 eligible development scans selected by a prespecified rule. Compare exact counts, physical volume, LAA-950, low-attenuation volume, Perc15/histograms if supported; report unavailable metrics, no silent convention changes. No new segmentation or external CT uploads.

## T05 — DICOM limitations
Keep unresolved GE padding cases blocked; no generic override. Investigate vendor metadata, spatial padding and independent verification. Discover alternative public physical phantoms with consistent geometry and known dimensions; no additional dataset downloads. Compare with independent DICOM reader where feasible, disclose shared decoder dependencies.

## T06 — Borderline study protocol only
Propose development-only strata <1%, 1–3%, 3–5%, 5–8%, 8–15%, >15%, feasibility target 70 patients with extra representation 3–8%. Prespecified baseline method and random sampling within strata; no report labels, Method D results or desired crossings for selection. Prefer comparable smooth inspiratory noncontrast CT; sharp separately. Explain sample size, enrichment and generalizability. No new case selection or execution.

## T07 — Commercial benchmark discovery
Investigate Kirby/QIBA 50-scan benchmark availability, registration/use terms, reference measurements, masks, permitted comparison and publications. No registration or download. Method A initial conventional comparator, B–D alongside; no claim proprietary denominators match A.

## T08 — PACS roadmap only
Add duplicate/incomplete transfer handling, source series verification, study/series association, failure/retry, human approval, versioned provenance, research/clinical archive separation and quantitative/VLM service separation. No networking implementation, PACS connection or institutional patient access.

## T09 — Checkpoint and GitHub workflow
Maintain STATUS, HANDOFF, NEXT_STEPS, RESEARCH_TOPICS, DECISIONS, dated checkpoint, approved aggregate results, exact commit and changed-file inventory, outstanding decisions. Provide concise reviewer file list. Separate public-safe documentation from restricted local artifacts. Both privacy scans on actual staged contents; explicit staging inventory and licensing review. Local commits allowed for approved work; no push without explicit approval. No restricted imaging, patient-level results, CT hashes, identifiers, private correspondence, protected membership or unlicensed material in Git. Keep original lung_ct and frozen artifacts unchanged.

Final checkpoint: amendments, v1.16/tests, synthetic boundary results, independent same-mask results, DICOM limitations, borderline protocol, benchmark findings, PACS roadmap, portfolio, review inventory/local commits, decisions. All human QA stays pending until actual review. No protected cohort access (including B/C), new anatomical segmentation, VLM inference, training, physician distribution, institutional data access or production deployment. Preserve existing approval gates. Stop for review.
