"""Apply the frozen visual QA plan (configs/parenchyma_visual_qa_v1.json) to the PQ2 register (Phase 3 section 5).

Extends the EXISTING register <run>/qa/visual_qa_register.csv in place: keeps every column and value, adds the QA level,
the Level 2 reasons, the v1.12 QC page and the Level 1 items. Refuses to run if any row is no longer PENDING (a person has
started reviewing). An exact copy of the register before the change is kept as visual_qa_register_before_phase3.csv.
Addendum scans are appended with --addendum-run (their own QC pages). Review fields are never filled by this script.

Usage: .venv/Scripts/python.exe scripts/parenchyma_visual_qa_plan.py --pages runs/PV4_.../qc [--addendum-run runs/PQ3A_... --addendum-pages ...]
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG = ROOT / "configs/parenchyma_visual_qa_v1.json"
PENDING = "PENDING - not inspected"


def facts(run: Path) -> dict:
    auto = {r["code"]: r for r in csv.DictReader(open(run / "qa/automated_qa.csv", encoding="utf-8"))}
    out = {}
    for p in sorted((run / "cases").glob("PQ-*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        c = d["code"]
        lobes = ("RUL", "RML", "RLL", "LUL", "LLL")
        cross = [lo for lo in lobes if len({d["methods"][m][lo]["laa_pct"]["-950"] > 15 for m in "ABCD"}) > 1]
        st = d["segmentation_qc"]["structures"]
        a = auto.get(c, {})
        out[c] = {"laa_b": d["methods"]["B"]["lung"]["laa_pct"]["-950"], "kernel": (d["meta"].get("kernel_class") or ""),
                  "z_mm": max(d["geometry"]["spacing_mm"][i] for i in [int(d["geometry"]["head_foot_axis"])]),
                  "vessel_pct": st["pulmonary_arteries"]["inside_lung_pct_of_lung"] + st["pulmonary_veins"]["inside_lung_pct_of_lung"],
                  "vessel_below950": max(float(a.get("artery_pct_below950") or 0), float(a.get("vein_pct_below950") or 0)),
                  "dense_residual": float(a.get("dense_residual_pct_C") or 0), "crossing_lobes": cross,
                  "n_flags": len([f for f in (a.get("automated_flags") or "").split(";") if f.strip()])}
    return out


def select(f: dict, cfg: dict) -> tuple[dict, list]:
    codes = sorted(f)
    key = lambda fn, rev=False: sorted(codes, key=lambda c: ((-fn(c)) if rev else fn(c), c))
    asc = key(lambda c: f[c]["laa_b"])
    picks = {
        "R1_lobar_crossing": [c for c in codes if f[c]["crossing_lobes"]],
        "R2_laa_high": key(lambda c: f[c]["laa_b"], True)[:1],
        "R2_laa_median": [asc[math.ceil(len(asc) / 2) - 1]],
        "R2_laa_low": asc[:1],
        "R3_soft_kernel": [c for c in key(lambda c: f[c]["laa_b"], True) if f[c]["kernel"].startswith("soft")][:1],
        "R3_thick_spacing": key(lambda c: f[c]["z_mm"], True)[:1],
        "R4_vessel_high": key(lambda c: f[c]["vessel_pct"], True)[:1],
        "R4_vessel_low": key(lambda c: f[c]["vessel_pct"])[:1],
        "R5_possible_over_segmentation": key(lambda c: f[c]["vessel_below950"], True)[:1],
        "R6_possible_under_segmentation": key(lambda c: f[c]["dense_residual"], True)[:1],
    }
    order = [r["id"] for r in cfg["level2"]["rules_in_priority_order"]]
    chosen: dict[str, list[str]] = {}
    for rid in order:
        for c in picks[rid]:
            chosen.setdefault(c, []).append(rid)
    lo, hi = cfg["level2"]["target_size"]
    if len(chosen) < lo:
        for c in sorted(codes, key=lambda c: (-f[c]["n_flags"], c)):
            if len(chosen) >= lo:
                break
            chosen.setdefault(c, ["fill_automated_flags"])
    if len(chosen) > hi:
        ranked = sorted(chosen, key=lambda c: min(order.index(r) for r in chosen[c] if r in order))
        chosen = {c: chosen[c] for c in ranked[:hi]}
    trace = [{"rule": rid, "scans": picks[rid]} for rid in order]
    return chosen, trace


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="runs/PQ2_parenchyma_existing_masks_20261225_074000")
    ap.add_argument("--pages", required=True)
    ap.add_argument("--addendum-codes", nargs="*", default=[])
    ap.add_argument("--addendum-pages", default=None)
    a = ap.parse_args()
    cfg = json.loads(CFG.read_text(encoding="utf-8"))
    run = ROOT / a.run
    reg_p = run / "qa/visual_qa_register.csv"
    rows = list(csv.DictReader(open(reg_p, encoding="utf-8")))
    started = [r["code"] for r in rows if r["visual_qa_status"] != PENDING]
    if started:
        raise SystemExit(f"refused: rows already reviewed or changed ({started}); the register is not rewritten")
    backup = run / "qa/visual_qa_register_before_phase3.csv"
    if not backup.exists():
        shutil.copyfile(reg_p, backup)
    f = facts(run)
    chosen, trace = select(f, cfg)
    l1 = list(cfg["level1"]["items"])
    old_cols = list(rows[0].keys())
    new_cols = old_cols if "qa_level" in old_cols else old_cols[:2] + ["qa_level", "level2_reasons", "qc_page_v112"] + old_cols[2:5] + l1 + old_cols[5:]
    pages = Path(a.pages)
    for r in rows:
        r["qa_level"] = "1+2" if r["code"] in chosen else "1"
        r["level2_reasons"] = "; ".join(chosen.get(r["code"], []))
        r["qc_page_v112"] = str(pages / f"{r['code']}_qc.html")
        for k in l1:
            r.setdefault(k, "")
    have = {r["code"] for r in rows}
    for c in a.addendum_codes:
        if c in have:
            continue
        r = {k: "" for k in new_cols}
        r.update(code=c, qa_level="1 (addendum)", visual_qa_status=PENDING,
                 qc_page_v112=str(Path(a.addendum_pages) / f"{c}_qc.html") if a.addendum_pages else "", qc_page="")
        rows.append(r)
    with open(reg_p, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, new_cols)
        w.writeheader()
        w.writerows(rows)
    plan = {"config": str(CFG.relative_to(ROOT)), "level1_scans": len(rows), "level2_scans": len(chosen),
            "level2": {c: chosen[c] for c in sorted(chosen)}, "rule_trace": trace,
            "selection_facts": {c: f[c] for c in sorted(chosen)},
            "register": str(reg_p.relative_to(ROOT)), "backup_before_phase3": str(backup.relative_to(ROOT)),
            "all_rows_pending": all(r["visual_qa_status"] == PENDING for r in rows)}
    (run / "qa/visual_qa_plan_phase3.json").write_text(json.dumps(plan, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in plan.items() if k != "selection_facts"}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
