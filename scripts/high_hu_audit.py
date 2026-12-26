"""HA1: descriptive audit of the 21 scans refused by P04 for HU above 4095 (configs/high_hu_audit_v1.json, docs/parenchyma/82).
Position, clustering and records only. No density result, no change of eligibility. Values per scan stay local.

Usage: .venv/Scripts/python.exe scripts/high_hu_audit.py --out runs/HA1_<name> [--workers 7]"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import multiprocessing as mp
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
CONFIG = ROOT / "configs/high_hu_audit_v1.json"
FROZEN = ("configs/high_hu_audit_v1.json", "configs/high_hu_qc_design_v1.json", "scripts/high_hu_audit.py", "src/lung_ct/prospective/high_hu_qc.py")


def position_class(loc: dict, band: str = "5") -> str:
    return "inside" if loc["inside"] else "boundary" if loc["within_mm"][band] else "outside"


def concentration_class(sizes) -> str:
    s = sorted(sizes, reverse=True)
    return "one main cluster" if s[0] >= 0.9 * sum(s) else "few clusters" if len(s) <= 10 else "many clusters"


def number(x):
    s = str(x or "").strip().strip("[]").split(",")[0].strip().strip("'")
    try:
        return float(s)
    except ValueError:
        return None


def provenance(slope, inter, rtype) -> str:
    """'confirmed' needs Bits Stored and the sign from the image header, which these files do not have."""
    return "unknown" if slope is None or inter is None else "partial"


def one(job: dict) -> dict:
    import nibabel as nib
    from scipy import ndimage

    from lung_ct.parenchyma.hu import nifti_native_hu, voxel_geometry
    from lung_ct.prospective import high_hu_qc as Q
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    t0, o = time.time(), {"case": job["case"]}
    try:
        p, rec, m = Path(job["ct"]), job["record"], job["meta"]
        o["checksum_ok"] = hashlib.sha256(p.read_bytes()).hexdigest() == rec.get("sha256")
        img = nib.load(str(p))
        o["int16_unscaled"] = bool(img.get_data_dtype() == np.int16 and img.header.get_slope_inter()[0] in (None, 1.0) and img.header.get_slope_inter()[1] in (None, 0.0))
        hu = nifti_native_hu(img)
        o["finite"], mn, mx = bool(np.isfinite(hu).all()), float(hu.min()), float(hu.max())
        o["range_as_recorded"] = [mn, mx] == [float(round(x)) for x in rec.get("intensity_range") or []]
        o["padding_replaced"] = "padding_replaced" in rec
        s, i = number(m.get("RescaleSlope")), number(m.get("RescaleIntercept"))
        o["manufacturer"], o["scaling"], o["unit_recorded"] = (m.get("Manufacturer") or "").strip().upper().split(" ")[0], [s, i], (m.get("RescaleType") or "").strip()
        o["provenance"] = provenance(s, i, o["unit_recorded"])
        top12 = None if s is None or i is None else 4095 * s + i
        o["fits_12_bit"], o["at_limit"] = None if top12 is None else mx <= top12, mx in (top12, 32767.0)
        try:
            sp = voxel_geometry(img.affine)["spacing_mm"]
            lung = np.zeros(hu.shape, bool)
            for f in job["masks"]:
                k = nib.load(f)
                if k.shape != img.shape or not np.allclose(k.affine, img.affine, atol=1e-3):
                    raise ValueError("mask not on the CT grid")
                a = np.asanyarray(k.dataobj) > 0
                if not a.any():
                    raise ValueError("empty lobe mask")
                lung |= a
        except Exception as e:  # reported as indeterminate
            return {**o, "position": "indeterminate", "reason": f"{type(e).__name__}: {str(e)[:100]}", "seconds": round(time.time() - t0, 1)}
        b = cfg["bands_mm"]
        loc = Q.locate(hu, lung, sp, (b["primary"], b["also"]))
        lab, n = ndimage.label(hu > cfg["high_hu_above"], structure=np.ones((3, 3, 3)))
        sizes = np.bincount(lab.ravel())[1:].tolist()
        z = int(np.argmax([abs(img.affine[2, j]) for j in range(3)]))
        o.update(location=loc, position=position_class(loc), clusters=n, concentration=concentration_class(sizes), voxel_ml=float(np.prod(sp)) / 1000,
                 slices_with_high_share=float((lab > 0).any(axis=tuple(j for j in range(3) if j != z)).mean()))
        r = Q.assess(hu, img.affine, lung, {"source": "metadata_table", "slope": s, "intercept": i})
        o.update(outcome=r["outcome"], codes=r["codes"])
    except Exception as e:  # reported, never dropped
        o.update(position="indeterminate", reason=f"{type(e).__name__}: {str(e)[:100]}")
    o["seconds"] = round(time.time() - t0, 1)
    return o


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=7)
    a = ap.parse_args()
    out = a.out if a.out.is_absolute() else ROOT / a.out
    g = lambda *x: subprocess.run(["git", *x], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()  # noqa: E731
    if g("status", "--porcelain", "--", *FROZEN):
        raise SystemExit("design or code is not committed")
    import borderline_feasibility as F
    from _paths import CTRATE_DATASETS
    from build_parenchyma_viewer import ctrate_meta
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    p04 = json.loads(F.CONFIG.read_text(encoding="utf-8"))
    refused = [r["case"] for r in json.loads((ROOT / cfg["scans"]["from"]).read_text(encoding="utf-8")) if r["status"] == "failed" and str(r["reason"]).startswith("InvalidHU: HU range")]
    if len(refused) != 21:
        raise SystemExit(f"expected 21 refused scans, found {len(refused)}")
    el, _ = F.frame(p04)                                              # the exclusion gate, again
    order = np.random.default_rng(p04["order"]["seed"]).permutation(len(el))[:p04["cap"]]
    allowed = {el[i]["case"] for i in order}
    base = Path(CTRATE_DATASETS) / "calib400"
    recs = {}
    with open(base / "fetch_records.jsonl", encoding="utf-8") as f:
        for ln in f:
            r = json.loads(ln)
            if r["case_id"] in refused:
                recs[r["case_id"]] = {k: r["ct"].get(k) for k in ("sha256", "intensity_range", "source_folder") if k in r["ct"]} | ({"padding_replaced": True} if "padding_replaced" in r["ct"] else {})
    lobes = json.loads((ROOT / "configs/parenchyma_feasibility_v1.json").read_text(encoding="utf-8"))["lobes"]
    jobs, skipped = [], Counter()
    for c in refused:
        if c not in allowed:
            skipped["not passed by the exclusion gate"] += 1
        elif c not in recs:
            skipped["no conversion record"] += 1
        else:
            seg = base / "derived" / c
            seg = seg if (seg / "total").exists() else seg / "segmentation"
            m = ctrate_meta(c)
            jobs.append({"case": c, "ct": str(base / "volumes" / f"{c}.nii.gz"), "record": recs[c], "masks": [str(seg / f"{r}.nii.gz") for r in lobes.values()],
                         "meta": {k: m.get(k) for k in ("Manufacturer", "RescaleSlope", "RescaleIntercept", "RescaleType")}})
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    with mp.get_context("spawn").Pool(a.workers) as pl:
        res = pl.map(one, jobs, chunksize=1)
    (out / "per_scan_local.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    c = lambda k: dict(Counter(str(r.get(k)) for r in res))  # noqa: E731
    ok = [r for r in res if "location" in r]
    med = lambda f: float(np.median([f(r) for r in ok])) if ok else None  # noqa: E731
    agg = {"config_id": cfg["config_id"], "git_commit": g("rev-parse", "HEAD"), "refused_in_p04": len(refused), "audited": len(res), "skipped": dict(skipped),
           **{k: c(k) for k in ("position", "concentration", "provenance", "manufacturer", "scaling", "unit_recorded", "fits_12_bit", "at_limit", "checksum_ok", "int16_unscaled", "finite", "range_as_recorded", "padding_replaced", "outcome")},
           "position_by_concentration": dict(Counter(f"{r['position']} | {r['concentration']}" for r in ok)),
           "within_20_mm_or_inside": sum(bool(r["location"]["inside"] or r["location"]["within_mm"]["20"]) for r in ok), "codes": dict(Counter(k for r in ok for k in r["codes"])),
           "median": {"high_voxels": med(lambda r: r["location"]["high"]), "high_ml": med(lambda r: r["location"]["high"] * r["voxel_ml"]), "share_of_volume_pct": med(lambda r: 100 * r["location"]["fraction_of_volume"]),
                      "clusters": med(lambda r: r["clusters"]), "share_of_slices_pct": med(lambda r: 100 * r["slices_with_high_share"])},
           "wall_s": round(time.time() - t0), "problems": dict(Counter(r["reason"] for r in res if "reason" in r))}
    (out / "aggregate.json").write_text(json.dumps(agg, indent=1), encoding="utf-8")
    print(json.dumps(agg, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
