"""Parenchyma measurement-mask feasibility run (PQ1): methods A-D on up to six eligible development scans (CPU, core env).

Uses only saved CT volumes and saved TotalSegmentator masks; runs no segmentation and no model. Selection, methods and the
research criterion are frozen in configs/parenchyma_feasibility_v1.json. Patient ids are written ONLY to
<run>/_study_team_only/; every other output uses random research codes (PQ-xx) and counts.

Usage: .venv/Scripts/python.exe scripts/parenchyma_feasibility.py [--config configs/parenchyma_feasibility_v1.json] [--no-screens]
Writes runs/PQ1_parenchyma_feasibility_<time>/.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import subprocess
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import nibabel as nib
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from lung_ct.emphysema import densitometry as D  # noqa: E402
from lung_ct.parenchyma import eligibility as E  # noqa: E402
from lung_ct.parenchyma import methods as M  # noqa: E402

CMP_KEYS = ("voxels", "volume_ml", "mean_hu", "median_hu", "perc15_hu", "laa950_le_pct")


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def load_mask(seg: Path, rel: str, ref) -> np.ndarray | None:
    p = seg / f"{rel}.nii.gz"
    if not p.exists():
        return None
    img = nib.load(str(p))
    if img.shape != ref.shape or not np.allclose(img.affine, ref.affine, atol=1e-3):
        raise ValueError(f"{rel} is not on the CT grid")
    return np.asanyarray(img.dataobj) > 0


def stratum(p: float, strata: dict) -> str | None:
    for name, (lo, hi) in strata.items():
        if (lo is None or p >= lo) and (hi is None or p < hi):
            return name
    return None


def draw_order(frame: list[dict], strata: dict, seed: int) -> dict[str, list[dict]]:
    """Per stratum, candidates in seeded random order (one scan per patient, seeded)."""
    rng = np.random.default_rng(seed)
    by_pat: dict[str, list[dict]] = {}
    for r in sorted(frame, key=lambda r: r["case"]):
        by_pat.setdefault(r["patient"], []).append(r)
    one = [rows[int(rng.integers(len(rows)))] for _, rows in sorted(by_pat.items())]
    out = {}
    for k, name in enumerate(strata):
        cand = sorted([r for r in one if stratum(float(r["proxy_laa950_pct"]), strata) == name], key=lambda r: r["case"])
        perm = np.random.default_rng(seed + 1 + k).permutation(len(cand))
        out[name] = [cand[i] for i in perm]
    return out


def reliability(lobes: dict, structs: dict) -> list[str]:
    bad = [f"lobe {n} empty" for n, m in lobes.items() if m is None or not m.any()]
    lung = np.any([m for m in lobes.values() if m is not None], axis=0)
    for k in ("airway_lumen", "pulmonary_arteries", "pulmonary_veins"):
        m = structs.get(k)
        if m is None or not (m & lung).any():
            bad.append(f"{k} empty inside the lung")
    return bad


def geometry(img, hu: np.ndarray, lung: np.ndarray) -> dict:
    aff = img.affine
    sp = np.sqrt((aff[:3, :3] ** 2).sum(axis=0))
    off = aff[:3, :3] - np.diag(np.diag(aff[:3, :3]))
    lv = hu[lung]
    return {"shape": list(img.shape), "spacing_mm": [round(float(s), 4) for s in sp], "orientation": "".join(nib.orientations.aff2axcodes(aff)),
            "axis_aligned": bool(np.allclose(off, 0, atol=1e-4)), "dtype_on_disk": str(img.get_data_dtype()),
            "scl_slope": None if img.dataobj.slope is None else float(img.dataobj.slope), "scl_inter": None if img.dataobj.inter is None else float(img.dataobj.inter),
            "hu_min": int(hu.min()), "hu_max": int(hu.max()), "lung_voxels_exactly_minus_1024": int((lv == -1024).sum()),
            "lung_voxels_below_minus_1100": int((lv < -1100).sum()), "voxel_ml": round(float(np.prod(sp)) / 1000.0, 8),
            "n_voxels_volume": int(np.prod(img.shape))}


def screens(img, hu, idx, structs, masks, out_png: Path, code: str) -> dict:
    """Local QC figure: axial (centroid and 70 % height), coronal and sagittal through the lung centroid, CT | CT + masks."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap
    ras = nib.as_closest_canonical(img)
    ornt = nib.orientations.ornt_transform(nib.orientations.io_orientation(img.affine), nib.orientations.io_orientation(ras.affine))
    to_ras = lambda a: nib.orientations.apply_orientation(a, ornt)
    H = to_ras(hu)
    lab = np.zeros(hu.shape, np.uint8)            # 1 airway, 2 artery, 3 vein, 4 mediastinal, 5 below -950 in method C
    lab[(structs.get("trachea") if structs.get("trachea") is not None else False) | (structs.get("aorta") if structs.get("aorta") is not None else False) | (structs.get("heart") if structs.get("heart") is not None else False)] = 4
    lab[structs["pulmonary_veins"]] = 3
    lab[structs["pulmonary_arteries"]] = 2
    lab[structs["airway_lumen"] | structs["airway_wall"]] = 1
    lab[masks["C"] & (hu < -950)] = 5
    L, LUNG = to_ras(lab), to_ras(idx > 0)
    sp = np.sqrt((ras.affine[:3, :3] ** 2).sum(axis=0))
    zz = np.where(LUNG.any(axis=(0, 1)))[0]
    c = np.round(np.argwhere(LUNG).mean(0)).astype(int)
    z70 = int(zz.min() + 0.7 * (zz.max() - zz.min()))
    views = [("axial, lung centroid", "ax", int(c[2])), ("axial, 70 % of lung height", "ax", z70), ("coronal, lung centroid", "co", int(c[1])), ("sagittal, lung centroid", "sa", int(c[0]))]

    def cut(a, v, k):     # radiological display: patient right on image left, anterior / superior up
        if v == "ax":
            return a[:, :, k].T[::-1, ::-1], sp[1] / sp[0], ("A", "P", "R", "L")
        if v == "co":
            return a[:, k, :].T[::-1, ::-1], sp[2] / sp[0], ("S", "I", "R", "L")
        return a[k, :, :].T[::-1, ::-1], sp[2] / sp[1], ("S", "I", "A", "P")
    cmap = ListedColormap([(0, 0, 0, 0), (0.30, 0.69, 0.29, 0.75), (0.89, 0.10, 0.11, 0.75), (0.22, 0.49, 0.72, 0.75), (0.60, 0.31, 0.64, 0.55), (1.0, 0.62, 0.0, 0.8)])
    fig, axs = plt.subplots(len(views), 2, figsize=(12, 6 * len(views)))
    for r, (title, v, k) in enumerate(views):
        ct, asp, (top, bot, lft, rgt) = cut(H, v, k)
        lb, _, _ = cut(L, v, k)
        lu, _, _ = cut(LUNG, v, k)
        for j in range(2):
            ax = axs[r, j]
            ax.imshow(np.clip((ct + 1350.0) / 1500.0, 0, 1), cmap="gray", aspect=asp, interpolation="nearest")
            if j:
                ax.imshow(lb, cmap=cmap, vmin=0, vmax=5, aspect=asp, interpolation="nearest")
                ax.contour(lu, levels=[0.5], colors="white", linewidths=0.6)
            ax.set_title(f"{code} {title} {'(CT, W1500/L-600)' if j == 0 else '(masks)'}", fontsize=9)
            ax.set_xticks([]); ax.set_yticks([])
            for t, xy in ((top, (0.5, 0.97)), (bot, (0.5, 0.01)), (lft, (0.01, 0.5)), (rgt, (0.97, 0.5))):
                ax.text(*xy, t, transform=ax.transAxes, color="yellow", fontsize=9, ha="center", va="center")
    fig.text(0.5, 0.005, "green airway lumen+wall | red pulmonary arteries | blue pulmonary veins | purple trachea/aorta/heart | amber below -950 HU in method C | white lung outline. "
             "Local QC only. TotalSegmentator 2.18.0 masks (saved).", ha="center", fontsize=8)
    fig.tight_layout(rect=(0, 0.01, 1, 1))
    fig.savefig(out_png, dpi=90)
    plt.close(fig)
    return {"png": out_png.name, "slices_ras": {"axial_centroid": int(c[2]), "axial_70pct": z70, "coronal": int(c[1]), "sagittal": int(c[0])}}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config", default="configs/parenchyma_feasibility_v1.json")
    ap.add_argument("--no-screens", action="store_true")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    cfg_path = ROOT / args.config
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    sel_cfg = cfg["selection"]
    t0 = datetime.now(timezone.utc)
    out = ROOT / "runs" / f"PQ1_parenchyma_feasibility_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    priv = out / "_study_team_only"
    (out / "cases").mkdir(parents=True)
    priv.mkdir()
    (priv / "screens").mkdir()

    # 1. protected patients (ids stay in memory / _study_team_only)
    cats = E.collect(ROOT, cfg["protected_sources"])
    protected = set().union(*cats.values())
    # 2. frame
    rows = list(csv.DictReader(open(ROOT / sel_cfg["frame"], encoding="utf-8")))
    f = sel_cfg["frame_filters"]
    seg_root = ROOT / "data" / "derived"
    need = list(cfg["lobes"].values()) + list(cfg["structures"].values())
    flow = Counter(pool_rows=len(rows))
    frame = []
    for r in rows:
        if not r["seg_mode"].startswith(f["seg_mode_startswith"]):
            continue
        flow["full_mode_masks"] += 1
        if not (r["qc_status"] == f["qc_status"] and r["hu_valid"] == f["hu_valid"] and r["laterality_verified"] == f["laterality_verified"]
                and r["coverage_cut"] == f["coverage_cut"] and r["lobes_missing"] == f["lobes_missing"] and r["proxy_laa950_pct"] not in ("", None)):
            continue
        flow["qc_and_coverage_ok"] += 1
        r["patient"] = E.patient_of(r["case"])
        if r["patient"] in protected:
            flow["removed_protected"] += 1
            continue
        if not all((seg_root / r["case"] / "segmentation" / f"{rel}.nii.gz").exists() for rel in need):
            flow["removed_masks_missing"] += 1
            continue
        frame.append(r)
    flow["eligible_scans"] = len(frame)
    flow["eligible_patients"] = len({r["patient"] for r in frame})
    order = draw_order(frame, sel_cfg["strata_pct"], int(sel_cfg["seed"]))
    stratum_sizes = {k: len(v) for k, v in order.items()}
    kernel_by_stratum = {k: dict(Counter(r["kernel_class"].split(" ")[0] for r in v)) for k, v in order.items()}

    # 3. draw with reliability check
    code_rng = np.random.default_rng(int(sel_cfg["seed"]) + 99)
    codes = [f"PQ-{c:02d}" for c in code_rng.permutation(np.arange(1, 100))[:sel_cfg["n_max"]]]
    picked, replacements, loaded = [], [], {}
    for name, cand in order.items():
        got, tried = [], set()
        for want in ("soft", "sharp"):
            pool = [r for r in cand if r["kernel_class"].startswith(want) and r["case"] not in tried] or [r for r in cand if r["case"] not in tried]
            for r in pool:
                tried.add(r["case"])
                seg = seg_root / r["case"] / "segmentation"
                man = json.loads((seg / "seg_manifest.json").read_text(encoding="utf-8"))
                ct_path = Path(man["ct_file"]) if Path(man["ct_file"]).is_absolute() else ROOT / man["ct_file"]
                img = nib.load(str(ct_path))
                try:
                    lobes = {k: load_mask(seg, rel, img) for k, rel in cfg["lobes"].items()}
                    structs = {k: load_mask(seg, rel, img) for k, rel in cfg["structures"].items()}
                    bad = reliability(lobes, structs)
                except ValueError as e:
                    bad = [str(e)]
                if bad:
                    replacements.append({"stratum": name, "kernel_wanted": want, "reasons": bad, "case": r["case"]})
                    continue
                got.append(r)
                loaded[r["case"]] = (img, ct_path, lobes, structs, man)
                break
        picked += [(name, r) for r in got]
    sel_rows = []
    for (name, r), code in zip(picked, codes):
        sel_rows.append({"code": code, "case": r["case"], "patient": r["patient"], "stratum": name, "kernel_class": r["kernel_class"],
                         "proxy_laa950_pct": r["proxy_laa950_pct"], "z_spacing_mm": r["z_spacing_mm"], "manufacturer": r["manufacturer"]})
    with open(priv / "selection_and_codes.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, list(sel_rows[0].keys()) if sel_rows else ["code"])
        w.writeheader(); w.writerows(sel_rows)
    (priv / "replacements.json").write_text(json.dumps(replacements, indent=1), encoding="utf-8")
    (priv / "protected_counts_by_category.json").write_text(json.dumps({k: len(v) for k, v in cats.items()}, indent=1), encoding="utf-8")

    # 4. measure
    long_rows, cmp_rows, failures, inputs, qc_all = [], [], [], {}, {}
    for s in sel_rows:
        code, cid = s["code"], s["case"]
        t = time.time()
        try:
            img, ct_path, lobes, structs, man = loaded[cid]
            ct_sha = sha(ct_path)
            if man.get("ct_sha256") and ct_sha != man["ct_sha256"]:
                raise RuntimeError("CT differs from the file the masks were made from")
            hu = np.asanyarray(img.dataobj)
            if not np.issubdtype(hu.dtype, np.integer):
                if not np.all(np.mod(hu, 1) == 0):
                    raise RuntimeError("non-integer HU values; refusing implicit cast")
                hu = hu.astype(np.int16)
            spacing = np.sqrt((img.affine[:3, :3] ** 2).sum(axis=0))
            idx, n_lobe_ov = M.lobe_index(lobes, hu.shape)
            res = M.measure_methods(hu, idx, structs, spacing, cfg["thresholds_hu"], cfg["research_criterion"])
            frozen = D.measure(hu, lobes, structs["airway_lumen"], spacing, cfg["thresholds_hu"])
            fz_masks = frozen.pop("masks")
            eq = bool(np.array_equal(fz_masks["valid"], res["_masks"]["B"])) and all(
                res["methods"]["B"][reg][k] == frozen["regions"][reg][k] for reg in list(D.LOBES) + ["lung"] for k in CMP_KEYS) and all(
                res["methods"]["B"][reg]["laa_pct"] == frozen["regions"][reg]["laa_pct"] for reg in list(D.LOBES) + ["lung"])
            if not eq:
                raise RuntimeError("method B differs from the frozen densitometry.measure")
            geo = geometry(img, hu, idx > 0)
            qc = M.segmentation_qc(hu, idx, structs, res["_parts"], res["voxel_ml"])
            qc.update(lobe_overlap_voxels=n_lobe_ov, frozen_method_b_identical=eq,
                      method_mask_voxels={m: int(res["_masks"][m].sum()) for m in M.METHODS})
            scr = None
            if not args.no_screens:
                scr = screens(img, hu, idx, structs, res["_masks"], priv / "screens" / f"{code}_qc.png", code)
            for m in M.METHODS:
                for reg, v in res["methods"][m].items():
                    long_rows.append({"code": code, "method": m, "region": reg, **{k: v.get(k) for k in (
                        "segmented_volume_ml", "voxels", "volume_ml", "removed_ml", "erosion_ml", "airway_ml", "vessel_ml", "mediastinal_ml",
                        "airway_any_ml", "vessel_any_ml", "airway_vessel_overlap_ml", "n_below_950", "mean_hu", "median_hu", "sd_hu", "perc15_hu")},
                        "lav950_ml": v["lav_ml"]["-950"], "laa950_pct": v["laa_pct"]["-950"], "laa910_pct": v["laa_pct"]["-910"], "laa950_le_pct": v["laa950_le_pct"],
                        "research_classification": v.get("research_classification", ""),
                        "checks_ok": v["attribution_adds_up"] and v["measured_plus_removed_equals_segmented"]})
            for reg in list(D.LOBES) + ["lung"]:
                L = {m: res["methods"][m][reg]["laa_pct"]["-950"] for m in M.METHODS}
                row = {"code": code, "stratum": s["stratum"], "kernel": s["kernel_class"].split(" ")[0], "region": reg, **{f"laa950_{m}": L[m] for m in M.METHODS}}
                for a, b in (("B", "A"), ("C", "A"), ("D", "B"), ("D", "A"), ("C", "B")):
                    if L[a] is not None and L[b] is not None:
                        row[f"d_{a}_minus_{b}"] = round(L[a] - L[b], 3)
                        row[f"rel_{a}_vs_{b}_pct"] = round(100.0 * (L[a] - L[b]) / L[b], 2) if L[b] else None
                if reg == "lung":
                    cl = {m: res["methods"][m]["lung"]["research_classification"] for m in M.METHODS}
                    row.update({f"class_{m}": cl[m] for m in M.METHODS}, crosses_criterion_between_methods=len(set(cl.values())) > 1)
                cmp_rows.append(row)
            rec = {"code": code, "stratum": s["stratum"], "kernel_class": s["kernel_class"], "z_spacing_mm": s["z_spacing_mm"], "geometry": geo,
                   "segmentation_qc": qc, "screens": scr, "methods": res["methods"], "frozen_definitions": frozen["definitions"],
                   "timing_s": round(time.time() - t, 1)}
            (out / "cases" / f"{code}.json").write_text(json.dumps(rec, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)), encoding="utf-8")
            qc_all[code] = qc
            inputs[cid] = {"ct": str(ct_path), "ct_sha256": ct_sha, "masks_sha256": {rel: sha(seg_root / cid / "segmentation" / f"{rel}.nii.gz") for rel in need},
                           "seg_run": man.get("run_id"), "totalsegmentator": (man.get("provenance") or {}).get("packages", {}).get("TotalSegmentator")}
            print(f"[{code}] A {res['methods']['A']['lung']['laa_pct']['-950']} | B {res['methods']['B']['lung']['laa_pct']['-950']} | "
                  f"C {res['methods']['C']['lung']['laa_pct']['-950']} | D {res['methods']['D']['lung']['laa_pct']['-950']} % LAA-950 ({rec['timing_s']} s)", flush=True)
            del hu, idx, res, frozen, fz_masks
        except Exception as e:  # reported, never dropped
            failures.append({"code": code, "error": f"{type(e).__name__}: {e}"})
            print(f"[{code}] FAILED: {e}", flush=True)

    def wcsv(name, rows_):
        if rows_:
            keys = list(dict.fromkeys(k for r in rows_ for k in r))
            with open(out / name, "w", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, keys, restval="")
                w.writeheader(); w.writerows(rows_)
    wcsv("results_long.csv", long_rows)
    wcsv("laa950_comparison.csv", cmp_rows)
    (out / "selection_flow.json").write_text(json.dumps({"flow": dict(flow), "protected_patients_total": len(protected),
                                                         "protected_by_category": {k: len(v) for k, v in cats.items()},
                                                         "eligible_by_stratum": stratum_sizes, "eligible_kernel_by_stratum": kernel_by_stratum,
                                                         "selected": len(sel_rows), "selected_by_stratum": dict(Counter(s["stratum"] for s in sel_rows)),
                                                         "selected_kernel": dict(Counter(s["kernel_class"].split(" ")[0] for s in sel_rows)),
                                                         "replacements": len(replacements),
                                                         "replacement_reasons": dict(Counter(x for r in replacements for x in r["reasons"]))}, indent=1), encoding="utf-8")
    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    except Exception:
        commit = None
    import scipy
    man = {"run_id": out.name, "purpose": "exploratory technical feasibility of measurement masks; not clinical validation", "command": " ".join(sys.argv),
           "started_utc": t0.isoformat(), "finished_utc": datetime.now(timezone.utc).isoformat(), "git_commit": commit, "git_dirty": True,
           "python": platform.python_version(), "versions": {"numpy": np.__version__, "scipy": scipy.__version__, "nibabel": nib.__version__},
           "config": args.config, "config_sha256": sha(cfg_path),
           "code_sha256": {p: sha(ROOT / p) for p in ["src/lung_ct/parenchyma/methods.py", "src/lung_ct/parenchyma/eligibility.py",
                                                      "src/lung_ct/emphysema/densitometry.py", "scripts/parenchyma_feasibility.py"]},
           "measured": len(sel_rows) - len(failures), "selected": len(sel_rows), "failures": failures,
           "no_segmentation_or_model_run": True, "cohort_c_accessed": False,
           "ids": "patient ids only in _study_team_only/; other files use research codes"}
    (out / "run_manifest.json").write_text(json.dumps(man, indent=2), encoding="utf-8")
    (priv / "inputs_with_ids.json").write_text(json.dumps(inputs, indent=1), encoding="utf-8")
    print(f"done: {man['measured']} of {len(sel_rows)} measured, {len(failures)} failed -> {out.relative_to(ROOT)}")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
