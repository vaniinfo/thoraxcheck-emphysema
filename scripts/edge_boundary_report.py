"""Frozen acceptance criteria and summary tables of the synthetic lung-edge experiment (configs/edge_experiment_v1.json).
Usage: .venv/Scripts/python.exe scripts/edge_boundary_report.py --run runs/EB1_...   -> <run>/report.json (synthetic data only)"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
TEXT = ("scenario", "kernel", "noise", "arm")
EDGE_LOW, CONTAM = ("paraseptal", "bulla", "paraseptal_contamination", "all"), ("contamination", "paraseptal_contamination", "all")


def read(p):
    return [{k: (v if k in TEXT else float(v)) for k, v in r.items()} for r in csv.DictReader(open(p, encoding="utf-8"))]


def pct(rows, a, b):
    d = sum(r[b] for r in rows)
    return 100 * sum(r[a] for r in rows) / d if d else None


def summary(q, sel):
    c, e, s = ([r for r in q if r["scenario"] in x] for x in (CONTAM, EDGE_LOW, ("scar",)))
    b, t = ([r[f"laa_le"] - r[k] for r in q] for k in ("laa_le_region", "laa_true"))
    bl = [r["laa_lt"] - r["laa_lt_region"] for r in q]
    return {**sel, "images": len(q), "nonlung_removed_pct": pct(c, "nonlung_removed_ml", "nonlung_in_mask_ml"), "nonlung_residual_ml": float(np.mean([r["nonlung_residual_ml"] for r in c])),
            "lung_removed_ml": float(np.mean([r["lung_removed_ml"] for r in q])), "edge_low_lost_pct": pct(e, "low_removed_ml", "low_planted_ml"), "scar_kept_pct": 100 - pct(s, "scar_removed_ml", "scar_planted_ml"),
            "volume_error_pct": float(np.mean([100 * (r["volume_ml"] / r["lung_true_ml"] - 1) for r in q])),
            "low_volume_error_ml": float(np.mean([r["lav_le_ml"] - r["low_planted_ml"] for r in q])),
            "bias_region": {"mean": float(np.mean(b)), "min": min(b), "max": max(b), "strict_mean": float(np.mean(bl))}, "bias_truth": {"mean": float(np.mean(t)), "min": min(t), "max": max(t)},
            "dense_bias": {"mean": float(np.mean([r["dense_bias_le"] for r in q])), "min": min(r["dense_bias_le"] for r in q), "max": max(r["dense_bias_le"] for r in q)}}


def acceptance(R, lim=1.5):
    T = [r for r in R if r["slice_mm"] <= lim]
    A = lambda arm, **k: [r for r in T if r["arm"] == arm and all((r[x] in v) if isinstance(v, tuple) else r[x] == v for x, v in k.items())]  # noqa: E731
    cells = [(z, k) for z in sorted({r["slice_mm"] for r in T}) for k in ("smooth", "sharp")]
    m = lambda q, f: float(np.mean([r[f] for r in q]))  # noqa: E731
    a1 = [{"slice_mm": z, "kernel": k, "scenario": s, "E3_ml": m(A("E3", slice_mm=z, kernel=k, scenario=s), "low_removed_ml"), "E1_ml": m(A("E1", slice_mm=z, kernel=k, scenario=s), "low_removed_ml")} for z, k in cells for s in EDGE_LOW]
    a2 = [{"slice_mm": z, "kernel": k, "scenario": s, "E3_ml": m(A("E3", slice_mm=z, kernel=k, scenario=s), "nonlung_removed_ml"), "E1_ml": m(A("E1", slice_mm=z, kernel=k, scenario=s), "nonlung_removed_ml")} for z, k in cells for s in CONTAM]
    big = lambda arm, f: max(A(arm), key=lambda r: abs(f(r)))  # noqa: E731
    fb, fd = (lambda r: r["laa_le"] - r["laa_le_region"]), (lambda r: r["dense_bias_le"])
    w = lambda r, f: {"value": f(r), **{k: r[k] for k in ("seed", "scenario", "slice_mm", "kernel", "noise")}}  # noqa: E731
    b3, b1, d3 = big("E3", fb), big("E1", fb), big("E3", fd)
    scar = [100 - 100 * r["scar_removed_ml"] / r["scar_planted_ml"] for r in A("E3", scenario="scar")]
    return {"A1": {"pass": all(x["E3_ml"] < x["E1_ml"] for x in a1), "cells": len(a1), "failed_cells": [x for x in a1 if not x["E3_ml"] < x["E1_ml"]]},
            "A2": {"pass": all(x["E3_ml"] >= x["E1_ml"] for x in a2), "cells": len(a2), "failed_cells": [x for x in a2 if x["E3_ml"] < x["E1_ml"]]},
            "A3": {"pass": abs(fb(b3)) <= 0.5 and abs(fb(b3)) <= abs(fb(b1)), "E3": w(b3, fb), "E1": w(b1, fb)},
            "A4": {"pass": abs(fd(d3)) <= 0.2, "E3": w(d3, fd), "images_above_limit": sum(abs(fd(r)) > 0.2 for r in A("E3")), "of": len(A("E3"))},
            "A5": {"pass": min(scar) >= 80, "min_kept_pct": min(scar), "mean_kept_pct": float(np.mean(scar))}}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run", type=Path, required=True)
    a = ap.parse_args()
    R = read(a.run / "evaluation_rows.csv")
    arms = sorted({r["arm"] for r in R})
    out = {"rows": len(R), "acceptance": acceptance(R)}
    out["E3_accepted"] = all(v["pass"] for v in out["acceptance"].values())
    out["by_arm_slices_to_1.5"] = [summary([r for r in R if r["arm"] == x and r["slice_mm"] <= 1.5], {"arm": x}) for x in arms]
    out["by_arm_slice"] = [summary([r for r in R if r["arm"] == x and r["slice_mm"] == z], {"arm": x, "slice_mm": z}) for x in arms for z in sorted({r["slice_mm"] for r in R})]
    out["by_arm_kernel"] = [summary([r for r in R if r["arm"] == x and r["kernel"] == k and r["slice_mm"] <= 1.5], {"arm": x, "kernel": k}) for x in arms for k in ("smooth", "sharp")]
    out["by_arm_scenario"] = []
    for x in arms:
        for s in sorted({r["scenario"] for r in R}):
            q = [r for r in R if r["arm"] == x and r["scenario"] == s and r["slice_mm"] <= 1.5]
            b = [r["laa_le"] - r["laa_le_region"] for r in q]
            out["by_arm_scenario"].append({"arm": x, "scenario": s, "nonlung_residual_ml": float(np.mean([r["nonlung_residual_ml"] for r in q])), "lung_removed_ml": float(np.mean([r["lung_removed_ml"] for r in q])),
                                           "low_lost_pct": pct(q, "low_removed_ml", "low_planted_ml"), "bias_mean": float(np.mean(b)), "bias_min": min(b), "bias_max": max(b),
                                           "dense_bias_mean": float(np.mean([r["dense_bias_le"] for r in q])), "laa_true": float(np.mean([r["laa_true"] for r in q]))})
    spread = {}
    for x in arms:                                                                    # same object, kernel, noise: range of the bias over slices
        g = {}
        for r in R:
            if r["arm"] == x:
                g.setdefault((r["seed"], r["scenario"], r["kernel"], r["noise"]), []).append(r["laa_le"] - r["laa_le_region"])
        s = [max(v) - min(v) for v in g.values()]
        spread[x] = {"median": float(np.median(s)), "max": max(s)}
    out["bias_range_over_slices"] = spread
    k = [r["laa_le_region"] for kk in ("sharp",) for r in R if r["arm"] == "E0" and r["kernel"] == kk and r["scenario"] == "clean"]
    out["clean_lung_exact_region_LAA"] = {"sharp_max": max(k), "smooth_max": max(r["laa_le_region"] for r in R if r["arm"] == "E0" and r["kernel"] == "smooth" and r["scenario"] == "clean")}
    (a.run / "report.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    f = lambda v: "-" if v is None else f"{v:.2f}"  # noqa: E731
    print(json.dumps({k: {q: w for q, w in v.items() if q != "failed_cells"} | ({"n_failed": len(v["failed_cells"]), "first": v["failed_cells"][:3]} if "failed_cells" in v else {}) for k, v in out["acceptance"].items()}, indent=0))
    print("E3 accepted:", out["E3_accepted"], out["bias_range_over_slices"], out["clean_lung_exact_region_LAA"])
    for t in ("by_arm_slices_to_1.5", "by_arm_slice", "by_arm_kernel"):
        for r in out[t]:
            print(r["arm"], r.get("slice_mm", ""), r.get("kernel", ""), *[f"{n}={f(r[n])}" for n in ("nonlung_removed_pct", "nonlung_residual_ml", "lung_removed_ml", "edge_low_lost_pct", "scar_kept_pct", "volume_error_pct", "low_volume_error_ml")],
                  "bias", *[f(r["bias_region"][n]) for n in ("mean", "min", "max", "strict_mean")], "truth", *[f(r["bias_truth"][n]) for n in ("mean", "min", "max")], "dense", *[f(r["dense_bias"][n]) for n in ("mean", "min", "max")])
    for r in out["by_arm_scenario"]:
        if r["arm"] in ("E0", "E1", "E2_1.0", "E3"):
            print(r["arm"], r["scenario"], *[f"{n}={f(v)}" for n, v in r.items() if n not in ("arm", "scenario")])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
