"""Measurement masks A-D and their densitometry on the native CT grid (configs/parenchyma_feasibility_v1.json).

A  lung  = union of the five lobe masks (overlap kept by the first lobe in LOBES order, exactly as densitometry.measure)
B  FROZEN valid lung = erosion(lung, 1 iteration, 6-connected) minus dilation(airway lumen, 1 iteration)
C  lung minus X;  D  B minus X;  X = airway lumen | airway wall | arteries | veins | trachea | aorta | heart (as segmented)

Every voxel of the CT inside a method's mask is counted; nothing is sampled, resampled, clipped or removed by HU value.
Statistics use densitometry._stats unchanged, so LAA (strict <), LAV, Perc15 (numpy 'linear'), mean and median have the
frozen definitions. Removed voxels are attributed once, in the order erosion -> airway -> vessel -> mediastinal, so the
categories add up to the removed total; raw structure volumes inside the lung and the airway-vessel overlap are reported too.
"""
from __future__ import annotations

import numpy as np
from scipy import ndimage

from lung_ct.emphysema import densitometry as D

LOBES = D.LOBES
METHODS = ("A", "B", "C", "D")
AIRWAY = ("airway_lumen", "airway_wall")
VESSEL = ("pulmonary_arteries", "pulmonary_veins")
MEDIASTINAL = ("trachea", "aorta", "heart")
STRUCTURES = AIRWAY + VESSEL + MEDIASTINAL


def lobe_index(lobes: dict, shape) -> tuple[np.ndarray, int]:
    """uint8 array 0 = outside, 1..5 = lobe in LOBES order; same tie rule as densitometry.measure."""
    idx = np.zeros(shape, np.uint8)
    count = np.zeros(shape, np.uint8)
    for i, n in enumerate(LOBES, start=1):
        m = lobes.get(n)
        if m is None:
            continue
        if m.shape != tuple(shape):
            raise ValueError(f"{n} mask shape {m.shape} differs from the CT {tuple(shape)}")
        m = m.astype(bool)
        count += m
        idx[m & (idx == 0)] = i
    return idx, int((count > 1).sum())


def _union(structs: dict, keys, shape) -> np.ndarray:
    out = np.zeros(shape, bool)
    for k in keys:
        m = structs.get(k)
        if m is not None:
            if m.shape != tuple(shape):
                raise ValueError(f"{k} mask shape {m.shape} differs from the CT {tuple(shape)}")
            out |= m.astype(bool)
    return out


def method_masks(idx: np.ndarray, structs: dict) -> dict:
    shape = idx.shape
    lung = idx > 0
    eroded = ndimage.binary_erosion(lung, iterations=1)
    lumen = structs.get("airway_lumen")
    aw_dil = ndimage.binary_dilation(lumen, iterations=1) if lumen is not None and lumen.any() else np.zeros(shape, bool)
    b = eroded & ~aw_dil
    x_air, x_ves, x_med = _union(structs, AIRWAY, shape), _union(structs, VESSEL, shape), _union(structs, MEDIASTINAL, shape)
    x = x_air | x_ves | x_med
    return {"masks": {"A": lung, "B": b, "C": lung & ~x, "D": b & ~x},
            "parts": {"lung": lung, "eroded": eroded, "airway_dilated": aw_dil, "x_airway": x_air, "x_vessel": x_ves, "x_mediastinal": x_med}}


def _airway_set(method: str, p: dict) -> np.ndarray | None:
    return {"A": None, "B": p["airway_dilated"], "C": p["x_airway"], "D": p["airway_dilated"] | p["x_airway"]}[method]


def _counts(mask: np.ndarray, idx: np.ndarray) -> np.ndarray:
    """voxels of mask per lobe index 0..5 (index 0 = outside the lung)."""
    return np.bincount(idx[mask], minlength=6)


def measure_methods(hu: np.ndarray, idx: np.ndarray, structs: dict, spacing_mm, thresholds=(-950, -910), criterion: dict | None = None) -> dict:
    vml = D.voxel_ml(spacing_mm)
    thresholds = tuple(sorted(int(t) for t in thresholds))
    mm = method_masks(idx, structs)
    masks, p = mm["masks"], mm["parts"]
    lung = p["lung"]
    regions = {n: i for i, n in enumerate(LOBES, start=1)}
    out = {"voxel_ml": vml, "methods": {}}
    for m in METHODS:
        valid = masks[m]
        vals, ids = hu[valid], idx[valid]
        removed = lung & ~valid
        ero = removed & ~p["eroded"] if m in ("B", "D") else np.zeros_like(lung)
        aw = _airway_set(m, p)
        aw_r = (removed & aw & ~ero) if aw is not None else np.zeros_like(lung)
        ves_r = (removed & p["x_vessel"] & ~ero & ~aw_r) if m in ("C", "D") else np.zeros_like(lung)
        med_r = (removed & p["x_mediastinal"] & ~ero & ~aw_r & ~ves_r) if m in ("C", "D") else np.zeros_like(lung)
        aw_any = (removed & aw) if aw is not None else np.zeros_like(lung)
        ves_any = (removed & p["x_vessel"]) if m in ("C", "D") else np.zeros_like(lung)
        ov = aw_any & ves_any
        cnt = {k: _counts(v, idx) for k, v in {"removed": removed, "erosion": ero, "airway": aw_r, "vessel": ves_r, "mediastinal": med_r,
                                               "airway_any": aw_any, "vessel_any": ves_any, "airway_vessel_overlap": ov}.items()}
        res = {}
        for name, sel in list(regions.items()) + [("lung", None)]:
            v = vals if sel is None else vals[ids == sel]
            s = D._stats(v, vml, thresholds)
            s["n_below_950"] = int((v < -950).sum())
            s["n_below_910"] = int((v < -910).sum())
            j = slice(1, 6) if sel is None else sel
            seg_vox = int(lung.sum()) if sel is None else int((idx == sel).sum())
            s["segmented_voxels"] = seg_vox
            s["segmented_volume_ml"] = round(seg_vox * vml, 2)
            for k, c in cnt.items():
                n = int(c[j].sum()) if sel is None else int(c[j])
                s[f"{k}_voxels"] = n
                s[f"{k}_ml"] = round(n * vml, 2)
            s["attribution_adds_up"] = s["removed_voxels"] == s["erosion_voxels"] + s["airway_voxels"] + s["vessel_voxels"] + s["mediastinal_voxels"]
            s["measured_plus_removed_equals_segmented"] = s["voxels"] + s["removed_voxels"] == seg_vox
            res[name] = s
        if criterion:
            res["lung"]["research_classification"] = classify(res["lung"]["laa_pct"].get("-950"), criterion)
        out["methods"][m] = res
    out["_masks"] = masks
    out["_parts"] = p
    return out


def classify(laa950_pct: float | None, criterion: dict) -> str:
    """Research classification only (configs/parenchyma_feasibility_v1.json research_criterion); not a diagnosis."""
    if laa950_pct is None:
        return "not_measured"
    thr, op = float(criterion["value_pct"]), criterion["operator"]
    above = laa950_pct > thr if op == ">" else laa950_pct >= thr
    return "above_research_criterion" if above else "not_above_research_criterion"


def segmentation_qc(hu: np.ndarray, idx: np.ndarray, structs: dict, parts: dict, vml: float) -> dict:
    """Automated mask checks (no exclusion is derived from them). HU is used here ONLY to describe the masks."""
    lung = parts["lung"]
    st = {}
    for k in STRUCTURES:
        m = structs.get(k)
        if m is None:
            st[k] = {"present": False}
            continue
        tot, inside = int(m.sum()), int((m & lung).sum())
        rec = {"present": True, "voxels": tot, "ml": round(tot * vml, 2), "inside_lung_ml": round(inside * vml, 2),
               "outside_lung_ml": round((tot - inside) * vml, 2), "inside_lung_pct_of_lung": round(100.0 * inside / max(int(lung.sum()), 1), 3)}
        if k in AIRWAY + VESSEL and tot:
            lab, n = ndimage.label(m, structure=np.ones((3, 3, 3), bool))
            sizes = np.bincount(lab.ravel())[1:]
            rec.update(components_26=int(n), largest_component_pct=round(100.0 * sizes.max() / tot, 2))
            mv = hu[m & lung]
            if mv.size:
                rec.update(median_hu_inside_lung=round(float(np.median(mv)), 1), pct_inside_lung_below_950=round(100.0 * float((mv < -950).sum()) / mv.size, 3))
            del lab
        st[k] = rec
    per_lobe = {}
    for i, n in enumerate(LOBES, start=1):
        lo = idx == i
        nv = max(int(lo.sum()), 1)
        per_lobe[n] = {"vessel_pct_of_lobe": round(100.0 * float((parts["x_vessel"] & lo).sum()) / nv, 3),
                       "airway_pct_of_lobe": round(100.0 * float((parts["x_airway"] & lo).sum()) / nv, 3)}
    x = parts["x_airway"] | parts["x_vessel"] | parts["x_mediastinal"]
    resid = lung & ~x
    nr = max(int(resid.sum()), 1)
    pair = {}
    keys = AIRWAY + VESSEL
    for a_i, a in enumerate(keys):
        for b in keys[a_i + 1:]:
            ma, mb = structs.get(a), structs.get(b)
            if ma is not None and mb is not None:
                pair[f"{a}&{b}"] = round(float((ma & mb & lung).sum()) * vml, 3)
    return {"structures": st, "per_lobe": per_lobe, "pairwise_overlap_inside_lung_ml": pair,
            "dense_residual_above_minus500_pct_of_parenchyma_C": round(100.0 * float((hu[resid] > -500).sum()) / nr, 3),
            "dense_residual_note": "QC description only: parenchyma voxels of method C above -500 HU (could be unsegmented vessels, partial volume, atelectasis, scarring or other disease). Never used to remove voxels."}
