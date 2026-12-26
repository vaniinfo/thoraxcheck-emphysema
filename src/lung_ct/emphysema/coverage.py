"""Model input lung coverage (Phase 4 interim brief §3, §6).

All geometry is in nibabel world space (RAS+, mm). A model input window is described by the affine and shape of the array
the model receives, mapped back to world space. A lung voxel counts as inside the window when its centre maps to an output
index in [-0.5, n - 0.5) on every axis.

Coverage numbers come from TotalSegmentator lobe masks, which are predictions. Mask reliability is checked separately and an
unreliable mask makes the coverage 'invalid_mask', never 'adequate'.

The coverage bands are EXPLORATORY descriptive bands chosen before looking at model scores; they are not validated
acceptance thresholds and are not confidence scores.
"""
from __future__ import annotations

import numpy as np

LOBES = {"LUL": "lung_upper_lobe_left", "LLL": "lung_lower_lobe_left", "RUL": "lung_upper_lobe_right",
         "RML": "lung_middle_lobe_right", "RLL": "lung_lower_lobe_right"}
LEFT, RIGHT = ("LUL", "LLL"), ("RUL", "RML", "RLL")

# exploratory, descriptive only (brief §3: "do not present them as clinically validated acceptance thresholds")
BAND_EDGES = {"complete": 99.9, "near_complete": 99.0, "partial_minor": 90.0}

# mask reliability screens (label-independent anatomy plausibility; documented, not tuned on model scores)
MAX_PLAUSIBLE_LUNG_HF_MM = 400.0      # adult lungs are about 200-320 mm head-to-foot
LUNG_SET_GAP_MM = 50.0                # a gap in lung presence longer than this splits the mask into separate lung sets
MIN_LUNG_SET_MM = 50.0
LUNG_VOLUME_ML = (1000.0, 10000.0)


def union(masks) -> np.ndarray:
    """Logical OR of boolean masks without stacking them (memory and time linear in one volume)."""
    out = None
    for m in masks:
        if m is None:
            continue
        out = m.copy(order="K") if out is None else np.logical_or(out, m, out=out)
    return out


def centroid_index(m: np.ndarray) -> np.ndarray:
    """Mean voxel index of a boolean mask from its axis projections (equal to argwhere(m).mean(0), much faster)."""
    n = float(m.sum())
    c = []
    for a in range(3):
        prof = m.sum(axis=tuple(j for j in range(3) if j != a)).astype(np.float64)
        c.append(float((prof * np.arange(prof.size)).sum() / n))
    return np.array(c)


def head_foot_axis(affine: np.ndarray) -> int:
    a = np.asarray(affine, float)[:3, :3]
    return int(np.argmax(np.abs(a[2]) / np.linalg.norm(a, axis=0)))


def index_map(src_affine: np.ndarray, dst_affine: np.ndarray) -> np.ndarray:
    """4x4 matrix taking source voxel indices to destination (model input) voxel indices."""
    return np.linalg.inv(np.asarray(dst_affine, float)) @ np.asarray(src_affine, float)


def inside_window(ijk: np.ndarray, M: np.ndarray, shape_out) -> np.ndarray:
    """ijk: (N, 3) source indices; True where the voxel centre lands inside the destination array."""
    out = ijk @ M[:3, :3].T + M[:3, 3]
    sh = np.asarray(shape_out, float)
    return np.all((out >= -0.5) & (out < sh - 0.5), axis=1)


def window_corners_world(affine_out: np.ndarray, shape_out) -> dict:
    """World-space bounding box (RAS mm) of the model input array, from its voxel-edge corners."""
    sh = np.asarray(shape_out, float)
    corners = np.array([[x, y, z, 1.0] for x in (-0.5, sh[0] - 0.5) for y in (-0.5, sh[1] - 0.5) for z in (-0.5, sh[2] - 0.5)])
    w = (np.asarray(affine_out, float) @ corners.T).T[:, :3]
    return {"min_ras_mm": [round(float(v), 1) for v in w.min(0)], "max_ras_mm": [round(float(v), 1) for v in w.max(0)]}


def ctclip_window(shape, spacing, affine, targets=(0.75, 0.75, 1.5)) -> tuple[np.ndarray, list[int]]:
    """Affine and shape of CT-CLIP's input in the source array's world space (scripts/run_ctclip.py to_tensor):
    axes as stored; F.interpolate(size=int(n * cur / tgt), trilinear, align_corners=False) with in-plane spacing taken
    from axis 0 for both in-plane axes; centre crop start (n_new - size) // 2, or centre pad (size - n_new) // 2."""
    sizes, tg = (480, 480, 240), tuple(float(t) for t in targets)
    cur = (float(spacing[0]), float(spacing[0]), float(spacing[2]))
    A = np.asarray(affine, float)
    S = np.eye(4)
    for a in range(3):
        n = int(shape[a])
        n_new = int(n * cur[a] / tg[a])
        crop = max((n_new - sizes[a]) // 2, 0)
        pad = (sizes[a] - min(n_new, sizes[a])) // 2
        # final index f -> resized index o = f + crop - pad -> source index c = (o + 0.5) * n / n_new - 0.5
        s = n / n_new
        S[a, a] = s
        S[a, 3] = (crop - pad + 0.5) * s - 0.5
    return A @ S, list(sizes)


def lung_sets(profile: np.ndarray, spacing_mm: float) -> list[tuple[int, int]]:
    """Runs of slices containing lung, merging gaps up to LUNG_SET_GAP_MM; runs shorter than MIN_LUNG_SET_MM dropped."""
    idx = np.nonzero(profile)[0]
    if idx.size == 0:
        return []
    runs, start, prev = [], idx[0], idx[0]
    for i in idx[1:]:
        if (i - prev - 1) * spacing_mm > LUNG_SET_GAP_MM:
            runs.append((int(start), int(prev)))
            start = i
        prev = i
    runs.append((int(start), int(prev)))
    return [r for r in runs if (r[1] - r[0] + 1) * spacing_mm >= MIN_LUNG_SET_MM]


def mask_reliability(lobes: dict, affine, spacing, volume_ml=LUNG_VOLUME_ML) -> dict:
    """Label-independent plausibility screen of a lobe mask set. Returns reasons; empty reasons = no problem found."""
    reasons = []
    present = {k: (v is not None and bool(v.any())) for k, v in lobes.items()}
    missing = [k for k, p in present.items() if not p]
    if len(missing) == len(lobes):
        return {"reliable": False, "reasons": ["no lung mask"], "missing_lobes": missing, "lung_sets": []}
    if missing:
        reasons.append(f"empty lobe mask(s): {', '.join(missing)}")
    lung = union(lobes.values())
    hf = head_foot_axis(affine)
    sp = float(spacing[hf])
    prof = lung.any(axis=tuple(i for i in range(3) if i != hf))
    sets = lung_sets(prof, sp)
    if len(sets) > 1:
        reasons.append(f"{len(sets)} separate lung sets along the head-foot axis (gap > {LUNG_SET_GAP_MM:.0f} mm): "
                       "the volume may contain more than one acquisition")
    nz = np.nonzero(prof)[0]
    ext = (nz.max() - nz.min() + 1) * sp
    if ext > MAX_PLAUSIBLE_LUNG_HF_MM:
        reasons.append(f"lung extent {ext:.0f} mm head-to-foot exceeds {MAX_PLAUSIBLE_LUNG_HF_MM:.0f} mm")
    vml = float(lung.sum()) * float(np.prod(spacing[:3])) / 1000.0
    if volume_ml is not None and not (volume_ml[0] <= vml <= volume_ml[1]):
        reasons.append(f"lung volume {vml:.0f} mL outside {volume_ml[0]:.0f}-{volume_ml[1]:.0f} mL")
    # laterality from world coordinates: left lobes must lie on the patient's left (smaller RAS x) of the right lobes
    A = np.asarray(affine, float)

    def cx(keys):
        m = [lobes[k] for k in keys if lobes.get(k) is not None and lobes[k].any()]
        if not m:
            return None
        ijk = centroid_index(union(m))
        return float((A @ np.append(ijk, 1.0))[0])
    xl, xr = cx(LEFT), cx(RIGHT)
    if xl is not None and xr is not None and not (xl < xr):
        reasons.append(f"left lobes are not on the patient's left of the right lobes (x left {xl:.0f} mm, right {xr:.0f} mm)")
    return {"reliable": not reasons, "reasons": reasons, "missing_lobes": missing, "lung_sets": sets,
            "lung_extent_hf_mm": round(float(ext), 1), "lung_volume_ml": round(vml, 1)}


def acquisition_cut(lung: np.ndarray, affine) -> dict:
    """Is lung on the first / last image of the head-foot axis or touching the in-plane field-of-view edge?
    That lung may already be missing from the original acquisition (not a preprocessing loss)."""
    hf = head_foot_axis(affine)
    out = {}
    for a in range(3):
        prof = lung.any(axis=tuple(i for i in range(3) if i != a))
        out[f"axis{a}_first"] = bool(prof[0])
        out[f"axis{a}_last"] = bool(prof[-1])
    out["head_foot_axis"] = hf
    out["cut_head_foot"] = out[f"axis{hf}_first"] or out[f"axis{hf}_last"]
    out["cut_in_plane"] = any(out[f"axis{a}_{e}"] for a in range(3) if a != hf for e in ("first", "last"))
    return out


def _axis_ranges(M: np.ndarray, src_shape, win_shape):
    """For an axis-aligned index map: per source axis the contiguous [lo, hi) range of voxel indices whose centres
    land inside the window. None if the map is oblique."""
    R = np.abs(M[:3, :3]) > 1e-9
    if not all(R[:, a].sum() == 1 for a in range(3)) or not all(R[b].sum() == 1 for b in range(3)):
        return None
    rng = []
    for a in range(3):
        b = int(np.nonzero(R[:, a])[0][0])
        i = np.arange(int(src_shape[a]), dtype=float)
        o = M[b, a] * i + M[b, 3]
        ok = np.nonzero((o >= -0.5) & (o < float(win_shape[b]) - 0.5))[0]
        rng.append((int(ok.min()), int(ok.max()) + 1) if ok.size else (0, 0))
    return rng


def coverage(lobes: dict, src_affine, spacing, win_affine, win_shape) -> dict:
    """Share of lung (whole, left, right, each lobe, superior and inferior half) inside one model input window.
    Axis-aligned case (all CT-RATE scans and all three models): exact counting on index boxes. Otherwise per voxel."""
    M = index_map(src_affine, win_affine)
    A0 = np.asarray(src_affine, float)
    shape = next(v.shape for v in lobes.values() if v is not None) if any(v is not None for v in lobes.values()) else None
    rng = _axis_ranges(M, shape, win_shape) if shape is not None else None
    hf = head_foot_axis(A0)
    if rng is not None and (np.abs(A0[:3, :3]) > 1e-9).sum() == 3:
        vox_ml = float(np.prod(np.asarray(spacing, float)[:3])) / 1000.0
        box = tuple(slice(lo, hi) for lo, hi in rng)
        res, tot, inn = {}, {}, {}
        prof_all = np.zeros(shape[hf], np.int64)
        prof_in = np.zeros(shape[hf], np.int64)
        other = tuple(j for j in range(3) if j != hf)
        for k, m in lobes.items():
            if m is None or not m.any():
                res[k] = None
                continue
            t = int(m.sum())
            sub = m[box]
            i_ = int(sub.sum())
            res[k], tot[k], inn[k] = round(100.0 * i_ / t, 2), t, i_
            prof_all += m.sum(axis=other)
            pin = np.zeros(shape[hf], np.int64)
            pin[rng[hf][0]:rng[hf][1]] = sub.sum(axis=other)
            prof_in += pin
        if not tot:
            return {"whole": None}
        T, I = sum(tot.values()), sum(inn.values())
        nz = np.nonzero(prof_all)[0]
        # superior / inferior half split at the midpoint of the lung's world z extent
        zw = A0[2, hf] * np.arange(shape[hf]) + A0[2, 3]
        zmid = (zw[nz].min() + zw[nz].max()) / 2.0
        sup, inf_ = zw >= zmid, zw < zmid

        def pct(a, b):
            return round(100.0 * a / b, 2) if b else None
        lt, li = sum(tot[k] for k in LEFT if k in tot), sum(inn[k] for k in LEFT if k in inn)
        rt, ri = sum(tot[k] for k in RIGHT if k in tot), sum(inn[k] for k in RIGHT if k in inn)
        return {"whole": pct(I, T), "left": pct(li, lt), "right": pct(ri, rt),
                "superior_half": pct(int(prof_in[sup].sum()), int(prof_all[sup].sum())),
                "inferior_half": pct(int(prof_in[inf_].sum()), int(prof_all[inf_].sum())),
                "lobes": res, "excluded_ml": round((T - I) * vox_ml, 1), "lung_ml": round(T * vox_ml, 1)}
    return _coverage_per_voxel(lobes, src_affine, spacing, win_affine, win_shape)


def _coverage_per_voxel(lobes: dict, src_affine, spacing, win_affine, win_shape) -> dict:
    M = index_map(src_affine, win_affine)
    vox_ml = float(np.prod(np.asarray(spacing, float)[:3])) / 1000.0
    A = np.asarray(src_affine, float)
    res, ins_all, n_all, z_all = {}, [], [], []
    for k, m in lobes.items():
        if m is None or not m.any():
            res[k] = None
            continue
        ijk = np.argwhere(m).astype(np.float32)
        ins = inside_window(ijk, M, win_shape)
        res[k] = round(100.0 * float(ins.mean()), 2)
        ins_all.append(ins)
        z_all.append(ijk @ A[2, :3].astype(np.float32) + np.float32(A[2, 3]))
        n_all.append(k)
    if not ins_all:
        return {"whole": None}
    allin = np.concatenate(ins_all)
    allz = np.concatenate(z_all)
    zmid = (allz.min() + allz.max()) / 2.0
    side = np.concatenate([np.full(len(i), k in LEFT) for i, k in zip(ins_all, n_all)])
    out = {"whole": round(100.0 * float(allin.mean()), 2),
           "left": round(100.0 * float(allin[side].mean()), 2) if side.any() else None,
           "right": round(100.0 * float(allin[~side].mean()), 2) if (~side).any() else None,
           "superior_half": round(100.0 * float(allin[allz >= zmid].mean()), 2),
           "inferior_half": round(100.0 * float(allin[allz < zmid].mean()), 2),
           "lobes": res,
           "excluded_ml": round(float((~allin).sum()) * vox_ml, 1),
           "lung_ml": round(float(allin.size) * vox_ml, 1)}
    return out


def band(pct: float | None) -> str:
    if pct is None:
        return "unknown"
    if pct >= BAND_EDGES["complete"]:
        return "complete"
    if pct >= BAND_EDGES["near_complete"]:
        return "near_complete"
    if pct >= BAND_EDGES["partial_minor"]:
        return "partial_minor"
    return "partial_major"


def coverage_flag(cov: dict | None, reliability: dict | None, acq: dict | None) -> dict:
    """Quality flag for model input coverage (brief §6). Kept separate from the CT suitability assessment.

    status: adequate | partial | unknown | invalid_mask | incomplete_acquisition
    'adequate' needs a reliable mask, an uncut acquisition and whole-lung and every-lobe coverage in the 'complete' or
    'near_complete' exploratory bands. The flag never turns a coverage percentage into a confidence score.
    """
    if reliability is None or cov is None or cov.get("whole") is None:
        return {"status": "unknown", "band": "unknown", "limitation": "model input lung coverage unknown (no usable lung mask)"}
    if not reliability.get("reliable", False):
        return {"status": "invalid_mask", "band": "unknown",
                "limitation": "lung mask unreliable: " + "; ".join(reliability.get("reasons", [])) + ". Coverage not assessable."}
    lobe_vals = [v for v in cov.get("lobes", {}).values() if v is not None]
    worst = min([cov["whole"], *lobe_vals])
    b = band(worst)
    acq_cut = bool(acq is not None and (acq.get("cut_head_foot") or acq.get("cut_in_plane")))
    acq_text = ("lung reaches the edge of the original scan; part of the lung may be missing from the acquisition itself, "
                "and coverage refers to the imaged lung only")
    if b not in ("complete", "near_complete"):      # preprocessing loss is reported first; an acquisition cut is added to it
        txt = (f"the model input contains {cov['whole']:.1f} % of the segmented lung (lowest of whole and lobes: {worst:.1f} %); "
               "its output describes part of the lung only and must not be read as a whole-lung assessment")
        return {"status": "partial", "band": b, "acquisition_cut": acq_cut, "limitation": txt + ("; " + acq_text if acq_cut else "")}
    if acq_cut:
        return {"status": "incomplete_acquisition", "band": b, "acquisition_cut": True, "limitation": acq_text}
    return {"status": "adequate", "band": b, "acquisition_cut": False, "limitation": None}
