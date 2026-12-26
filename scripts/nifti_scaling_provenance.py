"""NS1: what does a NIfTI file record about scaling, and what does NiBabel apply? (configs/nifti_scaling_recheck_v1.json, docs/parenchyma/86)

NiBabel clears scl_slope / scl_inter in the header of a loaded image; the applied values are only in img.dataobj. The first audit (HA1) read the
cleared header, so its check could not fail. This helper reads the header bytes of the file and the array proxy. It never reads voxels and says
nothing about the original DICOM encoding.

Usage: .venv/Scripts/python.exe scripts/nifti_scaling_provenance.py --out runs/NS1_<name>      (the 21 scans of HA1, header only)"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import subprocess
import sys
from collections import Counter
from pathlib import Path

import nibabel as nib
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
CONFIG = ROOT / "configs/nifti_scaling_recheck_v1.json"
FROZEN = ("configs/nifti_scaling_recheck_v1.json", "scripts/nifti_scaling_provenance.py")
IDENTITY, NONIDENTITY, UNKNOWN = "identity_confirmed", "nonidentity", "unknown"


def file_scaling(path) -> tuple[float, float]:
    """scl_slope and scl_inter exactly as written in the file (header bytes only)."""
    p = Path(path)
    with (gzip.open(p) if p.suffix == ".gz" else open(p, "rb")) as f:
        h = nib.Nifti1Header.from_fileobj(f, check=False)
    return float(h["scl_slope"]), float(h["scl_inter"])


def classify(recorded: tuple | None, applied: tuple | None) -> str:
    """identity_confirmed: the file records 1 and 0, and NiBabel applies 1 and 0. nonidentity: anything else that is recorded and applied alike.
    unknown: nothing usable recorded (0 or not a number; NiBabel then applies no scaling), no array proxy, or the two disagree."""
    if recorded is None or applied is None or None in applied:
        return UNKNOWN
    if not all(map(math.isfinite, (*recorded, *applied))) or recorded[0] == 0:
        return UNKNOWN
    if tuple(map(float, recorded)) != tuple(map(float, applied)):
        return UNKNOWN
    return IDENTITY if tuple(recorded) == (1.0, 0.0) else NONIDENTITY


def provenance(img, path=None) -> dict:
    """img: an image from nib.load, or one made in memory (then nothing about a file is known). No voxel is read."""
    d = img.dataobj
    applied = (float(d.slope), float(d.inter)) if nib.is_proxy(d) and hasattr(d, "slope") else None
    recorded = file_scaling(path) if path is not None and applied is not None else None
    return {"dtype": str(img.get_data_dtype()), "recorded": recorded, "applied": applied, "class": classify(recorded, applied), "old_check": img.header.get_slope_inter()}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    out = a.out if a.out.is_absolute() else ROOT / a.out
    g = lambda *x: subprocess.run(["git", *x], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()  # noqa: E731
    if g("status", "--porcelain", "--", *FROZEN):
        raise SystemExit("design or code is not committed")
    import borderline_feasibility as F
    from _paths import CTRATE_DATASETS
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    p04 = json.loads(F.CONFIG.read_text(encoding="utf-8"))
    cases = [r["case"] for r in json.loads((ROOT / cfg["scans"]["from"]).read_text(encoding="utf-8"))]
    refused = {r["case"] for r in json.loads((ROOT / cfg["scans"]["must_equal_refused_in"]).read_text(encoding="utf-8")) if r["status"] == "failed" and str(r["reason"]).startswith("InvalidHU: HU range")}
    if len(cases) != 21 or set(cases) != refused:
        raise SystemExit("the 21 scans cannot be verified; nothing was opened")
    el, _ = F.frame(p04)                                              # the exclusion gate, again
    order = np.random.default_rng(p04["order"]["seed"]).permutation(len(el))[:p04["cap"]]
    allowed = {el[i]["case"] for i in order}
    if not set(cases) <= allowed:
        raise SystemExit("a scan does not pass the exclusion gate; nothing was opened")
    base = Path(CTRATE_DATASETS) / "calib400"
    rec = {}
    with open(base / "fetch_records.jsonl", encoding="utf-8") as f:
        for ln in f:
            r = json.loads(ln)
            if r["case_id"] in refused:
                rec[r["case_id"]] = {"shape": r["ct"].get("shape"), "rescale_applied": "rescale_applied" in r["ct"]}
    res = []
    for c in cases:
        p = base / "volumes" / f"{c}.nii.gz"
        try:
            img = nib.load(str(p))
            q = provenance(img, p)
            res.append({"case": c, **q, "in_memory": bool(img.in_memory), "shape_as_recorded": list(img.shape) == list(rec[c]["shape"] or []), "rescale_applied_at_conversion": rec[c]["rescale_applied"]})
        except Exception as e:  # reported, never dropped
            res.append({"case": c, "class": UNKNOWN, "reason": f"{type(e).__name__}: {str(e)[:100]}"})
    out.mkdir(parents=True, exist_ok=True)
    (out / "per_scan_local.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    n = lambda k: dict(Counter(str(r.get(k)) for r in res))  # noqa: E731
    agg = {"config_id": cfg["config_id"], "git_commit": g("rev-parse", "HEAD"), "scans": len(res), "class": n("class"), "dtype": n("dtype"), "recorded_in_file": n("recorded"), "applied_by_nibabel": n("applied"),
           "old_check_saw": n("old_check"), "shape_as_recorded": n("shape_as_recorded"), "rescale_applied_at_conversion": n("rescale_applied_at_conversion"), "voxels_loaded": n("in_memory"), "problems": n("reason") if any("reason" in r for r in res) else {}}
    (out / "aggregate.json").write_text(json.dumps(agg, indent=1), encoding="utf-8")
    print(json.dumps(agg, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
