"""Frozen 5 % criterion analysis (docs/parenchyma/55, configs/criterion_5pct_analysis_v1.json). Development data only.

Reads ONLY saved integer count tables (code x lobe) and per-scan JSON of the 33-scan run and the 5-scan addendum. No CT, no mask,
no segmentation. The two groups are never pooled. Every decision uses integer counts, never a rounded percentage.

Usage: .venv/Scripts/python.exe scripts/criterion_5pct_analysis.py            -> runs/K5_criterion_5pct_<time>/
  local/      per-scan values (research codes; never committed)
  aggregate/  aggregate values without scan codes
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from itertools import permutations
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from lung_ct.parenchyma import components as C  # noqa: E402

CONFIG = ROOT / "configs/criterion_5pct_analysis_v1.json"
CONFIG_SHA256 = "3ec2f0e3a1246bc909272b4de0184913be697553d6caa898b2936e80342b6c0b"
LOBES = ("RUL", "RML", "RLL", "LUL", "LLL")
REGIONS = {"whole": LOBES, "right": ("RUL", "RML", "RLL"), "left": ("LUL", "LLL"), "upper": ("RUL", "LUL"), "lower": ("RLL", "LLL"),
           **{x: (x,) for x in LOBES}}
METHODS = "ABCD"
PAIRS = ("B-A", "C-A", "D-A", "D-B", "D-C")
GROUPS = {"edge": ("E",), "airway_lumen": ("L", "R"), "airway_wall": ("W",), "vessels": ("Ar", "V"), "mediastinal": ("M",)}


def meets(n_low: int, n_total: int, operator: str, value_pct: int) -> bool:
    """100 * n_low / n_total compared with value_pct, in integers (exact on the line)."""
    if n_total <= 0:
        raise ValueError("no measured voxels")
    a, b = 100 * int(n_low), int(value_pct) * int(n_total)
    return {">=": a >= b, ">": a > b}[operator]


def region_counts(table: dict, method: str, region: str) -> dict:
    ops = C.METHOD_SETS[method]
    t = [C.totals(table, ops, LOBES.index(x)) for x in REGIONS[region]]
    n, lt, le = (sum(x[f] for x in t) for f in ("n", "below950", "le950"))
    return {"n": n, "lt": lt, "le": le, "eq": le - lt}


def shapley_groups(table: dict, field: str, groups=None) -> dict:
    """Mean change of LAA (points) over all orders, method A -> D, whole lung, per cause. Adds up to D - A."""
    g = groups or GROUPS
    memo = {}

    def val(names):
        k = frozenset(names)
        if k not in memo:
            t = C.totals(table, tuple(o for x in k for o in g[x]))
            memo[k] = 100.0 * t[field] / t["n"]
        return memo[k]
    out, perms = dict.fromkeys(g, 0.0), list(permutations(g))
    for p in perms:
        for i, x in enumerate(p):
            out[x] += val(p[:i + 1]) - val(p[:i])
    return {k: v / len(perms) for k, v in out.items()}


def summary(x, rng_seed: int = 20261226, n_boot: int = 10000) -> dict:
    a = np.asarray([v for v in x if v is not None], float)
    if not len(a):
        return {"n": 0, "missing": len(x)}
    b = np.median(a[np.random.default_rng(rng_seed).integers(0, len(a), (n_boot, len(a)))], axis=1)
    return {"n": len(a), "missing": len(x) - len(a), "median": float(np.median(a)), "q1": float(np.percentile(a, 25)), "q3": float(np.percentile(a, 75)),
            "min": float(a.min()), "max": float(a.max()), "median_ci95": [float(v) for v in np.percentile(b, [2.5, 97.5])],
            "up": int((a > 0).sum()), "down": int((a < 0).sum()), "same": int((a == 0).sum())}


def read_scan(js: Path, npz: Path) -> dict:
    d = json.loads(js.read_text(encoding="utf-8"))
    with np.load(npz) as z:
        table = {k: z[k] for k in z.files}
    for f in ("n", "below950", "le950"):
        if not np.issubdtype(table[f].dtype, np.integer):
            raise SystemExit(f"STOP {d['code']}: {f} is not an integer count")
    if not ((table["below950"] <= table["le950"]).all() and (table["le950"] <= table["n"]).all()):
        raise SystemExit(f"STOP {d['code']}: impossible counts")
    s = {"code": d["code"], "kernel": d["meta"]["kernel_class"], "voxel_ml": d["voxel_ml"], "m": {}, "exact": 0}
    for m in METHODS:
        for r in LOBES + ("lung",):                       # stop rule: the counts must reproduce the published values
            c, o = region_counts(table, m, "whole" if r == "lung" else r), d["methods"][m][r]
            le = round(100.0 * c["le"] / c["n"], 3)
            if (c["n"], c["lt"]) != (o["voxels"], o["n_below_950"]) or abs(le - o["laa950_le_pct"]) > 1e-9:
                raise SystemExit(f"STOP {d['code']} {m} {r}: saved counts do not reproduce the published value")
            s["exact"] += 1
        s["m"][m] = {}
        for r in REGIONS:
            c = region_counts(table, m, r)
            key = "lung" if r == "whole" else r
            c.update(laa_lt=100.0 * c["lt"] / c["n"], laa_le=100.0 * c["le"] / c["n"], lav_lt_ml=c["lt"] * d["voxel_ml"],
                     lav_le_ml=c["le"] * d["voxel_ml"], volume_ml=c["n"] * d["voxel_ml"],
                     perc15=d["methods"][m][key]["perc15_hu"] if key in d["methods"][m] else None)
            s["m"][m][r] = c
    s["shapley"] = {f: shapley_groups(table, f) for f in ("below950", "le950")}
    return s


def analyse(scans: list[dict], cfg: dict) -> tuple[dict, dict]:
    defs = cfg["secondary_outputs"]["criterion_definitions"]
    lo, hi = cfg["secondary_outputs"]["near_band_pct"]
    fld = {k: ("le" if "<=" in v["voxel"] else "lt") for k, v in defs.items()}
    W = lambda s, m: s["m"][m]["whole"]                                                          # noqa: E731
    met = {k: {m: [meets(W(s, m)[fld[k]], W(s, m)["n"], v["operator"], v["value_pct"]) for s in scans] for m in METHODS} for k, v in defs.items()}
    agg = {"scans": len(scans), "kernel": {k: sum(s["kernel"] == k for s in scans) for k in sorted({s["kernel"] for s in scans})}}
    agg["continuous"] = {r: {m: {f: summary([s["m"][m][r][f] for s in scans]) for f in
                                 ("laa_lt", "laa_le", "lav_lt_ml", "lav_le_ml", "volume_ml", "perc15", "eq")} for m in METHODS} for r in REGIONS}
    agg["inclusive_minus_strict"] = {r: {m: summary([100.0 * s["m"][m][r]["eq"] / s["m"][m][r]["n"] for s in scans]) for m in METHODS} for r in REGIONS}
    agg["paired"] = {r: {p: {f: summary([(None if s["m"][p[0]][r][f] is None else s["m"][p[0]][r][f] - s["m"][p[2]][r][f]) for s in scans])
                             for f in ("laa_lt", "laa_le", "volume_ml", "perc15")} for p in PAIRS} for r in REGIONS}
    agg["criterion"] = {k: {m: {"meets": sum(v), "of": len(v)} for m, v in d.items()} for k, d in met.items()}
    agg["crossing_between_methods"] = {k: {p: {"up": sum(b and not a for a, b in zip(d[p[2]], d[p[0]])), "down": sum(a and not b for a, b in zip(d[p[2]], d[p[0]]))}
                                           for p in PAIRS} for k, d in met.items()}
    five = [k for k in defs if defs[k]["value_pct"] == 5]
    agg["crossing_between_definitions"] = {f"{b} vs {a}": {m: sum(x != y for x, y in zip(met[a][m], met[b][m])) for m in METHODS}
                                           for i, a in enumerate(five) for b in five[i + 1:]}
    agg["near_band"] = {"band_pct": [lo, hi], **{m: {f: sum(lo <= W(s, m)[f"laa_{f}"] <= hi for s in scans) for f in ("lt", "le")} for m in METHODS}}
    agg["distance_to_5"] = {m: {"nearest_points": min(abs(W(s, m)["laa_le"] - 5) for s in scans),
                                "highest_below_5": max([W(s, m)["laa_le"] for s in scans if W(s, m)["laa_le"] < 5], default=None),
                                "lowest_at_or_above_5": min([W(s, m)["laa_le"] for s in scans if W(s, m)["laa_le"] >= 5], default=None)} for m in METHODS}
    agg["causes_A_to_D"] = {f: {g: summary([s["shapley"][f][g] for s in scans]) for g in GROUPS} for f in ("below950", "le950")}
    agg["by_kernel"] = {k: {"n": sum(s["kernel"] == k for s in scans),
                            "laa_le": {m: summary([W(s, m)["laa_le"] for s in scans if s["kernel"] == k]) for m in METHODS},
                            "K1": {m: sum(x for x, s in zip(met["K1_source"][m], scans) if s["kernel"] == k) for m in METHODS}} for k in agg["kernel"]}
    local = {s["code"]: {"kernel": s["kernel"], "whole": {m: {**W(s, m), "margin_to_5_le": W(s, m)["laa_le"] - 5, "margin_to_5_lt": W(s, m)["laa_lt"] - 5,
                                                              **{k: met[k][m][i] for k in defs}} for m in METHODS},
                         "regions": {m: s["m"][m] for m in METHODS}, "causes_A_to_D": s["shapley"]} for i, s in enumerate(scans)}
    return agg, local


def main() -> int:
    raw = CONFIG.read_bytes()
    if hashlib.sha256(raw).hexdigest() != CONFIG_SHA256:
        raise SystemExit("STOP: the frozen configuration has changed")
    cfg = json.loads(raw)
    out = ROOT / "runs" / f"K5_criterion_5pct_{datetime.now():%Y%m%d_%H%M%S}"
    man = {"config_sha256": CONFIG_SHA256, "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "numpy": np.__version__,
           "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "ct_or_masks_read": False, "groups": {}}
    res = {}
    for g in ("main", "addendum"):
        run, need = ROOT / cfg["data"][g]["run"], cfg["data"][g]["scans"]
        js = sorted((run / "cases").glob("*.json"))
        if len(js) != need:
            raise SystemExit(f"STOP: {g} has {len(js)} scans, expected {need}")
        scans = [read_scan(j, j.with_name(j.stem + "_code_table.npz")) for j in js]
        res[g] = analyse(scans, cfg)
        man["groups"][g] = {"scans": len(scans), "values_reproduced_exactly": sum(s["exact"] for s in scans), "missing_scans": 0}
    (out / "aggregate").mkdir(parents=True)
    (out / "local").mkdir()
    for g, (a, l) in res.items():
        (out / "aggregate" / f"{g}.json").write_text(json.dumps(a, indent=1), encoding="utf-8")
        (out / "local" / f"{g}_per_scan.json").write_text(json.dumps(l, indent=1), encoding="utf-8")
    (out / "run_manifest.json").write_text(json.dumps(man, indent=1), encoding="utf-8")
    print(out.name, json.dumps(man["groups"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
