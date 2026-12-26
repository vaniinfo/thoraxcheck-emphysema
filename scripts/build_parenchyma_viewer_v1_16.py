"""Build viewer page type v1.16 (docs/parenchyma/62, 65). The frozen v1.15 builder is called unchanged: it reads the CT and the saved masks,
repeats every check against the measurement run and hands over the page data. This script then adds both counting rules, the
versioned research criterion and the acquisition check, and writes the v1.16 page. No segmentation, no model, nothing sent.

Usage: .venv/Scripts/python.exe scripts/build_parenchyma_viewer_v1_16.py --run runs/PQ2_... --codes PQ-05 --out runs/PV16_..."""
from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
import build_parenchyma_viewer as B  # noqa: E402  (frozen v1.15 builder)
import parenchyma_viewer_assets_v1_16 as A16  # noqa: E402
from lung_ct.parenchyma import components as C  # noqa: E402
from lung_ct.parenchyma import methods as M  # noqa: E402
from lung_ct.qct import criterion as K  # noqa: E402

CRITERION = ROOT / "configs/research_criterion_v1.json"
METHOD_SHORT = {"A": "nothing left out", "B": "one-voxel edge layer and airway lumen left out", "C": "segmented airways and vessels left out",
                "D": "edge layer, segmented airways and vessels left out"}


def add_v116(data: dict, hu: np.ndarray, lab: np.ndarray, rec: dict, crit: dict) -> dict:
    """Both counting rules from the page's own voxels; the strict values must stay the v1.15 values."""
    lobe, code = (lab >> 7).astype(np.uint8), (lab & 127).astype(np.uint8)
    vml, T = float(rec["voxel_ml"]), crit["voxel_hu"]
    for m, ops in C.METHOD_SETS.items():
        keep = (lobe > 0) & ((code & C.mask_of(ops)) == 0)
        v, ids = hu[keep], lobe[keep]
        n, lt, le = (np.bincount(ids[s], minlength=6) for s in (slice(None), v < T, v <= T))
        for r, row in data["measurements"][m].items():
            j = [M.LOBES.index(x) + 1 for x in B.REGION_LOBES[r]]
            N, a, b = int(n[j].sum()), int(lt[j].sum()), int(le[j].sum())
            if (N, a) != (row["voxels"], row["n_below_950"]) or (N and round(100.0 * b / N, 3) != row["laa950_le"]):
                raise RuntimeError(f"{m} {r}: counts differ from the v1.15 page data")
            row["n_le_950"], row["lav950_le_ml"] = b, round(b * vml, 2)
    meta = rec.get("meta") or {}
    data["suitability"] = K.suitability(crit, meta.get("kernel_class"), float(data["spacing_mm"][2]), None, meta.get("slice_thickness_mm"))
    data["criterion"] = {k: crit[k] for k in ("id", "metric", "voxel_hu", "voxel_rule", "scan_rule", "value_pct", "applies_to", "reference_method", "status", "source")}
    data["criterion_sha256"] = K.criterion_sha256(crit)
    data["method_short"] = METHOD_SHORT
    drop = {"laa950_le", "lav950_ml"}                      # shown through the counting-rule fields of the page
    data["export_fields"] = [f for f in data["export_fields"] if f[0] not in drop]
    data["build"] = str(data.get("build", "")).replace("v1.15", A16.VERSION)
    return data


def build(run: Path, code: str, case: str, mode: str, out: Path, crit: dict) -> dict:
    rec = json.loads((run / "cases" / f"{code}.json").read_text(encoding="utf-8"))
    original = B.page_html

    def page_html(code_, mode_, data, ct_b64, ct_meta, lab_b64, lab_meta, ver):
        nx, ny, nz = data["dims"]
        hu, lab = (B.decode(base64.b64decode(b), mt, (nz, ny, nx)) for b, mt in ((ct_b64, ct_meta), (lab_b64, lab_meta)))
        add_v116(data, hu, lab, rec, crit)
        h = original(code_, mode_, data, "@@CT@@", ct_meta, "@@LAB@@", lab_meta, "v1.15")
        S = B.ASSETS["v1.15"]
        h = A16.apply(h, [(S.JS, A16.JS), (S.CSS, A16.CSS), *A16.PAGE_CHANGES])
        return A16.apply(h, [("@@CT@@", ct_b64), ("@@LAB@@", lab_b64)])
    B.page_html = page_html
    try:
        info = B.build_one(run, code, case, mode, "lung", 20.0, "auto", out, "v1.15")
    finally:
        B.page_html = original
    info["page_version"] = A16.VERSION
    return info


def write_manifest(out: Path, run: Path) -> None:
    pages = [json.loads(q.read_text(encoding="utf-8")) for q in sorted(out.glob("*.build.json"))]
    (out / "build_manifest.json").write_text(json.dumps({"page_type": B.PAGE_TYPE, "format_version": A16.VERSION, "run": str(run.relative_to(ROOT)),
                                                         "note": "local candidate pages; not sent; no scan id in any page", "pages": pages}, indent=1), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--codes", nargs="+", required=True)
    ap.add_argument("--mode", choices=["clinical", "qc"], default="clinical")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    run, out = (p if p.is_absolute() else ROOT / p for p in (a.run, a.out))
    out.mkdir(parents=True, exist_ok=True)
    crit = K.load_criterion(CRITERION)
    ids = {r["code"]: r["case"] for r in csv.DictReader(open(run / "_study_team_only/reconciliation_with_ids.csv", encoding="utf-8"))}
    h = lambda p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest()  # noqa: E731
    for code in a.codes:
        info = build(run, code, ids[code], a.mode, out, crit)
        info.update(built_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"), criterion_id=crit["id"], criterion_sha256=K.criterion_sha256(crit),
                    status="candidate; human QA and physician reading of the texts pending; not sent",
                    code_sha256={p: h(p) for p in ("scripts/parenchyma_viewer_assets_v1_16.py", "scripts/build_parenchyma_viewer_v1_16.py", "scripts/build_parenchyma_viewer.py",
                                                   "scripts/parenchyma_viewer_assets_v1_15.py", "src/lung_ct/qct/criterion.py", "configs/research_criterion_v1.json")})
        (out / f"{code}_{a.mode}.build.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
        print(f"{info['file']}: {info['bytes'] / 1e6:.1f} MB, {info['build_s']} s", flush=True)
    write_manifest(out, run)
    return 0


if __name__ == "__main__":
    sys.exit(main())
