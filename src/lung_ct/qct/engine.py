"""lung_ct QCT engine: densitometry of whole lung and lobes for measurement methods A-D on the native CT grid.

Separately versioned (ENGINE_VERSION). It re-implements the Phase 2 definitions (scripts/parenchyma_phase2.py with
src/lung_ct/parenchyma/methods.py) so that version 1.0.0 with configs/qct_engine_v1.json reproduces the 33 Phase 2
measurements; it does not import or change the frozen emphysema code (src/lung_ct/emphysema/densitometry.py).

Definitions (all configurable in the versioned config, defaults = Phase 2):
  lobe index   five lobe masks; a voxel in two lobes goes to the first lobe in LOBES order (overlap count reported)
  lung         union of the five lobes
  erosion      scipy binary erosion of the lung, `iterations` steps with face (6-) connectivity; voxels on the array
               border count as outside (border_value 0). One step removes one voxel layer: spacing_x, spacing_y and
               spacing_z mm along the three axes, so the removed depth is anisotropic on thick-slice scans
  dilated lumen   binary dilation of the airway lumen, same structuring element
  methods      A lung; B erode + remove dilated lumen (frozen Phase 1 definition); C lung minus excluded structures;
               D B minus excluded structures. Excluded structures are separate masks (lumen, wall, arteries, veins,
               trachea, aorta, heart) combined by union, so a voxel in two masks is removed once
  attribution  every removed voxel is attributed once, in config order (default erosion -> airway -> vessel ->
               mediastinal); raw (any) airway and vessel removal and their overlap are reported too
  LAA          strict HU < threshold on native HU (integer or fractional, never cast or rounded); also <= -950
  histogram    half-open bins [e_i, e_i+1) from lo to hi; below lo and >= hi counted separately; counts add up to n
  states       measured | not_measurable (region or method; reason given) | failed (whole scan; reason given)

Output is deterministic: no timestamps or paths inside the result; JSON keys sorted; result_sha256 over the result.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import platform
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

ENGINE_NAME = "lung_ct QCT engine"
ENGINE_VERSION = "1.0.0"
LOBES = ("RUL", "RML", "RLL", "LUL", "LLL")
REGIONS = LOBES + ("lung",)
STRUCTURES = ("airway_lumen", "airway_wall", "pulmonary_arteries", "pulmonary_veins", "trachea", "aorta", "heart")
GROUP_OF = {"airway_lumen": "airway", "airway_wall": "airway", "pulmonary_arteries": "vessel", "pulmonary_veins": "vessel",
            "trachea": "mediastinal", "aorta": "mediastinal", "heart": "mediastinal"}
ATTRIBUTION = ("erosion", "airway", "vessel", "mediastinal")
STATUS = ("measured", "not_measurable", "failed")


class EngineFailure(Exception):
    """The whole scan cannot be measured (status 'failed'); the reason is reported, never dropped."""


# ------------------------------------------------------------------ config
def load_config(path) -> dict:
    cfg = json.loads(Path(path).read_text(encoding="utf-8"))
    validate_config(cfg)
    return cfg


def config_sha256(cfg: dict) -> str:
    return hashlib.sha256(json.dumps(cfg, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def validate_config(cfg: dict) -> None:
    need = ("engine_version", "thresholds_hu", "primary_threshold_hu", "histogram", "lung_erosion", "airway_dilation",
            "methods", "attribution_order", "hu_range", "geometry", "min_region_voxels")
    miss = [k for k in need if k not in cfg]
    if miss:
        raise ValueError(f"config misses {miss}")
    if cfg["engine_version"] != ENGINE_VERSION:
        raise ValueError(f"config is for engine {cfg['engine_version']}, this is engine {ENGINE_VERSION}")
    if cfg["primary_threshold_hu"] not in cfg["thresholds_hu"]:
        raise ValueError("primary threshold must be one of thresholds_hu")
    h = cfg["histogram"]
    if not (h["lo_hu"] < h["hi_hu"] and h["width_hu"] > 0 and (h["hi_hu"] - h["lo_hu"]) % h["width_hu"] == 0):
        raise ValueError("histogram lo/hi/width do not give whole bins")
    for k in ("lung_erosion", "airway_dilation"):
        if int(cfg[k]["iterations"]) < 0 or int(cfg[k]["connectivity"]) not in (1, 2, 3):
            raise ValueError(f"{k}: iterations >= 0 and connectivity 1..3 required")
    if sorted(cfg["attribution_order"]) != sorted(ATTRIBUTION):
        raise ValueError(f"attribution_order must be a permutation of {ATTRIBUTION}")
    for m, d in cfg["methods"].items():
        bad = [s for s in d["exclude"] if s not in STRUCTURES]
        if bad or not isinstance(d["erode"], bool) or not isinstance(d["remove_dilated_lumen"], bool):
            raise ValueError(f"method {m}: bad definition ({bad})")


# ------------------------------------------------------------------ geometry
def spacing_from_affine(affine, atol: float) -> list[float]:
    A = np.asarray(affine, float)[:3, :3]
    sp = np.sqrt((A ** 2).sum(axis=0))
    if np.any(sp <= 0) or not np.all(np.isfinite(sp)):
        raise EngineFailure(f"geometry: non-positive voxel spacing {sp.tolist()}")
    U = A / sp
    if not np.allclose(U.T @ U, np.eye(3), atol=atol):
        raise EngineFailure("geometry: sheared (non-orthogonal) voxel axes")
    if not np.allclose(np.abs(U), np.round(np.abs(U)), atol=atol):
        raise EngineFailure("geometry: oblique voxel axes (not aligned with the patient axes); not supported")
    return [float(s) for s in sp]


def orientation_codes(affine) -> str:
    """Axis codes in RAS+ terms (e.g. 'LPS'), from the affine; laterality is never inferred from the array index."""
    A = np.asarray(affine, float)[:3, :3]
    out = ""
    for j in range(3):
        i = int(np.argmax(np.abs(A[:, j])))
        out += ("R", "A", "S")[i] if A[i, j] > 0 else ("L", "P", "I")[i]
    return out


def voxel_ml(spacing_mm) -> float:
    s = [float(x) for x in spacing_mm]
    return s[0] * s[1] * s[2] / 1000.0        # same expression and order as the frozen implementation


# ------------------------------------------------------------------ core
def _structure(conn: int) -> np.ndarray:
    return ndimage.generate_binary_structure(3, conn)


def lobe_index(lobes: dict, shape) -> tuple[np.ndarray, int, list[str]]:
    idx = np.zeros(shape, np.uint8)
    cnt = np.zeros(shape, np.uint8)
    missing = []
    for i, n in enumerate(LOBES, start=1):
        m = lobes.get(n)
        if m is None:
            missing.append(n)
            continue
        m = np.asarray(m).astype(bool)
        cnt += m
        idx[m & (idx == 0)] = i
    return idx, int((cnt > 1).sum()), missing


def _stats(v: np.ndarray, vml: float, cfg: dict) -> dict:
    thr = sorted(int(t) for t in cfg["thresholds_hu"])
    prim = int(cfg["primary_threshold_hu"])
    n = int(v.size)
    out = {"voxels": n, "volume_ml": round(n * vml, 2), "n_below": {str(t): int((v < t).sum()) for t in thr},
           "n_at_or_below_primary": int((v <= prim).sum())}
    if n == 0:
        out.update(mean_hu=None, median_hu=None, sd_hu=None, perc15_hu=None, laa_pct={str(t): None for t in thr},
                   lav_ml={str(t): None for t in thr}, laa_le_primary_pct=None, sum_hu=0)
        return out
    v64 = v.astype(np.float64)
    out.update(mean_hu=round(float(v64.mean()), 2), median_hu=round(float(np.median(v64)), 2), sd_hu=round(float(v64.std()), 2),
               perc15_hu=round(float(np.percentile(v64, cfg.get("percentile", 15), method=cfg.get("percentile_method", "linear"))), 2),
               laa_pct={k: round(100.0 * c / n, 3) for k, c in out["n_below"].items()},
               lav_ml={k: round(c * vml, 2) for k, c in out["n_below"].items()},
               laa_le_primary_pct=round(100.0 * out["n_at_or_below_primary"] / n, 3),
               sum_hu=(int(v.astype(np.int64).sum()) if np.issubdtype(v.dtype, np.integer) else float(v64.sum())))
    return out


def _hist(v: np.ndarray, cfg: dict) -> dict:
    h = cfg["histogram"]
    lo, hi, w = int(h["lo_hu"]), int(h["hi_hu"]), int(h["width_hu"])
    nb = (hi - lo) // w
    inside = v[(v >= lo) & (v < hi)]
    b = np.floor((inside.astype(np.float64) - lo) / w).astype(np.int64)
    counts = np.bincount(b, minlength=nb)[:nb]
    return {"counts": counts.astype(int).tolist(), "below_lo": int((v < lo).sum()), "at_or_above_hi": int((v >= hi).sum())}


def measure(hu: np.ndarray, affine, lobes: dict, structures: dict, cfg: dict, provenance: dict | None = None) -> dict:
    """Measure one scan. Returns the result dict (status measured / failed); never raises for scan-level problems."""
    validate_config(cfg)
    res = {"engine": {"name": ENGINE_NAME, "version": ENGINE_VERSION, "config_sha256": config_sha256(cfg),
                      "config_id": cfg.get("config_id")},
           "provenance": dict(sorted((provenance or {}).items())), "status": None, "reason": None}
    try:
        _measure(hu, affine, lobes, structures, cfg, res)
        res["status"] = "measured"
    except EngineFailure as e:
        res.update(status="failed", reason=str(e))
        for k in ("geometry", "hu", "structures", "methods", "consistency"):
            res.pop(k, None)
    res["result_sha256"] = result_sha256(res)
    return res


def _check_inputs(hu, affine, lobes, structures, cfg):
    hu = np.asarray(hu)
    if hu.ndim != 3:
        raise EngineFailure(f"input: CT must be 3-D, got {hu.ndim}-D")
    if not (np.issubdtype(hu.dtype, np.integer) or np.issubdtype(hu.dtype, np.floating)):
        raise EngineFailure(f"input: unsupported CT data type {hu.dtype}")
    if np.issubdtype(hu.dtype, np.floating) and not np.all(np.isfinite(hu)):
        raise EngineFailure("hu: non-finite values")
    mn, mx = float(hu.min()), float(hu.max())
    if mn < cfg["hu_range"]["min"] or mx > cfg["hu_range"]["max"]:
        raise EngineFailure(f"hu: range [{mn:g}, {mx:g}] outside [{cfg['hu_range']['min']}, {cfg['hu_range']['max']}]; not treated as native HU")
    for name, m in list(lobes.items()) + list(structures.items()):
        if m is not None and tuple(np.shape(m)) != hu.shape:
            raise EngineFailure(f"geometry: mask {name} shape {tuple(np.shape(m))} differs from the CT {hu.shape}")
    unknown = [k for k in lobes if k not in LOBES] + [k for k in structures if k not in STRUCTURES]
    if unknown:
        raise EngineFailure(f"input: unknown mask names {unknown}")
    return hu, mn, mx


def _measure(hu, affine, lobes, structures, cfg, res):
    hu, mn, mx = _check_inputs(hu, affine, lobes, structures, cfg)
    sp = spacing_from_affine(affine, cfg["geometry"]["affine_atol"])
    vml = voxel_ml(sp)
    shape = hu.shape
    idx, n_ov, missing_lobes = lobe_index(lobes, shape)
    if len(missing_lobes) == len(LOBES) or not (idx > 0).any():
        raise EngineFailure("input: no lobe mask voxels")
    lung = idx > 0
    ero_it, ero_c = int(cfg["lung_erosion"]["iterations"]), int(cfg["lung_erosion"]["connectivity"])
    dil_it, dil_c = int(cfg["airway_dilation"]["iterations"]), int(cfg["airway_dilation"]["connectivity"])
    eroded = ndimage.binary_erosion(lung, structure=_structure(ero_c), iterations=ero_it) if ero_it else lung.copy()
    S = {k: (None if structures.get(k) is None else np.asarray(structures[k]).astype(bool)) for k in STRUCTURES}
    lumen = S["airway_lumen"]
    dil = (ndimage.binary_dilation(lumen, structure=_structure(dil_c), iterations=dil_it) if dil_it else lumen.copy()) \
        if lumen is not None and lumen.any() else np.zeros(shape, bool)
    res["geometry"] = {"shape": list(shape), "spacing_mm": sp, "voxel_ml": vml, "orientation": orientation_codes(affine),
                       "lobe_overlap_voxels": n_ov, "missing_lobes": missing_lobes,
                       "erosion_depth_mm": {"x": ero_it * sp[0], "y": ero_it * sp[1], "z": ero_it * sp[2], "connectivity": ero_c},
                       "lumen_dilation_mm": {"x": dil_it * sp[0], "y": dil_it * sp[1], "z": dil_it * sp[2], "connectivity": dil_c}}
    res["hu"] = {"dtype": str(hu.dtype), "integral": bool(np.issubdtype(hu.dtype, np.integer)), "min": mn, "max": mx}
    # structures: separate masks, raw volumes inside the lung, pairwise overlap; union handled once per method
    st, nl = {}, int(lung.sum())
    for k in STRUCTURES:
        m = S[k]
        if m is None:
            st[k] = {"present": False}
            continue
        tot, ins = int(m.sum()), int((m & lung).sum())
        st[k] = {"present": True, "voxels": tot, "inside_lung_voxels": ins, "inside_lung_ml": round(ins * vml, 3),
                 "inside_lung_pct_of_lung": round(100.0 * ins / nl, 3)}
    pair = {}
    for i, a in enumerate(STRUCTURES[:4]):
        for b in STRUCTURES[i + 1:4]:
            if S[a] is not None and S[b] is not None:
                pair[f"{a}&{b}"] = int((S[a] & S[b] & lung).sum())
    res["structures"] = {"masks": st, "pairwise_overlap_inside_lung_voxels": pair}
    res["methods"] = {}
    cons = []
    for m, d in sorted(cfg["methods"].items()):
        res["methods"][m] = _method(m, d, hu, idx, lung, eroded, dil, S, missing_lobes, vml, cfg, cons)
    res["consistency"] = {"checks": len(cons), "failed": [c for c, ok in cons if not ok]}
    if res["consistency"]["failed"]:
        raise EngineFailure("internal consistency: " + "; ".join(res["consistency"]["failed"][:5]))


def _method(m, d, hu, idx, lung, eroded, dil, S, missing_lobes, vml, cfg, cons):
    miss = [s for s in d["exclude"] if S[s] is None] + (["airway_lumen"] if d["remove_dilated_lumen"] and S["airway_lumen"] is None else [])
    if miss:
        return {"status": "not_measurable", "reason": f"structure mask(s) not available: {sorted(set(miss))}",
                "definition": d}
    shape = lung.shape
    z = np.zeros(shape, bool)
    parts = {"erosion": (lung & ~eroded) if d["erode"] else z,
             "airway": (dil if d["remove_dilated_lumen"] else z) | _union(S, [s for s in d["exclude"] if GROUP_OF[s] == "airway"], shape),
             "vessel": _union(S, [s for s in d["exclude"] if GROUP_OF[s] == "vessel"], shape),
             "mediastinal": _union(S, [s for s in d["exclude"] if GROUP_OF[s] == "mediastinal"], shape)}
    removed_any = parts["erosion"] | parts["airway"] | parts["vessel"] | parts["mediastinal"]
    valid = lung & ~removed_any
    removed = lung & ~valid
    att, taken = {}, z.copy()
    for k in cfg["attribution_order"]:
        a = removed & parts[k] & ~taken
        att[k] = a
        taken |= a
    raw = {"airway_any": removed & parts["airway"], "vessel_any": removed & parts["vessel"]}
    raw["airway_vessel_overlap"] = raw["airway_any"] & raw["vessel_any"]
    cnt = {k: np.bincount(idx[v], minlength=6) for k, v in {"removed": removed, **att, **raw}.items()}
    seg = np.bincount(idx[lung], minlength=6)
    vals, ids = hu[valid], idx[valid]
    out = {"status": "measured", "reason": None, "definition": d, "regions": {}}
    for li, r in enumerate(REGIONS, start=1):
        whole = r == "lung"
        if whole and missing_lobes:
            out["regions"][r] = {"status": "not_measurable", "reason": f"lobe mask(s) missing: {missing_lobes}"}
            continue
        if not whole and r in missing_lobes:
            out["regions"][r] = {"status": "not_measurable", "reason": "lobe mask missing"}
            continue
        v = vals if whole else vals[ids == li]
        sel = slice(1, 6) if whole else li
        n_seg = int(seg[sel].sum()) if whole else int(seg[sel])
        s = _stats(v, vml, cfg)
        s["histogram"] = _hist(v, cfg)
        s["segmented_voxels"] = n_seg
        s["segmented_volume_ml"] = round(n_seg * vml, 2)
        for k, c in cnt.items():
            n = int(c[sel].sum()) if whole else int(c[sel])
            s[f"{k}_voxels"] = n
            s[f"{k}_ml"] = round(n * vml, 2)
        if s["voxels"] < int(cfg["min_region_voxels"]):
            s.update(status="not_measurable", reason=f"fewer than {cfg['min_region_voxels']} measured voxels")
        else:
            s.update(status="measured", reason=None)
        if whole and cfg.get("research_criterion") and s["status"] == "measured":
            s["research_classification"] = classify(s["laa_pct"][str(cfg["primary_threshold_hu"])], cfg["research_criterion"])
        hsum = sum(s["histogram"]["counts"]) + s["histogram"]["below_lo"] + s["histogram"]["at_or_above_hi"]
        cons += [(f"{m}/{r} histogram total {hsum} != voxels {s['voxels']}", hsum == s["voxels"]),
                 (f"{m}/{r} measured + removed != segmented", s["voxels"] + s["removed_voxels"] == n_seg),
                 (f"{m}/{r} attribution does not add up", s["removed_voxels"] == sum(s[f"{k}_voxels"] for k in ATTRIBUTION))]
        out["regions"][r] = s
    if all(r in out["regions"] and out["regions"][r]["status"] == "measured" for r in REGIONS):
        lr = out["regions"]
        for key in ("voxels", "removed_voxels", "segmented_voxels"):
            cons.append((f"{m} lobes do not add up to the lung ({key})", sum(lr[r][key] for r in LOBES) == lr["lung"][key]))
        for t in lr["lung"]["n_below"]:
            cons.append((f"{m} lobes do not add up to the lung (n_below {t})", sum(lr[r]["n_below"][t] for r in LOBES) == lr["lung"]["n_below"][t]))
        cons.append((f"{m} lobe histograms do not add up to the lung",
                     np.array_equal(np.sum([lr[r]["histogram"]["counts"] for r in LOBES], axis=0), lr["lung"]["histogram"]["counts"])))
    return out


def _union(S: dict, keys, shape) -> np.ndarray:
    out = np.zeros(shape, bool)
    for k in keys:
        out |= S[k]
    return out


def classify(laa_pct: float | None, criterion: dict) -> str:
    """Proposed research classification only (not a validated or diagnostic threshold); whole lung only."""
    if laa_pct is None:
        return "not_measured"
    above = laa_pct > float(criterion["value_pct"]) if criterion["operator"] == ">" else laa_pct >= float(criterion["value_pct"])
    return "above_research_criterion" if above else "not_above_research_criterion"


# ------------------------------------------------------------------ output
def _canon(o) -> str:
    return json.dumps(o, sort_keys=True, separators=(",", ":"), default=lambda x: x.item() if hasattr(x, "item") else str(x))


def result_sha256(res: dict) -> str:
    return hashlib.sha256(_canon({k: v for k, v in res.items() if k != "result_sha256"}).encode()).hexdigest()


def environment() -> dict:
    import scipy
    return {"python": sys.version.split()[0], "numpy": np.__version__, "scipy": scipy.__version__, "platform": platform.platform()}


CSV_FIELDS = ("code", "scan_status", "method", "method_status", "region", "region_status", "reason", "voxels", "volume_ml",
              "mean_hu", "median_hu", "sd_hu", "perc15_hu", "laa950_pct", "laa910_pct", "laa950_le_pct", "lav950_ml", "lav910_ml",
              "n_below_950", "n_below_910", "segmented_voxels", "removed_voxels", "erosion_voxels", "airway_voxels",
              "vessel_voxels", "mediastinal_voxels", "research_classification", "engine_version", "config_sha256")


def csv_rows(code: str, res: dict) -> list[dict]:
    base = {"code": code, "scan_status": res["status"], "engine_version": res["engine"]["version"], "config_sha256": res["engine"]["config_sha256"]}
    if res["status"] != "measured":
        return [{**base, "reason": res["reason"]}]
    rows = []
    for m, md in sorted(res["methods"].items()):
        if md["status"] != "measured":
            rows.append({**base, "method": m, "method_status": md["status"], "reason": md["reason"]})
            continue
        for r in REGIONS:
            s = md["regions"][r]
            row = {**base, "method": m, "method_status": "measured", "region": r, "region_status": s["status"], "reason": s.get("reason")}
            if "voxels" in s:
                row.update({k: s[k] for k in ("voxels", "volume_ml", "mean_hu", "median_hu", "sd_hu", "perc15_hu", "segmented_voxels",
                                              "removed_voxels", "erosion_voxels", "airway_voxels", "vessel_voxels", "mediastinal_voxels")})
                row.update(laa950_pct=s["laa_pct"].get("-950"), laa910_pct=s["laa_pct"].get("-910"), laa950_le_pct=s["laa_le_primary_pct"],
                           lav950_ml=s["lav_ml"].get("-950"), lav910_ml=s["lav_ml"].get("-910"), n_below_950=s["n_below"].get("-950"),
                           n_below_910=s["n_below"].get("-910"), research_classification=s.get("research_classification"))
            rows.append(row)
    return rows


def write_outputs(code: str, res: dict, out_dir) -> dict:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    j = out_dir / f"{code}.json"
    j.write_text(json.dumps(res, sort_keys=True, indent=1, default=lambda x: x.item() if hasattr(x, "item") else str(x)), encoding="utf-8")
    buf = io.StringIO()
    w = csv.DictWriter(buf, CSV_FIELDS, lineterminator="\n")
    w.writeheader()
    w.writerows(csv_rows(code, res))
    c = out_dir / f"{code}.csv"
    c.write_text(buf.getvalue(), encoding="utf-8")
    return {"json": str(j), "csv": str(c)}


# ------------------------------------------------------------------ NIfTI loading with geometry validation
def load_nifti_inputs(ct_path, lobe_paths: dict, structure_paths: dict, cfg: dict) -> tuple:
    """CT as exact native HU (header scaling applied once) plus boolean masks that must share the CT grid.

    Raises EngineFailure for a mask on a different grid (shape or affine beyond geometry.mask_affine_atol)."""
    import nibabel as nib
    from lung_ct.parenchyma.hu import InvalidHU, nifti_native_hu
    img = nib.load(str(ct_path))
    try:
        hu = nifti_native_hu(img)
    except InvalidHU as e:
        raise EngineFailure(f"hu: {e}") from e
    tol = float(cfg["geometry"]["mask_affine_atol"])

    def load(name, p):
        if p is None:
            return None
        m = nib.load(str(p))
        if m.shape != img.shape or not np.allclose(m.affine, img.affine, atol=tol):
            raise EngineFailure(f"geometry: mask {name} is not on the CT grid")
        return np.asanyarray(m.dataobj) > 0
    return hu, img.affine, {k: load(k, p) for k, p in lobe_paths.items()}, {k: load(k, p) for k, p in structure_paths.items()}
