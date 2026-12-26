"""Compare the project DICOM loader and QCT engine with the independent reference (scripts/dicom_reference_reader.py).

Run the reference first. Expected outcomes and pass rules: configs/dicom_validation_v1.json (frozen before download).
Usage: .venv/Scripts/python.exe scripts/dicom_validation_compare.py --data <datasets>/idc_dicom_validation --run runs/DV1_... --name pass1 [--only V14]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
FOLDERS = {"V01+V02": 2, "V03+V04+V05": 3, "V06+V07+V08": 2}


def outcome(fn):
    try:
        return "loaded", None, fn()
    except Exception as e:                                                       # noqa: BLE001  (the type is reported)
        return "refused", f"{type(e).__name__}: {e}", None


def check_numbers(d: dict, ref: dict) -> dict:
    """QCT engine on synthetic masks against the reference arithmetic."""
    from dicom_reference_reader import masks
    from lung_ct.qct import engine as E
    cfg, out = E.load_config(ROOT / "configs/qct_engine_v1.json"), {}
    h = cfg["histogram"]
    for name, m in masks(d["hu"].shape).items():
        m = m & ~d["padding_mask"]
        zi = np.minimum(np.arange(m.shape[2]) * 5 // m.shape[2], 4)               # five slabs stand in for the five lobes
        lobes = {}
        for i, x in enumerate(E.LOBES):
            lobes[x] = m.copy()
            lobes[x][:, :, zi != i] = False
        r = E.measure(d["hu"], d["affine_ras"], lobes, {}, cfg)
        g = ref["densitometry"][name]["valid"]
        if r["status"] == "measured":
            a, vml, his, path = r["methods"]["A"]["regions"]["lung"], r["geometry"]["voxel_ml"], None, "engine"
            his = (r["methods"]["A"].get("histograms") or {}).get("lung")
        else:                                                                     # e.g. HU below the engine's allowed range
            v = d["hu"][m]
            vml = abs(float(np.linalg.det(np.asarray(d["affine_ras"])[:3, :3]))) / 1000
            a, his, path = E._stats(v, vml, cfg), None, f"engine refused the scan ({r['reason']}); its statistics function was called directly"
        if his is None:
            his = E._hist(d["hu"][m], cfg)
        cum = np.array(g["cumulative_from_minus_1100"])
        at = lambda hu: int(cum[int(hu) + 1100])                                  # noqa: E731  number of values below hu
        e = np.arange(h["lo_hu"], h["hi_hu"] + 1, h["width_hu"])
        out[name] = {"path": path, "voxels": g["n"], "at_minus_950": g["eq"], "laa_strict": g["laa_lt"], "laa_inclusive": g["laa_le"], "perc15": g["perc15"],
                     "volume_ml": g["volume_ml"], "padding_removed": ref["densitometry"][name]["padding_in_mask"],
                     "count_ok": a["voxels"] == g["n"], "strict_ok": a["n_below"]["-950"] == g["lt"], "inclusive_ok": a["n_at_or_below_primary"] == g["le"],
                     "volume_ok": abs(a["voxels"] * vml / g["volume_ml"] - 1) < 1e-6, "volume_rel_diff": abs(a["voxels"] * vml / g["volume_ml"] - 1),
                     "lav_ok": abs(a["lav_ml"]["-950"] - g["lav_lt_ml"]) <= 0.005001, "laa_ok": abs(a["laa_pct"]["-950"] - g["laa_lt"]) <= 0.000501,
                     "laa_inclusive_ok": abs(a["laa_le_primary_pct"] - g["laa_le"]) <= 0.000501, "perc15_ok": abs(a["perc15_hu"] - g["perc15"]) <= 0.005001,
                     "histogram_ok": his["counts"] == [at(y) - at(x) for x, y in zip(e, e[1:])] and his["below_lo"] == at(h["lo_hu"])
                     and his["at_or_above_hi"] == g["n"] - at(h["hi_hu"])}
    return out


def one(job):
    label, data, refj, numbers = job
    from lung_ct.ingest import dicom_series as L
    data = Path(data)
    st, why, d = outcome(lambda: L.load(data / label))
    r = {"label": label, "outcome": st, "reason": why}
    if d is None:
        return r
    ref = refj[label]
    r["report"] = {k: d["report"].get(k) for k in ("slices", "shape", "spacing_mm", "padding", "warnings", "hu_min_non_padding", "hu_max", "rescale_slopes",
                                                   "rescale_intercepts", "pixel_representation", "bits_stored", "instance_number_order", "hu_dtype")}
    if not ref["volume"]:
        return r | {"compared": False}
    hu = np.load(data / "_reference" / f"{label}_hu.npy")
    pad = np.unpackbits(np.load(data / "_reference" / f"{label}_pad.npy"), count=hu.size).astype(bool).reshape(hu.shape)
    ours, opad = d["hu"], d["padding_mask"]
    same = ours.shape == hu.shape
    diff = np.abs(ours[~pad].astype(np.float64) - hu[~pad]) if same else np.array([np.inf])
    A, C = np.asarray(d["affine_ras"]), []
    for k, p in ref["corners_lps"].items():
        ijk = [int(c) * (n - 1) for c, n in zip(k, ours.shape)]
        C.append(float(np.linalg.norm((A @ [*ijk, 1])[:3] * [-1, -1, 1] - p)))
    ds = np.abs(np.array(d["report"]["spacing_mm"]) - ref["spacing_mm"])
    r["compare"] = {"shape_ok": same, "voxels": int(hu.size), "padding_voxels_reference": int(pad.sum()), "padding_ok": bool(same and np.array_equal(pad, opad)),
                    "hu_different": int((diff > 0).sum()), "hu_max_difference": float(diff.max()), "padding_set_to_air": bool((ours[opad] == -1024).all()),
                    "slice_order_ok": bool(same and all(np.array_equal(ours[:, :, k][~pad[:, :, k]], hu[:, :, k][~pad[:, :, k]]) for k in range(hu.shape[2]))),
                    "spacing_diff_mm": ds.tolist(), "spacing_ok": bool((ds[:2] <= 1e-3).all() and ds[2] <= 1e-2), "corner_max_mm": max(C), "corners_ok": max(C) < 0.01}
    if numbers:
        r["numbers"] = check_numbers(d, ref)
    return r


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--name", default="pass1")
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--workers", type=int, default=5)
    a = ap.parse_args()
    from importlib.metadata import distributions
    ref = json.loads((a.run / "reference/reference.json").read_text(encoding="utf-8"))
    cfg = json.loads((ROOT / "configs/dicom_validation_v1.json").read_text(encoding="utf-8"))
    exp = {s["label"]: s for s in cfg["series"]}
    lab = a.only or sorted(exp, key=lambda x: -exp[x]["bytes"])
    with ProcessPoolExecutor(a.workers) as ex:
        res = list(ex.map(one, [(x, str(a.data), {x: ref[x]}, True) for x in lab]))
    folders = {}
    if not a.only:
        from lung_ct.ingest import dicom_series as L
        for f, n in FOLDERS.items():                                              # mixed folders: list candidates, choose none
            fs, sk = [], 0
            for x in f.split("+"):
                c = L.candidates(a.data / x)
                fs += c["series"]
                sk += len(c["skipped"])
            folders[f] = {"candidates": len(fs), "expected": n, "skipped_files": sk, "ok": len(fs) == n}
    for r in sorted(res, key=lambda r: r["label"]):
        e = exp[r["label"]]["expected"]
        r["expected"], r["expected_reason"] = e, exp[r["label"]]["expected_reason"]
        r["as_expected"] = (r["outcome"] == "loaded") == (e == "load")
    out = {"versions": {d.metadata["Name"].lower(): d.version for d in distributions() if d.metadata["Name"].lower() in
                        ("pydicom", "simpleitk", "numpy", "python-gdcm")},
           "loader_sha256": hashlib.sha256((ROOT / "src/lung_ct/ingest/dicom_series.py").read_bytes()).hexdigest(), "folders": folders,
           "series": {r["label"]: r for r in sorted(res, key=lambda r: r["label"])}}
    (a.run / f"compare_{a.name}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    for k, r in out["series"].items():
        c, n = r.get("compare"), r.get("numbers", {})
        bad = [x for x, v in (c or {}).items() if x.endswith("_ok") and not v] + [f"{m}:{x}" for m, q in n.items() for x, v in q.items() if x.endswith("_ok") and not v]
        print(k, r["outcome"], "as expected" if r["as_expected"] else "NOT AS EXPECTED", "|", r["reason"] or "", "|", c and (c["hu_different"], c["hu_max_difference"], c["corner_max_mm"]), "failed:", bad)
    print(folders, out["versions"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
