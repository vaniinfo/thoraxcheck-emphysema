"""Apply the frozen demonstration selection rule (configs/parenchyma_demo_selection_v1.json) to the PQ2 scans.

Prints and writes the selection with the facts used. CT-RATE metadata (CTDIvol) is looked up through the study-team-only
code table; no dataset id is written outside _study_team_only/. Nothing is built or sent here.
Usage: .venv/Scripts/python.exe scripts/parenchyma_demo_selection.py --out <folder>
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
CFG = ROOT / "configs/parenchyma_demo_selection_v1.json"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    from emphysema_quant import ctrate_tables
    cfg = json.loads(CFG.read_text(encoding="utf-8"))
    run = ROOT / cfg["source_run"]
    ids = {r["code"]: r["case"] for r in csv.DictReader(open(run / "_study_team_only/reconciliation_with_ids.csv", encoding="utf-8"))}
    auto = {r["code"]: r for r in csv.DictReader(open(run / "qa/automated_qa.csv", encoding="utf-8"))}
    meta, _ = ctrate_tables()
    facts, why_not = {}, {}
    for p in sorted((run / "cases").glob("PQ-*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        c = d["code"]
        hf = d["geometry"]["spacing_mm"][int(d["geometry"]["head_foot_axis"])]
        try:
            ctdi = float(meta.get(ids[c], {}).get("CTDIvol"))
        except (TypeError, ValueError):
            ctdi = None
        f = {"kernel": d["meta"].get("kernel_class"), "head_foot_mm": hf, "ctdivol_mgy": ctdi,
             "flags": auto[c]["automated_flags"], "laa_b": d["methods"]["B"]["lung"]["laa_pct"]["-950"],
             "d_minus_b": round(d["methods"]["D"]["lung"]["laa_pct"]["-950"] - d["methods"]["B"]["lung"]["laa_pct"]["-950"], 3)}
        reasons = []
        if f["flags"].strip() != "none":
            reasons.append("automated QA flag")
        if hf > 1.5:
            reasons.append("head-foot spacing > 1.5 mm")
        if ctdi is None or ctdi < 3:
            reasons.append("CTDIvol < 3 mGy or missing")
        facts[c] = f
        if reasons:
            why_not[c] = reasons
    elig = sorted(c for c in facts if c not in why_not)
    soft = [c for c in elig if (facts[c]["kernel"] or "").startswith("soft")]
    if not soft:
        raise SystemExit("no technically eligible soft-kernel scan: rule not relaxed; report to the lead")
    chosen = {}
    a_ = sorted(soft, key=lambda c: (-facts[c]["laa_b"], c))[0]
    chosen[a_] = "DEMO-A"
    b_ = [c for c in sorted(elig, key=lambda c: (-facts[c]["d_minus_b"], c)) if c not in chosen]
    if b_:
        chosen[b_[0]] = "DEMO-B"
    rest = sorted([c for c in soft], key=lambda c: (facts[c]["laa_b"], c))
    med = rest[math.ceil(len(rest) / 2) - 1]
    if med in chosen:
        cand = [c for c in rest if c not in chosen]
        med = min(cand, key=lambda c: (abs(rest.index(c) - (math.ceil(len(rest) / 2) - 1)), c)) if cand else None
    if med:
        chosen[med] = "DEMO-C"
    out = {"config": str(CFG.relative_to(ROOT)), "technically_eligible": elig, "eligible_soft_kernel": soft,
           "not_eligible": why_not, "selection": {v: k for k, v in chosen.items()},
           "facts_of_selected": {c: {k: v for k, v in facts[c].items() if k != "laa_b"} for c in chosen},
           "note": "LAA-950 values are used only to order candidates; they are in the run files, not repeated here."}
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "demo_selection.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("technically_eligible", "eligible_soft_kernel", "selection", "facts_of_selected")}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
