"""Case-level investigation of one scan for the emphysema research extension (track EM5: visually subtle disease).

Recomputes everything from the CT and masks (Phase 1 engine definitions) and adds REGIONAL measurements that the
whole-lung number can hide:
  - lobar and craniocaudal-third LAA (per lung), threshold curves -1000..-850 HU per lobe, HU histograms per lobe
  - block analysis: the lung divided into 20 mm cubes; LAA-950 / LAA-910 of each cube with >= 50 % valid lung
    (what fraction of cubes exceed a given local burden; the maximum cube)
  - low-attenuation clusters: connected components (26-connected) below -950 and below -910 HU in the valid lung,
    with size in mm3 and equivalent diameter
The same block and cluster numbers are computed for comparison scans (reader-graded and others) so the case is not read
in isolation. Nothing here makes a diagnosis; no limit is applied to any value.

Figures (radiological display: patient right on image left; head-first numbering as in PACS; orientation checked from
anatomy, liver on the image left of the heart): axial at 3 levels, coronal, sagittal right and left, each plain and with
low-attenuation overlay (< -950 HU and -950..-910 HU), lung window W1500/L-600 and emphysema window W700/L-750.

Usage: .venv/Scripts/python.exe scripts/emphysema_case_study.py --case valid_90006_a_2 --em1 runs/EM1_quant_pilot11_20261221_101538
       [--compare valid_90003_a_2 valid_90002_a_2 valid_90007_a_2 valid_90001_a_1]
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import nibabel as nib  # noqa: E402
import numpy as np  # noqa: E402
from scipy import ndimage  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from lung_ct.agent.conditions import _load  # noqa: E402
from lung_ct.emphysema import densitometry as D  # noqa: E402
from emphysema_quant import LOBE_FILES, sha  # noqa: E402

BLOCK_MM = 20.0
BLUE, RED, YEL, INK, INK2 = "#257de0", "#ec4647", "#f2a600", "#191919", "#666666"
NAMES = {"RUL": "Right upper", "RML": "Right middle", "RLL": "Right lower", "LUL": "Left upper", "LLL": "Left lower"}


def load_case(cid: str, run: str):
    qc = json.loads((ROOT / "runs" / run / "qc.json").read_text(encoding="utf-8"))
    img0 = nib.load(str(ROOT / qc["ct"]["file"]))
    seg = ROOT / "data" / "derived" / cid / "segmentation"
    lobes0 = {k: _load(seg, rel, img0) for k, rel in LOBE_FILES.items()}
    aw0 = _load(seg, "lung_vessels/lung_airways", img0)
    # canonical RAS for display and regional work (nearest-neighbour safe: pure axis permutation / flip, no resampling)
    img = nib.as_closest_canonical(img0)
    ornt = nib.orientations.ornt_transform(nib.orientations.io_orientation(img0.affine), nib.orientations.io_orientation(img.affine))
    re = lambda a: None if a is None else nib.orientations.apply_orientation(a, ornt).astype(bool)
    hu = np.asanyarray(img.dataobj).astype(np.int16)
    lobes = {k: re(v) for k, v in lobes0.items()}
    aw = re(aw0)
    liver = re(_load(seg, "total/liver", img0))
    heart = re(_load(seg, "total/heart", img0))
    sp = np.array(img.header.get_zooms()[:3], float)
    return qc, img, hu, lobes, aw, liver, heart, sp


def regional(hu, lobes, aw, sp):
    d = D.measure(hu, lobes, aw, sp, tuple(range(-1000, -845, 5)))
    masks = d.pop("masks")
    valid = masks["valid"]
    lab = np.zeros(hu.shape, np.uint8)
    for i, k in enumerate(D.LOBES, 1):
        if lobes[k] is not None:
            lab[lobes[k] & valid & (lab == 0)] = i
    # edge band removed by the 1-voxel erosion (outside the dilated airway mask): juxtapleural lucencies would sit here
    lung = np.any([m for m in lobes.values() if m is not None], axis=0)
    st6 = ndimage.generate_binary_structure(3, 1)
    awd = ndimage.binary_dilation(aw, structure=st6) if aw is not None else np.zeros_like(lung)
    ring = lung & ~ndimage.binary_erosion(lung, structure=st6) & ~awd
    inaw = lung & awd
    edge = {"edge_band_voxels": int(ring.sum()), "edge_band_laa950_pct": round(100 * float((hu[ring] < -950).mean()), 3) if ring.any() else None,
            "edge_band_laa910_pct": round(100 * float((hu[ring] < -910).mean()), 3) if ring.any() else None,
            "airway_zone_voxels_in_lung": int(inaw.sum()), "airway_zone_lt950_voxels": int((hu[inaw] < -950).sum()),
            "valid_lt950_voxels": int((hu[valid] < -950).sum()), "edge_band_lt950_voxels": int((hu[ring] < -950).sum())}
    # craniocaudal thirds per lung (RAS: axis 2 = superior)
    thirds = {}
    for side, ks in (("right", ("RUL", "RML", "RLL")), ("left", ("LUL", "LLL"))):
        m = np.isin(lab, [D.LOBES.index(k) + 1 for k in ks])
        zs = np.where(m.any(axis=(0, 1)))[0]
        if zs.size == 0:
            continue
        edges = np.linspace(zs.min(), zs.max() + 1, 4)
        for j, name in enumerate(("lower", "middle", "upper")):
            mm = m.copy()
            mm[:, :, :int(edges[j])] = False
            mm[:, :, int(edges[j + 1]):] = False
            v = hu[mm]
            thirds[f"{side}_{name}_third"] = {"voxels": int(v.size), "laa950_pct": round(100 * float((v < -950).mean()), 3) if v.size else None,
                                             "laa910_pct": round(100 * float((v < -910).mean()), 3) if v.size else None,
                                             "perc15_hu": round(float(np.percentile(v, 15)), 1) if v.size else None}
    # 20 mm blocks
    n = [max(1, int(round(BLOCK_MM / s))) for s in sp]
    blocks = []
    for i in range(0, hu.shape[0], n[0]):
        for j in range(0, hu.shape[1], n[1]):
            for k in range(0, hu.shape[2], n[2]):
                vm = valid[i:i + n[0], j:j + n[1], k:k + n[2]]
                c = int(vm.sum())
                if c < 0.5 * vm.size:
                    continue
                v = hu[i:i + n[0], j:j + n[1], k:k + n[2]][vm]
                lb = lab[i:i + n[0], j:j + n[1], k:k + n[2]][vm]
                blocks.append({"ijk": [i, j, k], "lobe": D.LOBES[int(np.bincount(lb, minlength=6)[1:].argmax())],
                               "laa950": 100 * float((v < -950).mean()), "laa910": 100 * float((v < -910).mean())})
    b950 = np.array([b["laa950"] for b in blocks])
    b910 = np.array([b["laa910"] for b in blocks])
    top = sorted(blocks, key=lambda b: -b["laa950"])[:5]
    blk = {"block_mm": BLOCK_MM, "block_voxels": n, "blocks": len(blocks),
           "laa950_block_max": round(float(b950.max()), 3) if b950.size else None,
           "laa950_block_p95": round(float(np.percentile(b950, 95)), 3) if b950.size else None,
           "blocks_laa950_ge_1pct": int((b950 >= 1).sum()), "blocks_laa950_ge_5pct": int((b950 >= 5).sum()),
           "laa910_block_max": round(float(b910.max()), 3) if b910.size else None,
           "blocks_laa910_ge_10pct": int((b910 >= 10).sum()),
           "top5_blocks_by_laa950": [{**b, "laa950": round(b["laa950"], 2), "laa910": round(b["laa910"], 2),
                                      "centre_ras_mm": None} for b in top]}
    # clusters
    vml = float(np.prod(sp))
    cl = {}
    for t in (-950, -910):
        lab_c, nc = ndimage.label((hu < t) & valid, structure=np.ones((3, 3, 3)))
        sizes = np.bincount(lab_c.ravel())[1:] * vml if nc else np.array([])
        eqd = (6 * sizes / np.pi) ** (1 / 3) if sizes.size else sizes
        cl[str(t)] = {"clusters": int(nc), "clusters_eqdiam_ge_3mm": int((eqd >= 3).sum()), "clusters_eqdiam_ge_5mm": int((eqd >= 5).sum()),
                      "clusters_eqdiam_ge_10mm": int((eqd >= 10).sum()), "largest_mm3": round(float(sizes.max()), 1) if sizes.size else 0.0,
                      "largest_eqdiam_mm": round(float(eqd.max()), 2) if eqd.size else 0.0,
                      "per_litre_eqdiam_ge_3mm": round(float((eqd >= 3).sum()) / (valid.sum() * vml / 1e6), 2)}
    return d, valid, lab, thirds, blk, cl, edge


def win(a, w, l):
    return np.clip((a - (l - w / 2)) / w, 0, 1)


def figures(cid, hu, valid, lab, liver, heart, sp, d, out):
    files = []
    # display orientation is decided from anatomy, not from the axis convention: liver (patient right) on the image left of the heart
    z_lh = [z for z in range(hu.shape[2]) if liver is not None and heart is not None and liver[:, :, z].any() and heart[:, :, z].any()]
    if not z_lh:
        raise SystemExit("no slice with liver and heart: cannot check display orientation")
    z = z_lh[len(z_lh) // 2]
    lx, hx = ndimage.center_of_mass(liver[:, :, z])[0], ndimage.center_of_mass(heart[:, :, z])[0]

    def disp_ax(a2):       # a2[x, y] -> rows anterior->posterior, columns patient right on image left
        im = a2.T[::-1, :]  # rows: y descending = anterior at top
        return im if not flip_x else im[:, ::-1]
    # column index = x; liver (patient right) must appear on the image left of the heart
    flip_x = not (lx < hx)
    check = {"slice_z": int(z), "liver_x": round(lx, 1), "heart_x": round(hx, 1), "flipped_columns": bool(flip_x),
             "rule": "liver (patient right) shown on the image left of the heart"}
    extent_ax = (0, hu.shape[0] * sp[0], hu.shape[1] * sp[1], 0)

    def disp_cor(a2):      # a2[x, z] -> rows superior->inferior, columns as axial
        im = a2.T[::-1, :]
        return im if not flip_x else im[:, ::-1]

    def disp_sag(a2):      # a2[y, z] -> rows superior->inferior, columns anterior on the image left
        return a2.T[::-1, ::-1]
    lung_any = lab > 0
    zs = np.where(lung_any.any(axis=(0, 1)))[0]
    nz = hu.shape[2]
    levels = {"upper zone": int(zs.min() + 0.8 * (zs.max() - zs.min())), "middle zone": int(zs.min() + 0.5 * (zs.max() - zs.min())),
              "lower zone": int(zs.min() + 0.2 * (zs.max() - zs.min()))}
    ycen = int(np.round(ndimage.center_of_mass(lung_any)[1]))
    rx = [x for x in range(hu.shape[0]) if np.isin(lab[x], [1, 2, 3]).any()]
    lx_ = [x for x in range(hu.shape[0]) if np.isin(lab[x], [4, 5]).any()]
    xr, xl = int(np.median(rx)), int(np.median(lx_))
    views = [(f"Axial, {k} (image {nz - zz} of {nz}, head-first)", disp_ax(hu[:, :, zz]), disp_ax(valid[:, :, zz]), (hu.shape[0] * sp[0], hu.shape[1] * sp[1]))
             for k, zz in levels.items()]
    views.append(("Coronal through the lung centre", disp_cor(hu[:, ycen, :]), disp_cor(valid[:, ycen, :]), (hu.shape[0] * sp[0], nz * sp[2])))
    views.append(("Sagittal, right lung", disp_sag(hu[xr, :, :]), disp_sag(valid[xr, :, :]), (hu.shape[1] * sp[1], nz * sp[2])))
    views.append(("Sagittal, left lung", disp_sag(hu[xl, :, :]), disp_sag(valid[xl, :, :]), (hu.shape[1] * sp[1], nz * sp[2])))
    for wname, (w, l) in {"lung_W1500_L-600": (1500, -600), "emphysema_W700_L-750": (700, -750)}.items():
        fig, axs = plt.subplots(len(views), 2, figsize=(10, 4.6 * len(views)))
        for r, (title, im, vm, (wmm, hmm)) in enumerate(views):
            ext = (0, wmm, hmm, 0)
            g = win(im.astype(float), w, l)
            axs[r, 0].imshow(g, cmap="gray", extent=ext, interpolation="nearest")
            rgb = np.dstack([g, g, g])
            lo = vm & (im < -950)
            mid = vm & (im >= -950) & (im < -910)
            rgb[mid] = [0.95, 0.65, 0.0]
            rgb[lo] = [0.93, 0.27, 0.28]
            axs[r, 1].imshow(rgb, extent=ext, interpolation="nearest")
            axs[r, 0].set_title(f"{title}: plain", fontsize=9, color=INK)
            axs[r, 1].set_title(f"overlay: red < -950 HU ({int(lo.sum())} px), amber -950..-910 HU ({int(mid.sum())} px)", fontsize=8, color=INK)
            for a in axs[r]:
                a.set_xticks([])
                a.set_yticks([])
                bb = dict(boxstyle="square,pad=0.15", fc="black", ec="none")
                lft, rgt = ("A", "P") if "Sagittal" in title else ("R", "L")
                a.text(0.01, 0.5, lft, transform=a.transAxes, color="w", fontsize=9, va="center", ha="left", bbox=bb)
                a.text(0.99, 0.5, rgt, transform=a.transAxes, color="w", fontsize=9, va="center", ha="right", bbox=bb)
                a.text(0.5, 0.99, "S" if "Axial" not in title else "A", transform=a.transAxes, color="w", fontsize=9, ha="center", va="top", bbox=bb)
        fig.suptitle(f"{cid}: window {wname.replace('_', ' ')}\nOverlay only inside the valid lung region (eroded lobes minus airways).\n"
                     "The reader's finding is NOT marked: its location is unverified.", fontsize=9, color=INK)
        fig.tight_layout(rect=(0, 0, 1, 0.975))
        f = out / f"{cid}_views_{wname}.png"
        fig.savefig(f, dpi=110)
        plt.close(fig)
        files.append(f.name)
    # histograms per lobe (small multiples) + threshold curves per lobe
    R = d["regions"]
    fig, axs = plt.subplots(2, 6, figsize=(16, 6), sharex="row")
    edges = np.arange(-1100, -500, 10)
    regs = [k for k in D.LOBES] + ["lung"]
    for c, k in enumerate(regs):
        m = valid & (lab == D.LOBES.index(k) + 1) if k != "lung" else valid
        h, _ = np.histogram(hu[m], bins=edges)
        a = axs[0, c]
        a.bar(edges[:-1], 100 * h / max(h.sum(), 1), width=9, color=BLUE, align="edge")
        for t, s, ha in ((-950, "-950 ", "right"), (-910, " -910", "left")):
            a.axvline(t, color=INK2, lw=1, ls="--")
            a.text(t, a.get_ylim()[1] * 0.95, s, fontsize=7, color=INK2, ha=ha)
        a.set_title(f"{NAMES.get(k, 'Whole lung')}\nPerc15 {R[k]['perc15_hu']} HU", fontsize=9, color=INK)
        a.set_xlabel("HU", fontsize=8)
        a.tick_params(labelsize=7)
        if c == 0:
            a.set_ylabel("% of voxels per 10 HU", fontsize=8)
        ts = sorted(int(t) for t in R[k]["laa_pct"])
        b = axs[1, c]
        b.plot(ts, [R[k]["laa_pct"][str(t)] for t in ts], color=BLUE, lw=2)
        b.set_yscale("log")
        b.axvline(-950, color=INK2, lw=1, ls="--")
        b.set_xlabel("threshold (HU)", fontsize=8)
        b.tick_params(labelsize=7)
        b.set_title(f"LAA-950 {R[k]['laa_pct']['-950']} %, LAA-910 {R[k]['laa_pct']['-910']} %", fontsize=8, color=INK)
        if c == 0:
            b.set_ylabel("% of region below threshold (log)", fontsize=8)
        for s in ("top", "right"):
            a.spines[s].set_visible(False)
            b.spines[s].set_visible(False)
    fig.suptitle(f"{cid}: HU histogram (top) and threshold sensitivity curve (bottom) per lobe, valid lung region", fontsize=10, color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    f = out / f"{cid}_histograms_threshold_curves.png"
    fig.savefig(f, dpi=110)
    plt.close(fig)
    files.append(f.name)
    return files, check


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--case", required=True)
    ap.add_argument("--em1", required=True, type=Path)
    ap.add_argument("--compare", nargs="*", default=[])
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    em1 = a.em1 if a.em1.is_absolute() else ROOT / a.em1
    out = ROOT / "runs" / f"EM5_case_{a.case}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    out.mkdir(parents=True)
    t0 = datetime.now(timezone.utc)
    res, inputs = {}, {}
    for cid in [a.case, *a.compare]:
        rec = json.loads((em1 / "scans" / f"{cid}.json").read_text(encoding="utf-8"))
        qc, img, hu, lobes, aw, liver, heart, sp = load_case(cid, rec["agent_run"])
        d, valid, lab, thirds, blk, cl, edge = regional(hu, lobes, aw, sp)
        same = d["regions"]["lung"]["laa_pct"]["-950"] == rec["densitometry"]["regions"]["lung"]["laa_pct"]["-950"]
        res[cid] = {"em1_whole_lung_matches_recomputation": bool(same), "status": rec["status"], "reasons": [r["code"] for r in rec["reasons"]],
                    "acquisition": rec["acquisition"], "lung_unreduced": d["lung_unreduced"], "exclusions": d["exclusions"],
                    "lobes": {k: {x: d["regions"][k][x] for x in ("voxels", "volume_ml", "mean_hu", "median_hu", "perc15_hu")} |
                              {"laa950_pct": d["regions"][k]["laa_pct"]["-950"], "laa910_pct": d["regions"][k]["laa_pct"]["-910"],
                               "laa930_pct": d["regions"][k]["laa_pct"]["-930"]} for k in [*D.LOBES, "upper", "lower", "lung"]},
                    "thirds": thirds, "blocks": blk, "clusters": cl, "edge_and_airway_zone": edge,
                    "reference_context": rec["reference_context_not_used_in_calculation"]}
        inputs[cid] = {"ct_sha256": sha(ROOT / qc["ct"]["file"])}
        if cid == a.case:
            files, check = figures(cid, hu, valid, lab, liver, heart, sp, d, out)
            res[cid]["figures"] = files
            res[cid]["display_orientation_check"] = check
            curve = [{"region": k, "threshold_hu": int(t), "laa_pct": v} for k in [*D.LOBES, "lung"] for t, v in d["regions"][k]["laa_pct"].items()]
            with open(out / f"{cid}_threshold_curve_by_lobe.csv", "w", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, ["region", "threshold_hu", "laa_pct"])
                w.writeheader()
                w.writerows(curve)
        print(f"[{cid}] LAA-950 {d['regions']['lung']['laa_pct']['-950']} %, block max {blk['laa950_block_max']} %, "
              f"clusters<-950 >=3mm {cl['-950']['clusters_eqdiam_ge_3mm']}, <-910 >=5mm {cl['-910']['clusters_eqdiam_ge_5mm']}", flush=True)
        del hu, lobes, aw, valid, lab
    (out / "case_study.json").write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")
    with open(out / "comparison_table.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["case", "reference_context", "kernel", "noise_sd_hu", "lung_ml", "median_hu", "laa950_pct", "laa910_pct", "perc15_hu",
                    "upper_laa950", "lower_laa950", "max_lobe_laa950", "block_max_laa950", "blocks_laa950_ge_1pct", "blocks",
                    "clusters_lt950_ge3mm_per_L", "clusters_lt910_ge5mm", "largest_lt950_eqdiam_mm"])
        for cid, r in res.items():
            rc = r["reference_context"]
            ref = "; ".join(f"{g['reader']}: {g['grade']}" + (f" ({g['severity']})" if g["severity"] else "") for g in rc["reader_grades"]) or "no reader grade"
            L = r["lobes"]
            w.writerow([cid, f"report label {rc['ctrate_report_label_emphysema']}; {ref}", r["acquisition"]["kernel_class"], r["acquisition"]["noise_sd_hu"],
                        r["lung_unreduced"]["volume_ml"], r["lung_unreduced"]["median_hu"], L["lung"]["laa950_pct"], L["lung"]["laa910_pct"], L["lung"]["perc15_hu"],
                        L["upper"]["laa950_pct"], L["lower"]["laa950_pct"], max(L[k]["laa950_pct"] or 0 for k in D.LOBES), r["blocks"]["laa950_block_max"],
                        r["blocks"]["blocks_laa950_ge_1pct"], r["blocks"]["blocks"], r["clusters"]["-950"]["per_litre_eqdiam_ge_3mm"],
                        r["clusters"]["-910"]["clusters_eqdiam_ge_5mm"], r["clusters"]["-950"]["largest_eqdiam_mm"]])
    man = {"run_id": out.name, "purpose": "EM5 case-level investigation (visually subtle disease track); descriptive, no diagnosis, no limits applied",
           "command": " ".join(sys.argv), "started_utc": t0.isoformat(), "finished_utc": datetime.now(timezone.utc).isoformat(), "em1_run": str(em1.relative_to(ROOT)),
           "inputs": inputs, "code_sha256": {p: sha(ROOT / p) for p in ["scripts/emphysema_case_study.py", "src/lung_ct/emphysema/densitometry.py"]},
           "note": "Reader location of the abnormality is not available beyond the reader's comment; any region shown is NOT a verified location."}
    (out / "run_manifest.json").write_text(json.dumps(man, indent=2), encoding="utf-8")
    print(f"-> {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
