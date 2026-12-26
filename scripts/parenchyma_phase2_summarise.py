"""Aggregate statistics of a PQ2 run (configs/parenchyma_phase2_v1.json 'statistics'); exploratory, descriptive.

Writes <run>/aggregate/ (shareable aggregates, no per-scan rows) and <run>/aggregate_local/ (per-scan tables by research code,
near-threshold scans; NOT for external sharing).
Usage: .venv/Scripts/python.exe scripts/parenchyma_phase2_summarise.py runs/PQ2_parenchyma_existing_masks_<time>
"""
from __future__ import annotations

import csv
import json
import sys
from itertools import combinations
from pathlib import Path

import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
REGIONS = ["lung", "RUL", "RML", "RLL", "LUL", "LLL"]
METHODS = ["A", "B", "C", "D"]
COMPARISONS = [("B", "A"), ("C", "A"), ("D", "A"), ("D", "B"), ("C", "B"), ("D", "C")]
SEED = 20261225
NBOOT = 10000


def q(v):
    v = np.asarray(v, float)
    return {"n": int(v.size), "median": r4(np.median(v)), "q1": r4(np.percentile(v, 25)), "q3": r4(np.percentile(v, 75)), "min": r4(v.min()), "max": r4(v.max())} if v.size else {"n": 0}


def r4(x):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), 4)


def paired(d, rng):
    d = np.asarray(d, float)
    out = q(d)
    n = d.size
    out.update(increase=int((d > 0).sum()), decrease=int((d < 0).sum()), no_change=int((d == 0).sum()))
    if n >= 2:
        m, se = d.mean(), d.std(ddof=1) / np.sqrt(n)
        t = stats.t.ppf(0.975, n - 1)
        out.update(mean=r4(m), mean_ci95_lo=r4(m - t * se), mean_ci95_hi=r4(m + t * se))
        bs = np.median(d[rng.integers(0, n, size=(NBOOT, n))], axis=1)
        out.update(median_ci95_lo=r4(np.percentile(bs, 2.5)), median_ci95_hi=r4(np.percentile(bs, 97.5)))
        nz = d[d != 0]
        out["wilcoxon_p_descriptive"] = r4(stats.wilcoxon(nz).pvalue) if nz.size >= 6 else None
    return out


def wcsv(p: Path, rows):
    if not rows:
        return
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(p, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, keys, restval="")
        w.writeheader(); w.writerows(rows)


def kappa(a, b):
    a, b = np.asarray(a), np.asarray(b)
    if len(set(a)) < 2 or len(set(b)) < 2:
        return None
    po = float((a == b).mean())
    pe = sum(float((a == c).mean()) * float((b == c).mean()) for c in set(a) | set(b))
    return r4((po - pe) / (1 - pe)) if pe < 1 else None


def main() -> int:
    run = Path(sys.argv[1])
    run = run if run.is_absolute() else ROOT / run
    cfg2 = json.loads((ROOT / "configs/parenchyma_phase2_v1.json").read_text(encoding="utf-8"))
    crit = json.loads((ROOT / "configs/parenchyma_feasibility_v1.json").read_text(encoding="utf-8"))["research_criterion"]
    thr = float(crit["value_pct"])
    cases = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((run / "cases").glob("PQ-*.json"))]
    agg, loc = run / "aggregate", run / "aggregate_local"
    agg.mkdir(exist_ok=True)
    loc.mkdir(exist_ok=True)
    rng = np.random.default_rng(SEED)
    laa = {m: {r: np.array([c["methods"][m][r]["laa_pct"]["-950"] for c in cases]) for r in REGIONS} for m in METHODS}

    # per-scan wide table (LOCAL)
    wide = []
    for c in cases:
        g = c["geometry"]
        row = {"code": c["code"], "phase1_code": c.get("phase1_code") or "", "kernel": c["meta"]["kernel_class"], "manufacturer": c["meta"]["manufacturer"],
               "z_spacing_mm": round(g["spacing_mm"][g["head_foot_axis"]], 3), "in_plane": g["shape"][0], "hu_min_lung": c["hu"]["min"],
               "pct_lung_at_min": c["hu"]["pct_at_min"], "floor_clipping_suspected": c["hu"]["floor_clipping_suspected"],
               "lung_ml": c["methods"]["A"]["lung"]["volume_ml"], "median_hu_A": c["methods"]["A"]["lung"]["median_hu"]}
        for m in METHODS:
            L = c["methods"][m]["lung"]
            row[f"laa950_{m}"] = L["laa_pct"]["-950"]
            row[f"measured_ml_{m}"] = L["volume_ml"]
            row[f"class_{m}"] = L["research_classification"]
        for a, b in COMPARISONS:
            row[f"d_{a}{b}"] = round(row[f"laa950_{a}"] - row[f"laa950_{b}"], 4)
        wide.append(row)
    wcsv(loc / "per_scan_whole_lung.csv", wide)

    # 1 method summary
    ms = []
    for m in METHODS:
        for r in REGIONS:
            v = [c["methods"][m][r] for c in cases]
            ms.append({"method": m, "region": r, **{f"laa950_{k}": x for k, x in q([x["laa_pct"]["-950"] for x in v]).items()},
                       **{f"measured_ml_{k}": x for k, x in q([x["volume_ml"] for x in v]).items() if k != "n"},
                       **{f"removed_pct_of_lung_{k}": x for k, x in q([100 * x["removed_ml"] / x["segmented_volume_ml"] for x in v]).items() if k != "n"},
                       **{f"mean_hu_{k}": x for k, x in q([x["mean_hu"] for x in v]).items() if k != "n"},
                       **{f"perc15_hu_{k}": x for k, x in q([x["perc15_hu"] for x in v]).items() if k != "n"}})
    wcsv(agg / "method_summary.csv", ms)

    # 2 paired differences
    pdiff = []
    for a, b in COMPARISONS:
        for r in REGIONS:
            d = laa[a][r] - laa[b][r]
            ref = laa[b][r]
            rel = 100.0 * d[ref > 0] / ref[ref > 0]
            pdiff.append({"comparison": f"{a}-{b}", "region": r, **{f"abs_{k}": v for k, v in paired(d, rng).items()},
                          "rel_n": int(rel.size), "rel_excluded_ref_zero": int((ref == 0).sum()),
                          **{f"rel_pct_{k}": v for k, v in q(rel).items() if k != "n"}})
    wcsv(agg / "paired_differences.csv", pdiff)

    # 3 component effects (named sets vs A)
    comp = []
    for name in cfg2["component_operations"]["named_sets"]:
        for r in REGIONS:
            v = [c["named_sets"][name][r] for c in cases]
            base = [c["named_sets"]["A_lung"][r]["laa950_pct"] for c in cases]
            d = [x["laa950_pct"] - y for x, y in zip(v, base)]
            rem_laa = [x["removed_laa950_pct"] for x in v if x["removed_laa950_pct"] is not None]
            comp.append({"set": name, "ops": "+".join(cfg2["component_operations"]["named_sets"][name]) or "-", "region": r,
                         **{f"d_laa950_vs_A_{k}": x for k, x in paired(d, rng).items()},
                         **{f"removed_ml_{k}": x for k, x in q([x["removed_ml"] for x in v]).items()},
                         **{f"removed_below950_ml_{k}": x for k, x in q([x["removed_below950_ml"] for x in v]).items() if k != "n"},
                         **{f"removed_tissue_laa950_pct_{k}": x for k, x in q(rem_laa).items()},
                         **{f"remaining_ml_{k}": x for k, x in q([x["ml"] for x in v]).items() if k != "n"}})
    wcsv(agg / "component_effects.csv", comp)

    # 4 Shapley
    sh = []
    for dec in ("A_to_D", "A_to_C", "B_to_D"):
        for r in REGIONS:
            tot = np.array([c["shapley"][r][dec]["total"] for c in cases])
            players = list(cases[0]["shapley"][r][dec]["values"])
            for p in players + ["TOTAL"]:
                v = tot if p == "TOTAL" else np.array([c["shapley"][r][dec]["values"][p] for c in cases])
                sh.append({"decomposition": dec, "region": r, "operation": p, **paired(v, rng),
                           "share_of_mean_total_pct": r4(100 * v.mean() / tot.mean()) if tot.mean() else None})
    wcsv(agg / "shapley_contributions.csv", sh)

    # 5 sequential paths
    seq = []
    for path in ("path_frozen_first", "path_parenchyma_first"):
        for r in REGIONS:
            steps = [s["step"] for s in cases[0]["sequential"][r][path]]
            for i, s in enumerate(steps):
                v = [c["sequential"][r][path][i]["change"] for c in cases]
                seq.append({"path": path, "region": r, "step": i + 1, "operation": s, **paired(v, rng)})
    wcsv(agg / "sequential_paths.csv", seq)

    # 6 classification
    cls = {m: [c["methods"][m]["lung"]["laa_pct"]["-950"] > thr if crit["operator"] == ">" else c["methods"][m]["lung"]["laa_pct"]["-950"] >= thr for c in cases] for m in METHODS}
    crow = [{"method": m, "n": len(cases), "above_research_criterion": int(sum(cls[m])), "not_above": int(len(cases) - sum(cls[m]))} for m in METHODS]
    for a, b in combinations(METHODS, 2):
        x, y = np.array(cls[a]), np.array(cls[b])
        crow.append({"method": f"{a} vs {b}", "n": len(cases), "both_above": int((x & y).sum()), "both_not_above": int((~x & ~y).sum()),
                     f"{a}_only_above": int((x & ~y).sum()), f"{b}_only_above": int((~x & y).sum()), "agreement_pct": r4(100 * float((x == y).mean())),
                     "kappa": kappa(x, y), "kappa_note": "not computed: one class only" if kappa(x, y) is None else ""})
    lobe_cls = []
    for r in REGIONS[1:]:
        for m in METHODS:
            lobe_cls.append({"region": r, "method": m, "above_15pct": int((laa[m][r] > thr).sum()), "n": len(cases)})
    for r in REGIONS[1:]:
        flips = int(sum(len({bool(laa[m][r][i] > thr) for m in METHODS}) > 1 for i in range(len(cases))))
        lobe_cls.append({"region": r, "method": "any change between methods", "above_15pct": flips, "n": len(cases)})
    wcsv(agg / "classification_agreement.csv", crow)
    wcsv(agg / "lobar_classification.csv", lobe_cls)

    # 7 near threshold (LOCAL: codes + values), counts shareable
    lo, hi = 13.0, 17.0
    near = [w for w in wide if any(lo <= w[f"laa950_{m}"] <= hi for m in METHODS)]
    wcsv(loc / "near_threshold_scans.csv", near)
    near_lobes = [{"code": c["code"], "region": r, **{m: c["methods"][m][r]["laa_pct"]["-950"] for m in METHODS}}
                  for c in cases for r in REGIONS[1:] if any(lo <= c["methods"][m][r]["laa_pct"]["-950"] <= hi for m in METHODS)]
    wcsv(loc / "near_threshold_lobes.csv", near_lobes)

    # 8 projection
    b, d = laa["B"]["lung"], laa["D"]["lung"]
    rel = (d[b > 0] - b[b > 0]) / b[b > 0]
    rel1 = (d[b >= 1] - b[b >= 1]) / b[b >= 1]
    proj = {"kind": "arithmetic projection from observed relative change D vs B; NOT an observation",
            "rel_change_D_vs_B_all_b_gt0": {"n": int(rel.size), "min_pct": r4(100 * rel.min()), "median_pct": r4(100 * np.median(rel)), "max_pct": r4(100 * rel.max())},
            "rel_change_D_vs_B_b_ge_1pct": {"n": int(rel1.size), "min_pct": r4(100 * rel1.min()) if rel1.size else None, "median_pct": r4(100 * np.median(rel1)) if rel1.size else None,
                                            "max_pct": r4(100 * rel1.max()) if rel1.size else None},
            "spearman_rel_change_vs_B": r4(stats.spearmanr(b[b > 0], rel).statistic) if rel.size > 3 else None,
            "B_band_that_would_cross_15_under_D_b_ge_1": [r4(thr / (1 + rel1.max())), r4(thr / (1 + rel1.min()))] if rel1.size else None,
            "abs_change_D_minus_B_max_points": r4((d - b).max()), "B_band_by_max_abs_change": [r4(thr - (d - b).max()), thr],
            "scans_with_B_in_band": int(((b > thr - (d - b).max()) & (b <= thr)).sum())}
    # 9 subgroups
    sg = []
    groups = {"kernel": lambda w: w["kernel"], "z_spacing": lambda w: "<=1.0 mm" if w["z_spacing_mm"] <= 1.0 else ">1.0 mm",
              "manufacturer": lambda w: w["manufacturer"] or "unknown", "in_plane_matrix": lambda w: str(w["in_plane"])}
    for gname, f in groups.items():
        vals = {}
        for w in wide:
            vals.setdefault(f(w), []).append(w)
        for k, ws in sorted(vals.items(), key=lambda kv: str(kv[0])):
            row = {"variable": gname, "group": k, "n": len(ws)}
            if len(ws) >= 5:
                for cmpn in ("d_DB", "d_CA"):
                    row.update({f"{cmpn}_{kk}": vv for kk, vv in q([w[cmpn] for w in ws]).items() if kk != "n"})
                row.update({f"laa950_B_{kk}": vv for kk, vv in q([w["laa950_B"] for w in ws]).items() if kk != "n"})
            else:
                row["note"] = "n < 5: not summarised"
            sg.append(row)
    wcsv(agg / "subgroups.csv", sg)

    # 10 QC summary
    qc = []
    for k in ("airway_lumen", "airway_wall", "pulmonary_arteries", "pulmonary_veins", "trachea", "aorta", "heart"):
        v = [c["segmentation_qc"]["structures"][k] for c in cases]
        row = {"structure": k, **{f"inside_lung_ml_{kk}": vv for kk, vv in q([x["inside_lung_ml"] for x in v]).items()},
               **{f"inside_lung_pct_{kk}": vv for kk, vv in q([x["inside_lung_pct_of_lung"] for x in v]).items() if kk != "n"}}
        if "median_hu_inside_lung" in v[0]:
            row.update({f"median_hu_{kk}": vv for kk, vv in q([x["median_hu_inside_lung"] for x in v if "median_hu_inside_lung" in x]).items() if kk != "n"})
            row.update({f"pct_below950_{kk}": vv for kk, vv in q([x["pct_inside_lung_below_950"] for x in v if "pct_inside_lung_below_950" in x]).items() if kk != "n"})
            row.update({f"components26_{kk}": vv for kk, vv in q([x["components_26"] for x in v]).items() if kk != "n"})
        qc.append(row)
    dres = [c["segmentation_qc"]["dense_residual_above_minus500_pct_of_parenchyma_C"] for c in cases]
    qc.append({"structure": "dense residual > -500 HU in method C parenchyma (% of parenchyma; description only)", **{f"value_{k}": v for k, v in q(dres).items()}})
    ov = [sum(c["segmentation_qc"]["pairwise_overlap_inside_lung_ml"].values()) for c in cases]
    qc.append({"structure": "airway-vessel mask overlap inside lung (mL, all pairs)", **{f"value_{k}": v for k, v in q(ov).items()}})
    clip = [c["hu"]["pct_at_min"] for c in cases if c["hu"]["floor_clipping_suspected"]]
    qc.append({"structure": "HU floor clipping suspected (scans; % of lung voxels at the minimum)", "value_n": len(clip), **{f"value_{k}": v for k, v in q(clip).items() if k != "n"}})
    qc.append({"structure": "method B identical to frozen densitometry.measure (scans)", "value_n": sum(c["frozen_method_b_identical"] for c in cases)})
    wcsv(agg / "segmentation_qc_summary.csv", qc)

    summary = {"run": run.name, "n_measured": len(cases), "near_threshold_band_pct": [lo, hi], "near_threshold_scans": len(near),
               "near_threshold_lobes": len(near_lobes), "whole_lung_above_15": {m: int(sum(cls[m])) for m in METHODS}, "projection": proj,
               "kernel_counts": {k: sum(1 for w in wide if w["kernel"] == k) for k in {w["kernel"] for w in wide}},
               "manufacturer_counts": {k: sum(1 for w in wide if w["manufacturer"] == k) for k in {w["manufacturer"] for w in wide}},
               "z_spacing_counts": {k: sum(1 for w in wide if (w["z_spacing_mm"] <= 1.0) == (k == "<=1.0 mm")) for k in ("<=1.0 mm", ">1.0 mm")},
               "in_plane_counts": {str(k): sum(1 for w in wide if w["in_plane"] == k) for k in {w["in_plane"] for w in wide}},
               "laa950_B_whole_lung": q(laa["B"]["lung"]), "bootstrap": {"seed": SEED, "resamples": NBOOT}}
    (agg / "summary.json").write_text(json.dumps(summary, indent=1, default=str), encoding="utf-8")
    print(json.dumps(summary, indent=1, default=str)[:3000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
