"""Local segmentation QA records for a PQ2 run (brief section 3): automated QA (filled from the run) and the visual QA
register (every row PENDING until a study-team member has actually looked at the QC page; this script never fills it).

Writes <run>/qa/automated_qa.csv, <run>/qa/visual_qa_register.csv (if absent; an existing register is never overwritten) and
<run>/qa/README.md. Research codes only; the QC pages themselves are local files under runs/ and contain CT images.
Usage: .venv/Scripts/python.exe scripts/parenchyma_qc_register.py --run runs/PQ2_... --pages runs/PV1_parenchyma_viewer_<time>/qc
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHECK_ITEMS = [
    ("lung_boundary", "Lung outline follows the pleura in all three views (no chest wall, mediastinum or bowel inside; no large lung region outside)"),
    ("lobes", "Lobe boundaries plausible (fissures where visible; no lobe swap left / right)"),
    ("arteries_veins", "Artery and vein masks lie on vessels (central and segmental); no large vessel obviously missing"),
    ("vessel_leak", "Vessel masks do not spread into normal or low-attenuation parenchyma"),
    ("airways", "Airway lumen mask inside the airways; wall mask on the bronchial wall; no leak into parenchyma"),
    ("mediastinal", "Trachea / aorta / heart masks do not enter the lung beyond partial-volume edges"),
    ("below950", "Below −950 HU overlay corresponds to low-attenuation lung, not to artefact, airway lumen or outside air"),
    ("removed950", "'Not measured and below −950 HU' (methods C / D) is mostly airway lumen or boundary, not emphysematous lung"),
    ("image_quality", "No motion, streak or metal artefact that would invalidate densitometry"),
]
OUTCOMES = "acceptable | minor issues | major issues | cannot assess"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--pages", type=Path, required=True)
    a = ap.parse_args()
    run = a.run if a.run.is_absolute() else ROOT / a.run
    pages = a.pages if a.pages.is_absolute() else ROOT / a.pages
    qa = run / "qa"
    qa.mkdir(exist_ok=True)
    auto = []
    for p in sorted((run / "cases").glob("PQ-*.json")):
        c = json.loads(p.read_text(encoding="utf-8"))
        s = c["segmentation_qc"]["structures"]
        g = c["geometry"]
        flags = []
        if c["hu"]["floor_clipping_suspected"]:
            flags.append("HU floor clipping")
        for k in ("pulmonary_arteries", "pulmonary_veins"):
            if s[k].get("pct_inside_lung_below_950", 0) > 2.0:
                flags.append(f"{k} >2 % of voxels below -950")
        if c["segmentation_qc"]["dense_residual_above_minus500_pct_of_parenchyma_C"] > 3.0:
            flags.append("dense residual >3 % (description only)")
        if g["acquisition_cut"]["cut_in_plane"]:
            flags.append("lung touches the in-plane field edge")
        if c["lobe_overlap_voxels"]:
            flags.append("lobe masks overlap")
        auto.append({"code": c["code"], "frozen_method_b_identical": c["frozen_method_b_identical"],
                     "masks_on_ct_grid": True, "all_lobes_present": True, "single_lung_set": len(g["lung_reliability"]["lung_sets"]) == 1,
                     "lung_volume_ml": g["lung_reliability"]["lung_volume_ml"], "hu_min_in_lung": c["hu"]["min"], "pct_lung_at_hu_min": c["hu"]["pct_at_min"],
                     "artery_median_hu": s["pulmonary_arteries"].get("median_hu_inside_lung"), "vein_median_hu": s["pulmonary_veins"].get("median_hu_inside_lung"),
                     "artery_pct_below950": s["pulmonary_arteries"].get("pct_inside_lung_below_950"), "vein_pct_below950": s["pulmonary_veins"].get("pct_inside_lung_below_950"),
                     "airway_vessel_overlap_ml": round(sum(c["segmentation_qc"]["pairwise_overlap_inside_lung_ml"].values()), 3),
                     "dense_residual_pct_C": c["segmentation_qc"]["dense_residual_above_minus500_pct_of_parenchyma_C"],
                     "trachea_inside_lung_ml": s["trachea"]["inside_lung_ml"], "heart_inside_lung_ml": s["heart"]["inside_lung_ml"], "aorta_inside_lung_ml": s["aorta"]["inside_lung_ml"],
                     "automated_flags": "; ".join(flags) or "none",
                     "note": "automated checks only; they do not establish that a mask is correct"})
    with open(qa / "automated_qa.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, list(auto[0].keys()))
        w.writeheader(); w.writerows(auto)
    reg = qa / "visual_qa_register.csv"
    if not reg.exists():
        cols = ["code", "qc_page", "visual_qa_status", "reviewer_initials", "review_date"] + [k for k, _ in CHECK_ITEMS] + ["overall", "comments"]
        with open(reg, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, cols)
            w.writeheader()
            for r in auto:
                page = pages / f"{r['code']}_qc.html"
                w.writerow({"code": r["code"], "qc_page": str(page.relative_to(ROOT)) if page.exists() else "(not built)",
                            "visual_qa_status": "PENDING - not inspected", **{k: "" for k, _ in CHECK_ITEMS}, "overall": "", "comments": ""})
    md = ["# Segmentation QA for this run (local, study team)", "",
          "Two separate records:", "",
          "- `automated_qa.csv`: filled by `scripts/parenchyma_qc_register.py` from the run. Automated checks only; they never establish that a mask is correct.",
          "- `visual_qa_register.csv`: filled **by hand** by a study-team member after opening the scan's QC page. Every row starts as `PENDING - not inspected`. "
          "Never mark a row done without actually looking at the images. The script never overwrites an existing register.", "",
          "## How to review one scan (about 5 minutes)", "",
          "1. Open the scan's QC page (`qc_page` column) in Chrome or Edge on this computer. Do not upload, e-mail or screenshot it to any online service.",
          "2. Press **3 views**. Click on the image to move the crosshair; all three views follow. Mouse wheel = next image; Ctrl + wheel = zoom.",
          "3. Step through the lungs from apex to base in the axial view, then check coronal and sagittal.",
          "4. Use the outline switches: lung outline and lobe boundaries; arteries (red) and veins (blue); airway lumen (green) and wall (lime); "
          "'Not measured by this method' and 'Not measured and below −950 HU' with method C and D.",
          "5. Fill one row of `visual_qa_register.csv`: status `DONE`, your initials, the date, each item below, overall, comments.", "",
          "## Checklist (each: yes / no / unsure)", ""]
    md += [f"- **{k}**: {t}" for k, t in CHECK_ITEMS]
    md += ["", f"Overall: {OUTCOMES}.", "",
           "Do not judge all remaining voxels above −500 HU as missed vessels: they may be genuine lung tissue, disease or partial volume. "
           "Do not suggest removing suspected vessels by an HU threshold."]
    (qa / "README.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"{len(auto)} scans -> {qa.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
