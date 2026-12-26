"""Aggregate tables (no per-scan values) from a PQ1 parenchyma feasibility run, for docs and shareable packages.

Usage: .venv/Scripts/python.exe scripts/parenchyma_summarise.py runs/PQ1_parenchyma_feasibility_<time>
Writes <run>/aggregate/: method_region_summary.csv, change_summary.csv, classification_summary.csv, removed_volume_summary.csv.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np

REGIONS = ("lung", "RUL", "RML", "RLL", "LUL", "LLL")


def rng(vals):
    v = [float(x) for x in vals if x not in ("", None)]
    if not v:
        return {"n": 0, "median": None, "min": None, "max": None}
    return {"n": len(v), "median": round(float(np.median(v)), 3), "min": round(min(v), 3), "max": round(max(v), 3)}


def w(path: Path, rows: list[dict]):
    with open(path, "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, list(rows[0].keys()))
        wr.writeheader()
        wr.writerows(rows)


def main() -> int:
    run = Path(sys.argv[1])
    out = run / "aggregate"
    out.mkdir(exist_ok=True)
    long = list(csv.DictReader(open(run / "results_long.csv", encoding="utf-8")))
    cmp_ = list(csv.DictReader(open(run / "laa950_comparison.csv", encoding="utf-8")))
    rows = []
    for m in "ABCD":
        for reg in REGIONS:
            sel = [r for r in long if r["method"] == m and r["region"] == reg]
            for metric in ("volume_ml", "laa950_pct", "lav950_ml", "perc15_hu", "mean_hu", "median_hu", "laa910_pct"):
                rows.append({"method": m, "region": reg, "metric": metric, **rng(r[metric] for r in sel)})
    w(out / "method_region_summary.csv", rows)
    rows = []
    for reg in REGIONS:
        sel = [r for r in cmp_ if r["region"] == reg]
        for d in ("d_B_minus_A", "d_C_minus_A", "d_D_minus_B", "d_D_minus_A", "d_C_minus_B",
                  "rel_B_vs_A_pct", "rel_C_vs_A_pct", "rel_D_vs_B_pct", "rel_D_vs_A_pct", "rel_C_vs_B_pct"):
            rows.append({"region": reg, "change": d, **rng(r.get(d) for r in sel)})
    w(out / "change_summary.csv", rows)
    lung = [r for r in cmp_ if r["region"] == "lung"]
    rows = [{"method": m, "above_research_criterion": sum(r[f"class_{m}"] == "above_research_criterion" for r in lung),
             "not_above": sum(r[f"class_{m}"] == "not_above_research_criterion" for r in lung),
             "not_measured": sum(r[f"class_{m}"] == "not_measured" for r in lung), "scans": len(lung)} for m in "ABCD"]
    rows.append({"method": "crossing between methods", "above_research_criterion": sum(r["crosses_criterion_between_methods"] == "True" for r in lung),
                 "not_above": "", "not_measured": "", "scans": len(lung)})
    lobes_above = {m: sum(float(r[f"laa950_{m}"]) > 15.0 for r in cmp_ if r["region"] != "lung") for m in "ABCD"}
    lobe_cross = sum(len({float(r[f"laa950_{m}"]) > 15.0 for m in "ABCD"}) > 1 for r in cmp_ if r["region"] != "lung")
    rows.append({"method": "lobes > 15 % (A/B/C/D) | lobes crossing", "above_research_criterion": "/".join(str(lobes_above[m]) for m in "ABCD"),
                 "not_above": "", "not_measured": f"crossing {lobe_cross}", "scans": sum(1 for r in cmp_ if r["region"] != "lung")})
    w(out / "classification_summary.csv", rows)
    rows = []
    for m in "ABCD":
        sel = [r for r in long if r["method"] == m and r["region"] == "lung"]
        pct = lambda k: [100.0 * float(r[k]) / float(r["segmented_volume_ml"]) for r in sel]
        for k in ("removed_ml", "erosion_ml", "airway_ml", "vessel_ml", "mediastinal_ml", "airway_vessel_overlap_ml"):
            rows.append({"method": m, "component": k, "unit": "mL", **rng(r[k] for r in sel)})
            rows.append({"method": m, "component": k, "unit": "% of segmented lung", **rng(pct(k))})
    w(out / "removed_volume_summary.csv", rows)
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
