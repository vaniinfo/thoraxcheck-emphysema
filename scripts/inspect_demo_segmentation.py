"""Read-only check of the SAVED lobe segmentation of one demonstration case against its CT (no segmentation is run, no model).

Reports (all from saved files):
  coverage        first / last axial slice with lung mask vs scan extent; lung touching the first / last slice
  sides           right / left mask volume; per-slice mask area profile (apex -> base)
  uncovered air   aerated voxels (HU < -500) inside the body that no lobe, trachea or airway mask covers, split into connected
                  parts > 5 mL, with side, height relative to the lung, and volume. Gas below the diaphragm (stomach / bowel) also
                  falls here: each part is listed with its position so it can be judged on the images, not counted as lung.
  dense regions   within each lobe, the share of voxels above -100 HU (soft-tissue density) - a flag only
  other saved masks  pleural effusion / heart / liver masks of the earlier segmentation runs, if present (volume, side)
  images          axial (apex, upper, mid, lower, base), coronal (through each lung) and sagittal (through each lung) PNGs, lung
                  window, lobe outlines in the viewer colours, uncovered aerated parts in red, saved pleural-effusion mask in cyan.
Usage: .venv/Scripts/python.exe scripts/inspect_demo_segmentation.py --case valid_90002_a_2 [--label DEMO-2]
Writes runs/QD2_segcheck_<label>_<time>/ (local only: contains CT images).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import nibabel as nib  # noqa: E402
import numpy as np  # noqa: E402
from scipy import ndimage  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
LOBES = {"RUL": ("lung_upper_lobe_right", "#3b82f6"), "RML": ("lung_middle_lobe_right", "#f97316"), "RLL": ("lung_lower_lobe_right", "#ec4899"),
         "LUL": ("lung_upper_lobe_left", "#facc15"), "LLL": ("lung_lower_lobe_left", "#22c55e")}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", required=True)
    ap.add_argument("--label", default=None)
    a = ap.parse_args(argv)
    out = ROOT / "runs" / f"QD2_segcheck_{a.label or a.case}_{dt.datetime.now():%Y%m%d_%H%M%S}"
    out.mkdir(parents=True)
    img = nib.load(str(ROOT / "data/raw/ct_rate/volumes" / f"{a.case}.nii.gz"))
    img = nib.as_closest_canonical(img)                   # RAS+ for display and sides; masks reoriented the same way
    hu = np.asanyarray(img.dataobj).astype(np.float32)
    aff = img.affine
    vml = abs(np.linalg.det(aff[:3, :3])) / 1000.0
    seg = ROOT / "data/derived" / a.case / "segmentation"

    def load(rel):
        p = seg / rel
        if not p.exists():
            return None
        m = nib.as_closest_canonical(nib.load(str(p)))
        if m.shape != hu.shape or np.abs(m.affine - aff).max() > 1e-3:
            raise SystemExit(f"{p}: not on the grid of the scan")
        return np.asanyarray(m.dataobj) > 0
    lobes = {n: load(f"total/{f}.nii.gz") for n, (f, _) in LOBES.items()}
    lung = np.any([m for m in lobes.values()], axis=0)
    right = lobes["RUL"] | lobes["RML"] | lobes["RLL"]
    left = lobes["LUL"] | lobes["LLL"]
    tr, aw = load("total/trachea.nii.gz"), load("lung_vessels/lung_airways.nii.gz")
    eff = load("pleural_pericard_effusion/pleural_effusion.nii.gz")
    heart, liver = load("total/heart.nii.gz"), load("total/liver.nii.gz")
    R = {"case": a.case, "label": a.label, "kind": "read-only check of saved masks; no segmentation run", "voxel_ml": vml, "shape_ras": list(hu.shape),
         "spacing_mm": [float(x) for x in np.linalg.norm(aff[:3, :3], axis=0)]}
    zs = np.where(lung.any((0, 1)))[0]
    R["coverage"] = {"scan_slices": int(hu.shape[2]), "lung_first_slice": int(zs.min()), "lung_last_slice": int(zs.max()),
                     "lung_touches_inferior_edge": bool(zs.min() == 0), "lung_touches_superior_edge": bool(zs.max() == hu.shape[2] - 1),
                     "slices_below_lung": int(zs.min()), "slices_above_lung": int(hu.shape[2] - 1 - zs.max())}
    R["volumes_ml"] = {n: round(float(m.sum() * vml), 1) for n, m in lobes.items()} | {"right": round(float(right.sum() * vml), 1), "left": round(float(left.sum() * vml), 1)}
    # sides from the data: RAS+ canonical, x index increases toward patient Left? check with the lobe centroids
    cx_r, cx_l = np.argwhere(right)[:, 0].mean(), np.argwhere(left)[:, 0].mean()
    R["side_check"] = {"right_lobes_mean_x_index": round(float(cx_r), 1), "left_lobes_mean_x_index": round(float(cx_l), 1)}
    sign_left = 1 if cx_l > cx_r else -1
    xmid = (cx_r + cx_l) / 2
    # per-slice areas (cm2), superior -> inferior
    area = lambda m: m.sum((0, 1)) * vml * 1000 / R["spacing_mm"][2] / 100.0
    ar, al = area(right), area(left)
    # uncovered aerated voxels inside the body
    body = ndimage.binary_fill_holes(ndimage.binary_opening(hu > -500, iterations=2), structure=np.ones((3, 3, 1)))
    air = (hu < -500) & body & ~lung
    for m in (tr, aw):
        if m is not None:
            air &= ~ndimage.binary_dilation(m, iterations=2)
    lab, n = ndimage.label(air)
    sizes = ndimage.sum_labels(np.ones_like(lab), lab, index=np.arange(1, n + 1)) if n else np.array([])
    parts = []
    keep = np.zeros(hu.shape, bool)
    lung_z0, lung_z1 = zs.min(), zs.max()
    dome = {"right": int(np.where(right.any((0, 1)))[0].min()), "left": int(np.where(left.any((0, 1)))[0].min())}
    for i in np.argsort(-sizes)[:25]:
        ml = float(sizes[i] * vml)
        if ml < 5:
            break
        idx = np.argwhere(lab == i + 1)
        c = idx.mean(0)
        side = "left" if (c[0] - xmid) * sign_left > 0 else "right"
        z0, z1 = int(idx[:, 2].min()), int(idx[:, 2].max())
        adj = ndimage.binary_dilation(lab == i + 1, iterations=2) & lung
        parts.append({"ml": round(ml, 1), "side": side, "z_range_slices": [z0, z1], "centre_slice": int(round(c[2])),
                      "below_lowest_lung_slice_of_that_side": bool(c[2] < dome[side]), "touches_lung_mask_voxels": int(adj.sum()),
                      "median_hu": float(np.median(hu[lab == i + 1]))})
        keep |= lab == i + 1
    R["uncovered_aerated_parts_over_5ml"] = parts
    R["uncovered_aerated_total_ml_over_5ml"] = round(sum(p["ml"] for p in parts), 1)
    R["dense_share_above_minus100_pct"] = {nm: round(100.0 * float((hu[m] > -100).mean()), 2) for nm, m in lobes.items()}
    R["lobe_mean_hu"] = {nm: round(float(hu[m].mean()), 1) for nm, m in lobes.items()}
    if eff is not None:
        R["saved_pleural_effusion_mask_ml"] = {"right": round(float((eff & (np.arange(hu.shape[0])[:, None, None] * sign_left < xmid * sign_left)).sum() * vml), 1),
                                               "left": round(float((eff & (np.arange(hu.shape[0])[:, None, None] * sign_left > xmid * sign_left)).sum() * vml), 1)}
    R["lowest_lung_slice"] = dome
    # ---------------- images ----------------
    wl = lambda x: np.clip((x + 1350) / 1500.0, 0, 1)
    cmap = {n: matplotlib.colors.to_rgb(c) for n, (_, c) in LOBES.items()}

    def panel(ax, sl_hu, masks, red, cyan, title, aspect):
        g = wl(sl_hu)
        rgb = np.dstack([g, g, g])
        for n, m in masks.items():
            e = m & ~ndimage.binary_erosion(m, iterations=1)
            rgb[m] = rgb[m] * 0.72 + np.array(cmap[n]) * 0.28
            rgb[e] = cmap[n]
        if red is not None:
            rgb[red] = rgb[red] * 0.3 + np.array([1, 0, 0]) * 0.7
        if cyan is not None:
            rgb[cyan] = rgb[cyan] * 0.4 + np.array([0, 0.9, 1]) * 0.6
        ax.imshow(rgb, aspect=aspect, interpolation="nearest")
        ax.set_title(title, fontsize=10)
        ax.set_xticks([]); ax.set_yticks([])
    sp = R["spacing_mm"]
    shots = []
    # axial: radiological display (patient right on image left): rows = anterior at top
    zlev = {"apex": zs.max() - 8, "upper": int(lung_z0 + 0.78 * (lung_z1 - lung_z0)), "mid": int(lung_z0 + 0.5 * (lung_z1 - lung_z0)),
            "lower": int(lung_z0 + 0.25 * (lung_z1 - lung_z0)), "base": dome["left"] + 4}

    def ax2d(arr, z):          # RAS canonical [x, y, z] -> display rows = -y (anterior up), cols = patient right on the left
        s = arr[:, :, z].T[::-1, :]
        return s if sign_left > 0 else s[:, ::-1]
    fig, axs = plt.subplots(1, 5, figsize=(25, 5.6))
    for axx, (nm, z) in zip(axs, zlev.items()):
        panel(axx, ax2d(hu, z), {n: ax2d(m, z) for n, m in lobes.items()}, ax2d(keep, z), ax2d(eff, z) if eff is not None else None,
              f"axial {nm}: slice {z} (patient R on image left)", sp[1] / sp[0])
    fig.tight_layout(); p = out / "axial_levels.png"; fig.savefig(p, dpi=80); plt.close(fig); shots.append(p.name)

    def cor(arr, y):           # coronal: rows = superior at top, cols = patient right on the left
        s = arr[:, y, :].T[::-1, :]
        return s if sign_left > 0 else s[:, ::-1]

    def sag(arr, x):           # sagittal: rows = superior at top, cols = anterior on the left
        return arr[x, :, :].T[::-1, ::-1]
    ys = int(np.argwhere(lung)[:, 1].mean())
    xr, xl = int(round(cx_r)), int(round(cx_l))
    fig, axs = plt.subplots(1, 3, figsize=(21, 8))
    panel(axs[0], cor(hu, ys), {n: cor(m, ys) for n, m in lobes.items()}, cor(keep, ys), cor(eff, ys) if eff is not None else None, f"coronal through the lung centre (y index {ys})", sp[2] / sp[0])
    panel(axs[1], sag(hu, xr), {n: sag(m, xr) for n, m in lobes.items()}, sag(keep, xr), sag(eff, xr) if eff is not None else None, f"sagittal through the right lung (x index {xr}; anterior left)", sp[2] / sp[1])
    panel(axs[2], sag(hu, xl), {n: sag(m, xl) for n, m in lobes.items()}, sag(keep, xl), sag(eff, xl) if eff is not None else None, f"sagittal through the left lung (x index {xl}; anterior left)", sp[2] / sp[1])
    fig.tight_layout(); p = out / "coronal_sagittal.png"; fig.savefig(p, dpi=80); plt.close(fig); shots.append(p.name)
    # area profile
    fig, axp = plt.subplots(figsize=(9, 4.2))
    zz = np.arange(hu.shape[2])
    axp.plot(zz, ar, color="#3b82f6", lw=2, label="right lung mask"); axp.plot(zz, al, color="#facc15", lw=2, label="left lung mask")
    axp.set_xlabel("axial slice index (inferior -> superior)"); axp.set_ylabel("mask area per slice (cm²)"); axp.legend(frameon=False)
    axp.spines[["top", "right"]].set_visible(False); axp.grid(axis="y", color="#e5e7eb")
    fig.tight_layout(); p = out / "area_profile.png"; fig.savefig(p, dpi=90); plt.close(fig); shots.append(p.name)
    R["images"] = shots
    R["legend"] = "lobe colours as in the viewer (RUL blue, RML orange, RLL pink, LUL yellow, LLL green); red = aerated voxels (< -500 HU) inside the body not covered by any lung, trachea or airway mask (parts > 5 mL); cyan = saved pleural-effusion mask"
    (out / "result.json").write_text(json.dumps(R, indent=1), encoding="utf-8")
    (out / "LOCAL_ONLY_README.txt").write_text("Contains CT images of a public research dataset: local review only. Not sent.\n", encoding="utf-8")
    print(json.dumps({k: R[k] for k in ("coverage", "volumes_ml", "side_check", "uncovered_aerated_total_ml_over_5ml", "uncovered_aerated_parts_over_5ml",
                                         "dense_share_above_minus100_pct", "lobe_mean_hu", "lowest_lung_slice") } | {"effusion": R.get("saved_pleural_effusion_mask_ml")}, indent=1))
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
