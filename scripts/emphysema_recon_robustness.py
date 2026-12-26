"""EM7: reconstruction-robustness track (Phase 3 brief section 7.1-7.3, Cohort B part of section 8). Core env, CPU only.

Descriptive and exploratory (15 pairs). Agreement between reconstructions is consistency, not correctness; a model that
returns nearly the same output for every scan is "robust" and useless, so each model's development discrimination is
reported next to its robustness.

Stages (all write into one run folder):
  regional  regional / cluster measures per scan (functions of scripts/emphysema_case_study.py), multiprocessing, cached
  preproc   reproduce each model's image preprocessing on CPU for a few pairs (no model weights) and measure how much
            reconstruction-related image difference survives
  analyse   same-acquisition check, per-pair record, paired statistics, Bland-Altman, standardised model robustness,
            Cohort B candidate search (metadata only; nothing downloaded; no model output used for selection)

Usage:
  .venv/Scripts/python.exe scripts/emphysema_recon_robustness.py regional --out runs/EM7_recon_robustness_<ts> [--workers 4]
  .venv/Scripts/python.exe scripts/emphysema_recon_robustness.py preproc  --out <same> [--pairs valid_90008_a valid_90009_a valid_90010_a]
  .venv/Scripts/python.exe scripts/emphysema_recon_robustness.py analyse  --out <same>
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import re
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))  # thoraxcheck-emphysema: scripts/ on the path for _case_ids
from _case_ids import real  # noqa: E402  thoraxcheck-emphysema: dataset ids come from a local map

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))  # thoraxcheck-emphysema: scripts/ on the path for _paths
from _paths import CTRATE_DATASETS  # noqa: E402  thoraxcheck-emphysema: configured data roots (was hard-coded <datasets>/...)

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

SEED = 20261221
EM4 = ROOT / "runs/EM4_recon_compare_20261221_151243/pairs.csv"
EM1 = ROOT / "runs/EM1_quant_recon_pairs15_20261221_120456"
CASES = ROOT / "runs/test_logs/cases_em_recon_pairs15.json"
QCRUN = ROOT / "runs/P1_qc_verified_em_px05_20261221_130455/run_manifest.json"
PX04 = {"COLIPRI": ROOT / "runs/PX04_colipri_emphysema_20261221_124830",
        "CT-CLIP": ROOT / "runs/PX04_ctclip_emphysema_20261221_124916"}
PX05 = ROOT / "runs/PX05_nvreason_emphysema_recon_20261221_144815/answers.csv"
EM3 = ROOT / "runs/EM3_cohort_20261221_130429"
META = ROOT / ("data/raw/ct_rate/hf_cache/datasets--ibrahimhamamci--CT-RATE/snapshots/"
               "546640db5d4674f6e6b36d40d2cfcd57c8b39e21/dataset/metadata/validation_metadata.csv")
LABELS = META.parent.parent / "multi_abnormality_labels/valid_predicted_labels.csv"
LOBES = ("RUL", "RML", "RLL", "LUL", "LLL")
SAME_ACQ_FIELDS = ("StudyDate", "Manufacturer", "ManufacturerModelName", "PatientSex", "PatientAge", "ExposureTime",
                   "XRayTubeCurrent", "Exposure", "CTDIvol", "TableHeight", "ReconstructionDiameter", "SpiralPitchFactor",
                   "TotalCollimationWidth", "RevolutionTime", "DataCollectionCenterPatient", "ExposureModulationType")


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def rcsv(p: Path) -> list[dict]:
    with open(p, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def wcsv(p: Path, rows: list[dict]) -> None:
    keys = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, keys)
        w.writeheader()
        w.writerows(rows)


def fnum(x):
    try:
        v = float(x)
        return v if np.isfinite(v) else None
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------- regional stage

def _regional_one(args):
    cid, run, out = args
    o = Path(out) / "regional" / f"{cid}.json"
    if o.exists():
        return cid, "cached"
    import emphysema_case_study as CS
    t0 = time.time()
    try:
        qc, img, hu, lobes, aw, liver, heart, sp = CS.load_case(cid, run)
        d, valid, lab, thirds, blk, cl, edge = CS.regional(hu, lobes, aw, sp)
        rec = {"case": cid, "spacing_mm": [float(s) for s in sp], "thirds": thirds, "blocks": blk, "clusters": cl, "edge_and_airway_zone": edge,
               "seconds": round(time.time() - t0, 1)}
    except Exception as e:  # reported, never dropped
        rec = {"case": cid, "error": f"{type(e).__name__}: {e}", "seconds": round(time.time() - t0, 1)}
    o.write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
    return cid, rec.get("error", "ok")


def cmd_regional(a) -> int:
    from multiprocessing import Pool
    out = Path(a.out)
    (out / "regional").mkdir(parents=True, exist_ok=True)
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    jobs = [(c["case"], c["run"], str(out)) for c in cases]
    with Pool(a.workers) as p:
        for cid, st in p.imap_unordered(_regional_one, jobs):
            print(f"[{cid}] {st}", flush=True)
    return 0


# ---------------------------------------------------------------- preprocessing stage

def _rep_stats(x: np.ndarray, m: np.ndarray, hu_scale: float) -> dict:
    """x: representation in its own units; hu_scale converts units to HU. m: lung mask on the same grid."""
    from scipy import ndimage
    if m.sum() < 100:
        return {"lung_voxels": int(m.sum())}
    xh = x.astype(np.float32) * hu_scale
    sm = ndimage.gaussian_filter(xh, 1.0)            # 1 voxel of THIS grid
    resid = (xh - sm)[m]
    return {"lung_voxels": int(m.sum()), "lung_mean_hu": round(float(xh[m].mean()), 1), "lung_sd_hu": round(float(xh[m].std()), 1),
            "fine_texture_sd_hu": round(float(resid.std()), 2), "laa950_pct": round(100 * float((xh[m] < -950).mean()), 3),
            "laa910_pct": round(100 * float((xh[m] < -910).mean()), 3)}


def _medgemma_slices(hu_ras: np.ndarray, valid: np.ndarray) -> tuple[np.ndarray, np.ndarray, list[int]]:
    """Notebook representation of the red channel ([-1024, 1024] HU window; the other two windows are saturated in lung),
    85 uniformly sampled axial slices, JPEG quality 75, then the Gemma3 image processor resize to 896 x 896 (bilinear)."""
    from PIL import Image
    from lung_ct.vlm.ct_representation import notebook_slice_indices
    n = hu_ras.shape[2]
    idx = notebook_slice_indices(n, 85)
    imgs, masks = [], []
    for k in idx:
        z = n - 1 - k                                     # superior -> inferior order; which index does not matter for statistics
        sl = np.clip((hu_ras[:, :, z].astype(np.float32) + 1024) / 2048 * 255, 0, 255)
        rgb = np.round(np.stack([sl] * 3, -1)).astype(np.uint8)
        buf = io.BytesIO()
        Image.fromarray(rgb).save(buf, format="JPEG", quality=75)
        dec = Image.open(io.BytesIO(buf.getvalue())).convert("RGB").resize((896, 896), Image.BILINEAR)
        imgs.append(np.asarray(dec)[:, :, 0].astype(np.float32))
        mm = Image.fromarray(valid[:, :, z].astype(np.uint8) * 255).resize((896, 896), Image.NEAREST)
        masks.append(np.asarray(mm) > 127)
    return np.stack(imgs, -1), np.stack(masks, -1), idx


def _model_grids(hu: np.ndarray, valid: np.ndarray, sp) -> dict:
    """CPU reproduction (scipy, linear interpolation) of each model's resampling and intensity handling."""
    from scipy import ndimage
    st6 = ndimage.generate_binary_structure(3, 1)
    reps = {}
    # native (the EM1 grid)
    reps["native"] = (hu.astype(np.float32), valid, 1.0)
    # CT-CLIP: clip [-1000, 1000], trilinear to 0.75 x 0.75 x 1.5 mm, / 1000 (crop / pad to 480 x 480 x 240 omitted: lung inside)
    clipped = np.clip(hu.astype(np.float32), -1000, 1000)
    for name, tgt in (("ctclip_0.75x0.75x1.5", (0.75, 0.75, 1.5)), ("colipri_nvreason_2mm", (2.0, 2.0, 2.0))):
        f = [s / t for s, t in zip(sp, tgt)]
        x = ndimage.zoom(clipped, f, order=1, prefilter=False) / 1000.0
        m = ndimage.zoom(valid.astype(np.uint8), f, order=0).astype(bool)
        m = ndimage.binary_erosion(m, structure=st6)
        x, m = x[: m.shape[0], : m.shape[1], : m.shape[2]], m[: x.shape[0], : x.shape[1], : x.shape[2]]
        reps[name] = (x, m, 1000.0)
    return reps


def cmd_preproc(a) -> int:
    import nibabel as nib  # noqa: F401
    import emphysema_case_study as CS
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    out = Path(a.out)
    (out / "preproc").mkdir(parents=True, exist_ok=True)
    cases = {c["case"]: c["run"] for c in json.loads(CASES.read_text(encoding="utf-8"))}
    pairs = {r["pair"]: r for r in rcsv(EM4)}
    res = {}
    for pr in a.pairs:
        p = pairs[pr]
        both = {}
        for role in ("sharp", "soft"):
            cid = p[f"{role}_scan"]
            t0 = time.time()
            qc, img, hu, lobes, aw, liver, heart, sp = CS.load_case(cid, cases[cid])
            from lung_ct.emphysema import densitometry as D
            d = D.measure(hu, lobes, aw, sp, (-950, -910))
            valid = d.pop("masks")["valid"]
            reps = _model_grids(hu, valid, sp)
            stats = {k: {**_rep_stats(x, m, s), "grid_shape": list(x.shape)} for k, (x, m, s) in reps.items()}
            mg, mm, idx = _medgemma_slices(hu, valid)
            stats["medgemma_red_channel_jpeg75_896"] = {**_rep_stats(mg, mm, 2048 / 255), "note": "values converted back to HU (x 2048/255); 85 slices",
                                                        "grey_level_hu": round(2048 / 255, 2)}
            stats["medgemma_red_channel_jpeg75_896"]["laa950_pct"] = round(100 * float(((mg[mm] * 2048 / 255 - 1024) < -950).mean()), 3)
            stats["medgemma_red_channel_jpeg75_896"]["laa910_pct"] = round(100 * float(((mg[mm] * 2048 / 255 - 1024) < -910).mean()), 3)
            stats["medgemma_red_channel_jpeg75_896"]["lung_mean_hu"] = round(float((mg[mm] * 2048 / 255 - 1024).mean()), 1)
            both[role] = {"case": cid, "spacing_mm": [float(s) for s in sp], "reps": stats, "seconds": round(time.time() - t0, 1),
                          "_arrays": {k: (x, m) for k, (x, m, s) in reps.items() if k != "native"},
                          "_native_mid": (hu[:, :, hu.shape[2] // 2].copy(), sp), "_mg_mid": mg[:, :, mg.shape[2] // 2].copy()}
            print(f"[{cid}] preprocessing reproduced ({both[role]['seconds']} s)", flush=True)
        # voxelwise sharp-soft difference on the common model grids (both reconstructions resampled to the same spacing)
        vox = {}
        for k in both["sharp"]["_arrays"]:
            (xs, ms), (xo, mo) = both["sharp"]["_arrays"][k], both["soft"]["_arrays"][k]
            sh = tuple(min(i, j) for i, j in zip(xs.shape, xo.shape))
            xs, ms, xo, mo = (v[: sh[0], : sh[1], : sh[2]] for v in (xs, ms, xo, mo))
            m = ms & mo
            dif = (xs - xo)[m] * 1000.0
            vox[k] = {"common_lung_voxels": int(m.sum()), "rms_diff_hu": round(float(np.sqrt((dif ** 2).mean())), 2),
                      "mean_diff_hu": round(float(dif.mean()), 2), "soft_lung_sd_hu": round(float((xo[m] * 1000).std()), 2),
                      "rms_diff_over_soft_sd": round(float(np.sqrt((dif ** 2).mean()) / max(1e-6, (xo[m] * 1000).std())), 3),
                      "voxel_correlation": round(float(np.corrcoef(xs[m], xo[m])[0, 1]), 4)}
        rs, ro = both["sharp"]["reps"], both["soft"]["reps"]
        ratio = {k: {"fine_texture_sd_ratio_sharp_over_soft": round(rs[k]["fine_texture_sd_hu"] / max(1e-6, ro[k]["fine_texture_sd_hu"]), 2),
                     "laa950_diff_points": round(rs[k]["laa950_pct"] - ro[k]["laa950_pct"], 3),
                     "laa910_diff_points": round(rs[k]["laa910_pct"] - ro[k]["laa910_pct"], 3),
                     "mean_hu_diff": round(rs[k]["lung_mean_hu"] - ro[k]["lung_mean_hu"], 1)} for k in rs}
        res[pr] = {"pair_type": p["pair_type"], "sharp": {k: v for k, v in both["sharp"].items() if not k.startswith("_")},
                   "soft": {k: v for k, v in both["soft"].items() if not k.startswith("_")}, "sharp_vs_soft_per_representation": ratio,
                   "voxelwise_sharp_minus_soft_on_model_grid": vox}
        # figure: same central axial region, native / CT-CLIP grid / 2 mm grid / MedGemma input, sharp above soft
        fig, ax = plt.subplots(2, 4, figsize=(16, 8.4))
        for r_, role in enumerate(("sharp", "soft")):
            b = both[role]
            nat, spn = b["_native_mid"]
            panels = [("native", nat, 1.0)]
            for k in ("ctclip_0.75x0.75x1.5", "colipri_nvreason_2mm"):
                x, _ = b["_arrays"][k]
                panels.append((k, x[:, :, x.shape[2] // 2] * 1000.0, 1.0))
            panels.append(("MedGemma input (red channel)", b["_mg_mid"] * 2048 / 255 - 1024, 1.0))
            for c_, (nm, sl, _) in enumerate(panels):
                h, w = sl.shape
                crop = sl[int(h * 0.25): int(h * 0.55), int(w * 0.15): int(w * 0.45)]       # right-lung region, same fraction of the field
                ax[r_, c_].imshow(np.rot90(crop), cmap="gray", vmin=-1100, vmax=-500)
                ax[r_, c_].set_title(f"{role} {b['case']}\n{nm}", fontsize=9)
                ax[r_, c_].axis("off")
        fig.suptitle(f"{pr} ({p['pair_type']}): same region of the middle slice, window W600/L-800. Illustration only; slice levels "
                     "of the representations are matched by index fraction, not registered.", fontsize=10)
        fig.tight_layout()
        fig.savefig(out / "preproc" / f"{pr}_representations.png", dpi=90)
        plt.close(fig)
    (out / "preproc" / "preprocessing_inspection.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print("-> preprocessing_inspection.json")
    return 0


# ---------------------------------------------------------------- analysis helpers

def auroc(s, y) -> float | None:
    s, y = np.asarray(s, float), np.asarray(y, int)
    if y.sum() == 0 or y.sum() == y.size:
        return None
    from scipy.stats import rankdata
    r = rankdata(s)
    n1 = y.sum()
    return float((r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * (y.size - n1)))


def boot_auc(s, y, n=2000) -> list:
    rng = np.random.default_rng(SEED)
    s, y = np.asarray(s, float), np.asarray(y, int)
    v = []
    for _ in range(n):
        i = rng.integers(0, y.size, y.size)
        a_ = auroc(s[i], y[i])
        if a_ is not None:
            v.append(a_)
    return [round(float(np.percentile(v, 2.5)), 3), round(float(np.percentile(v, 97.5)), 3)]


def paired_summary(d: np.ndarray, n=5000) -> dict:
    """d: paired differences (sharp - soft), one per patient. Bootstrap over pairs."""
    d = np.asarray([x for x in d if x is not None and np.isfinite(x)], float)
    if d.size == 0:
        return {"n": 0}
    rng = np.random.default_rng(SEED)
    bm = [np.median(d[rng.integers(0, d.size, d.size)]) for _ in range(n)]
    bmean = [np.mean(d[rng.integers(0, d.size, d.size)]) for _ in range(n)]
    return {"n": int(d.size), "median": round(float(np.median(d)), 3), "iqr": [round(float(np.percentile(d, 25)), 3), round(float(np.percentile(d, 75)), 3)],
            "min": round(float(d.min()), 3), "max": round(float(d.max()), 3),
            "median_ci95": [round(float(np.percentile(bm, 2.5)), 3), round(float(np.percentile(bm, 97.5)), 3)],
            "mean": round(float(d.mean()), 3), "mean_ci95": [round(float(np.percentile(bmean, 2.5)), 3), round(float(np.percentile(bmean, 97.5)), 3)],
            "positive": int((d > 0).sum()), "negative": int((d < 0).sum()), "zero": int((d == 0).sum())}


def bland_altman(a_, b_, name, out: Path, unit: str, log: bool = False) -> dict:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from scipy.stats import spearmanr
    a_, b_ = np.asarray(a_, float), np.asarray(b_, float)
    if log:
        a_, b_ = np.log10(a_ + 0.1), np.log10(b_ + 0.1)
    d, mn = a_ - b_, (a_ + b_) / 2
    bias, sd = float(d.mean()), float(d.std(ddof=1))
    rho = spearmanr(np.abs(d - bias), mn).correlation if d.size > 2 else None
    res = {"measure": name, "scale": "log10(value + 0.1)" if log else unit, "n": int(d.size), "bias": round(bias, 3),
           "sd_diff": round(sd, 3), "loa": [round(bias - 1.96 * sd, 3), round(bias + 1.96 * sd, 3)],
           "heteroscedasticity_spearman_absdev_vs_mean": None if rho is None or not np.isfinite(rho) else round(float(rho), 3)}
    fig, ax = plt.subplots(figsize=(6.2, 4.4))
    ax.axhline(0, color="#999999", lw=1)
    ax.axhline(bias, color="#257de0", lw=2, label=f"bias {bias:.2f}")
    for v in res["loa"]:
        ax.axhline(v, color="#257de0", lw=1.2, ls="--")
    ax.scatter(mn, d, s=46, color="#191919", edgecolor="white", linewidth=2, zorder=3)
    ax.set_xlabel(f"mean of sharp and soft ({res['scale']})")
    ax.set_ylabel(f"sharp - soft ({res['scale']})")
    ax.set_title(f"{name}: Bland-Altman, {d.size} pairs (bias, 95% limits dashed)", fontsize=10)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fn = re.sub(r"[^A-Za-z0-9]+", "_", name + ("_log" if log else "")).strip("_")
    fig.savefig(out / f"bland_altman_{fn}.png", dpi=110)
    plt.close(fig)
    res["figure"] = f"bland_altman_{fn}.png"
    return res


def icc_a1(x: np.ndarray) -> float | None:
    """ICC(A,1) absolute agreement, two-way, single measure; x: n subjects x k raters (here k = 2 reconstructions)."""
    x = np.asarray(x, float)
    n, k = x.shape
    if n < 3:
        return None
    gm = x.mean()
    msr = k * ((x.mean(1) - gm) ** 2).sum() / (n - 1)
    msc = n * ((x.mean(0) - gm) ** 2).sum() / (k - 1)
    sse = ((x - x.mean(1, keepdims=True) - x.mean(0, keepdims=True) + gm) ** 2).sum()
    mse = sse / ((n - 1) * (k - 1))
    return float((msr - mse) / (msr + (k - 1) * mse + k * (msc - mse) / n))


def kernel_token(s: str) -> str:
    m = re.findall(r"'([^']+)'", s or "")
    return m[0] if m else (s or "").strip()


# ---------------------------------------------------------------- analysis stage

def cmd_analyse(a) -> int:
    from scipy.stats import spearmanr
    from lung_ct.emphysema.quality import SOFT_KERNELS
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    pairs = rcsv(EM4)
    summ = {r["case"]: r for r in rcsv(EM1 / "scan_summary.csv")}
    reg = defaultdict(dict)
    for r in rcsv(EM1 / "regions_long.csv"):
        reg[r["case"]][r["region"]] = r
    meta = {r["VolumeName"].replace(".nii.gz", ""): r for r in rcsv(META)}
    qcm = {c["case_id"]: c for c in json.loads(QCRUN.read_text(encoding="utf-8"))["cases"]}
    regional = {}
    for f in sorted((out / "regional").glob("*.json")):
        regional[f.stem] = json.loads(f.read_text(encoding="utf-8"))

    # ---- model margins from stored embeddings (ens_embed, target 'emphysema'), all 480 PX04 scans
    margins, temps, scores = {}, {}, {}
    for mname, d in PX04.items():
        z = np.load(next(d.glob("image_*.npz")))
        t = np.load(next(d.glob("text_*.npz")))
        unit = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True)  # noqa: E731
        npair = len({k.split("|")[1] for k in t.files if k.startswith("emphysema|")})
        pe = unit(np.mean([unit(t[f"emphysema|{i}|pos"]) for i in range(npair)], axis=0))
        ne = unit(np.mean([unit(t[f"emphysema|{i}|neg"]) for i in range(npair)], axis=0))
        img = z["emb"]
        mg = img @ pe - img @ ne
        temps[mname] = float(z["temperature"])
        margins[mname] = dict(zip([str(s) for s in z["scans"]], mg.astype(float)))
        sc = {(r["scan"]): float(r["score"]) for r in rcsv(d / "scores_long.csv") if r["target"] == "emphysema" and r["prompt"] == "ens_embed"}
        scores[mname] = sc
    check = {m: round(max(abs(1 / (1 + np.exp(-margins[m][s] * temps[m])) - scores[m][s]) for s in scores[m]), 7) for m in margins}

    # ---- development set: discrimination and standardisation
    dev = rcsv(EM3 / "development_set.csv")
    dy = np.array([int(r["report_label_emphysema_ctrate"]) for r in dev])
    dval = {"LAA-950": np.array([fnum(r["proxy_laa950_pct"]) for r in dev], float),
            "Perc15 (negated)": -np.array([fnum(r["proxy_perc15_hu"]) for r in dev], float),
            "COLIPRI margin": np.array([margins["COLIPRI"].get(r["scan_id"], np.nan) for r in dev], float),
            "CT-CLIP margin": np.array([margins["CT-CLIP"].get(r["scan_id"], np.nan) for r in dev], float)}
    devinfo = {}
    for k, v in dval.items():
        ok = np.isfinite(v)
        neg = v[ok & (dy == 0)]
        devinfo[k] = {"n": int(ok.sum()), "positives": int(dy[ok].sum()), "auroc": round(auroc(v[ok], dy[ok]), 3), "auroc_ci95": boot_auc(v[ok], dy[ok]),
                      "dev_sd": float(np.std(np.log10(v[ok] + 0.1)) if k == "LAA-950" else np.std(v[ok])),
                      "dev_mean": float(np.mean(np.log10(v[ok] + 0.1)) if k == "LAA-950" else np.mean(v[ok])),
                      "operating_point_p90_of_report_negatives": float(np.percentile(neg, 90)),
                      "dev_values": v[ok]}
    colipri_pkg = {s: 1 / (1 + np.exp(-margins["COLIPRI"][s] / temps["COLIPRI"])) for s in margins["COLIPRI"]}
    dev_scans = [r["scan_id"] for r in dev]
    rng_stored = [min(scores["COLIPRI"][s] for s in dev_scans), max(scores["COLIPRI"][s] for s in dev_scans)]
    rng_pkg = [min(colipri_pkg[s] for s in dev_scans), max(colipri_pkg[s] for s in dev_scans)]

    def pct_rank(k, x):
        dv = devinfo[k]["dev_values"]
        return 100.0 * (float((dv < x).sum()) + 0.5 * float((dv == x).sum())) / dv.size

    def z_of(k, x):
        xx = np.log10(x + 0.1) if k == "LAA-950" else x
        return (xx - devinfo[k]["dev_mean"]) / devinfo[k]["dev_sd"]

    nvr = {}
    if PX05.exists():
        for r in rcsv(PX05):
            nvr.setdefault(r["case"], {})[r["prompt"]] = r

    # ---- same-acquisition verification and per-pair record
    records, verdicts = [], []
    for p in pairs:
        s, o = p["sharp_scan"], p["soft_scan"]
        ms, mo = meta.get(s, {}), meta.get(o, {})
        same = {f: (ms.get(f) == mo.get(f)) for f in SAME_ACQ_FIELDS}
        recorded = {f: bool(ms.get(f)) and bool(mo.get(f)) for f in SAME_ACQ_FIELDS}

        def zrange(m):
            try:
                z0 = float(re.findall(r"[-\d.]+", m["ImagePositionPatient"])[2])
                ext = (int(m["NumberofSlices"]) - 1) * float(m["ZSpacing"])
                return z0, ext
            except (KeyError, IndexError, ValueError):
                return None, None
        zs, es = zrange(ms)
        zo, eo = zrange(mo)
        z_overlap = None
        if None not in (zs, zo, es, eo):        # slice direction is not in the table: same direction assumed for both, both tried
            best = 0.0
            for sgn in (-1, 1):
                a0, a1 = sorted((zs, zs + sgn * es))
                b0, b1 = sorted((zo, zo + sgn * eo))
                best = max(best, max(0.0, min(a1, b1) - max(a0, b0)) / max(a1 - a0, b1 - b0))
            z_overlap = round(best, 3)
        exposure_same = all(same[f] for f in ("StudyDate", "ManufacturerModelName", "ExposureTime", "XRayTubeCurrent", "Exposure", "CTDIvol", "TableHeight"))
        verdict = ("Probable: every recorded acquisition field identical (date, scanner, exposure time, tube current, exposure, CTDIvol, "
                   "table height); slab overlap " + str(z_overlap) + "; first-slice offset " + str(round(abs(zs - zo), 3)) + " mm") if exposure_same and z_overlap and z_overlap > 0.95 \
            else ("Unverified: " + ", ".join(f for f in SAME_ACQ_FIELDS if recorded[f] and not same[f]) if not exposure_same else
                  "Probable (exposure identical) but z extent differs: " + str(z_overlap))
        verdicts.append({"pair": p["pair"], "patient": p["pair"].rsplit("_", 1)[0], "verdict": verdict.split(":")[0],
                         "evidence": verdict, "fields_identical": sum(same[f] for f in SAME_ACQ_FIELDS if recorded[f]),
                         "fields_recorded_in_both": sum(recorded.values()),
                         "fields_differing": "; ".join(f"{f}: {ms.get(f)} vs {mo.get(f)}" for f in SAME_ACQ_FIELDS if recorded[f] and not same[f]),
                         "acquisition_identifier": "not available (CT-RATE distributes no Study/Series/Acquisition UID or acquisition time)",
                         "first_slice_z_mm_sharp": zs, "first_slice_z_mm_soft": zo, "z_overlap_fraction": z_overlap, "z_extent_mm_sharp": es, "z_extent_mm_soft": eo})
        rec = {"pair": p["pair"], "patient_id": p["pair"].rsplit("_", 1)[0], "acquisition_id": "not available", "pair_type": p["pair_type"],
               "report_label": p["report_label"]}
        for role, cid in (("sharp", s), ("soft", o)):
            sm, m_ = summ[cid], meta.get(cid, {})
            q = qcm.get(cid, {})
            rr = regional.get(cid, {})
            rec.update({f"{role}_scan": cid, f"{role}_kernel": kernel_token(m_.get("ConvolutionKernel", "")),
                        f"{role}_series": m_.get("SeriesDescription", ""), f"{role}_thickness_inferred_mm": p[f"{role}_thickness_inferred"],
                        f"{role}_xy_mm": p[f"{role}_pixel_mm"], f"{role}_z_mm": p[f"{role}_z_mm"], f"{role}_contrast": (q.get("contrast") or "").split(" ")[0],
                        f"{role}_noise_sd_hu": sm["noise_sd_hu"], f"{role}_lung_ml": sm["lung_volume_ml"], f"{role}_valid_ml": sm["valid_volume_ml"],
                        f"{role}_laa950": sm["laa950_pct"], f"{role}_laa910": sm["laa910_pct"], f"{role}_perc15": sm["perc15_hu"], f"{role}_mean_hu": sm["mean_hu"],
                        f"{role}_lav950_ml": sm["lav950_ml"],
                        **{f"{role}_laa950_{lb}": sm[f"laa950_{lb}"] for lb in LOBES},
                        **{f"{role}_lobe_ml_{lb}": reg[cid][lb]["volume_ml"] for lb in LOBES if lb in reg[cid]},
                        f"{role}_block_max_laa950": (rr.get("blocks") or {}).get("laa950_block_max"),
                        f"{role}_blocks_laa950_ge_1pct": (rr.get("blocks") or {}).get("blocks_laa950_ge_1pct"),
                        f"{role}_blocks": (rr.get("blocks") or {}).get("blocks"),
                        f"{role}_clusters950_ge3mm_per_l": ((rr.get("clusters") or {}).get("-950") or {}).get("per_litre_eqdiam_ge_3mm"),
                        f"{role}_clusters910_ge3mm_per_l": ((rr.get("clusters") or {}).get("-910") or {}).get("per_litre_eqdiam_ge_3mm"),
                        f"{role}_largest_cluster950_mm": ((rr.get("clusters") or {}).get("-950") or {}).get("largest_eqdiam_mm"),
                        f"{role}_upper_third_laa950_mean": (np.mean([rr["thirds"][k]["laa950_pct"] for k in ("right_upper_third", "left_upper_third")
                                                                     if rr.get("thirds", {}).get(k)]) if rr.get("thirds") else None),
                        f"{role}_lower_third_laa950_mean": (np.mean([rr["thirds"][k]["laa950_pct"] for k in ("right_lower_third", "left_lower_third")
                                                                     if rr.get("thirds", {}).get(k)]) if rr.get("thirds") else None),
                        f"{role}_COLIPRI_score_stored": scores["COLIPRI"].get(cid), f"{role}_COLIPRI_margin": margins["COLIPRI"].get(cid),
                        f"{role}_COLIPRI_prob_package_temperature": colipri_pkg.get(cid),
                        f"{role}_CT-CLIP_score": scores["CT-CLIP"].get(cid), f"{role}_CT-CLIP_margin": margins["CT-CLIP"].get(cid),
                        f"{role}_NVR_P0_mentions_emph": (nvr.get(cid, {}).get("P0") or {}).get("kw_emphysema"),
                        f"{role}_NVR_P2": (nvr.get(cid, {}).get("P2") or {}).get("first_line_answer"),
                        f"{role}_NVR_P2_pyes": (nvr.get(cid, {}).get("P2") or {}).get("p_yes_of_yes_no"),
                        f"{role}_NVR_P4": (nvr.get(cid, {}).get("P4") or {}).get("first_line_answer") or "",
                        f"{role}_NVR_P7": (nvr.get(cid, {}).get("P7") or {}).get("first_line_answer"),
                        f"{role}_coverage_cut": p["coverage_cut"]})
        rec["lung_ml_rel_diff_pct"] = p["lung_ml_rel_diff_pct"]
        for lb in LOBES:
            a_, b_ = fnum(rec.get(f"sharp_lobe_ml_{lb}")), fnum(rec.get(f"soft_lobe_ml_{lb}"))
            rec[f"lobe_ml_rel_diff_pct_{lb}"] = round(100 * (a_ - b_) / b_, 2) if a_ and b_ else None
        records.append(rec)
    wcsv(out / "same_acquisition_check.csv", verdicts)
    wcsv(out / "pair_records.csv", records)

    # ---- 7.1 quantitative paired statistics
    patients = [r["patient_id"] for r in records]
    quant = {"patients": len(set(patients)), "pairs": len(records), "one_pair_per_patient": len(set(patients)) == len(records)}
    measures = [("LAA-950 (%)", "laa950", True), ("LAA-910 (%)", "laa910", True), ("Perc15 (HU)", "perc15", False), ("mean lung HU", "mean_hu", False),
                ("LAV-950 (mL)", "lav950_ml", True), ("noise SD (HU)", "noise_sd_hu", True)] + \
               [(f"LAA-950 {lb} (%)", f"laa950_{lb}", True) for lb in LOBES] + \
               [("20 mm block max LAA-950 (%)", "block_max_laa950", True), ("clusters <-950 >=3 mm per L", "clusters950_ge3mm_per_l", True),
                ("clusters <-910 >=3 mm per L", "clusters910_ge3mm_per_l", True), ("largest cluster <-950 (mm)", "largest_cluster950_mm", True),
                ("upper-thirds LAA-950 (%)", "upper_third_laa950_mean", True), ("lower-thirds LAA-950 (%)", "lower_third_laa950_mean", True)]
    qstats = {}
    for label, key, rel_ok in measures:
        for stratum, sel in (("all", lambda r: True), ("kernel only", lambda r: r["pair_type"] == "kernel only"),
                             ("kernel + geometry", lambda r: r["pair_type"] == "kernel + geometry")):
            rows = [r for r in records if sel(r) and fnum(r.get(f"sharp_{key}")) is not None and fnum(r.get(f"soft_{key}")) is not None]
            if not rows:
                continue
            sv = np.array([fnum(r[f"sharp_{key}"]) for r in rows])
            ov = np.array([fnum(r[f"soft_{key}"]) for r in rows])
            ent = {"absolute_sharp_minus_soft": paired_summary(sv - ov), "soft_median": round(float(np.median(ov)), 3),
                   "sharp_median": round(float(np.median(sv)), 3)}
            if rel_ok:
                okr = ov >= 1.0
                ent["relative_pct"] = ({**paired_summary(100 * (sv[okr] - ov[okr]) / ov[okr]), "rule": "only pairs with soft value >= 1 (unit of the measure)"}
                                       if okr.sum() >= 3 else {"n": int(okr.sum()), "note": "fewer than 3 pairs with soft value >= 1: relative difference not meaningful"})
            qstats.setdefault(label, {})[stratum] = ent
    quant["paired"] = qstats
    ba = [bland_altman([fnum(r["sharp_laa950"]) for r in records], [fnum(r["soft_laa950"]) for r in records], "LAA-950", out, "%"),
          bland_altman([fnum(r["sharp_laa950"]) for r in records], [fnum(r["soft_laa950"]) for r in records], "LAA-950", out, "%", log=True),
          bland_altman([fnum(r["sharp_laa910"]) for r in records], [fnum(r["soft_laa910"]) for r in records], "LAA-910", out, "%"),
          bland_altman([fnum(r["sharp_perc15"]) for r in records], [fnum(r["soft_perc15"]) for r in records], "Perc15", out, "HU"),
          bland_altman([fnum(r["sharp_mean_hu"]) for r in records], [fnum(r["soft_mean_hu"]) for r in records], "Mean lung HU", out, "HU")]
    quant["bland_altman"] = ba
    lob = []
    for r in records:
        ls_ = {lb: fnum(r[f"sharp_laa950_{lb}"]) for lb in LOBES}
        lo_ = {lb: fnum(r[f"soft_laa950_{lb}"]) for lb in LOBES}
        lob.append(spearmanr([ls_[x] for x in LOBES], [lo_[x] for x in LOBES]).correlation)
    quant["lobar_pattern_spearman_within_pair"] = {"median": round(float(np.nanmedian(lob)), 3), "values": [None if not np.isfinite(x) else round(float(x), 3) for x in lob]}

    # ---- 7.2 standardised robustness: LAA-950, COLIPRI, CT-CLIP on the same footing
    std = {}
    for k, sk in (("LAA-950", "laa950"), ("COLIPRI margin", "COLIPRI_margin"), ("CT-CLIP margin", "CT-CLIP_margin")):
        sv = np.array([fnum(r[f"sharp_{sk}"]) for r in records])
        ov = np.array([fnum(r[f"soft_{sk}"]) for r in records])
        rs_, ro_ = np.array([pct_rank(k, x) for x in sv]), np.array([pct_rank(k, x) for x in ov])
        zs_, zo_ = z_of(k, sv), z_of(k, ov)
        op = devinfo[k]["operating_point_p90_of_report_negatives"]
        cs_, co_ = sv > op, ov > op
        std[k] = {"dev_auroc_vs_report_label": devinfo[k]["auroc"], "dev_auroc_ci95": devinfo[k]["auroc_ci95"], "dev_n": devinfo[k]["n"],
                  "dev_positives": devinfo[k]["positives"],
                  "standardisation": "z = (x - dev mean) / dev SD" + (" on log10(LAA + 0.1)" if k == "LAA-950" else "") +
                                     "; percentile rank among the 278 development scans",
                  "median_abs_dz": round(float(np.median(np.abs(zs_ - zo_))), 3), "max_abs_dz": round(float(np.max(np.abs(zs_ - zo_))), 3),
                  "mean_dz_sharp_minus_soft": round(float(np.mean(zs_ - zo_)), 3),
                  "median_abs_drank_pct_points": round(float(np.median(np.abs(rs_ - ro_))), 1), "max_abs_drank": round(float(np.max(np.abs(rs_ - ro_))), 1),
                  "sharp_higher": int((sv > ov).sum()),
                  "spearman_sharp_vs_soft_across_15": round(float(spearmanr(sv, ov).correlation), 3),
                  "icc_a1_on_z": round(icc_a1(np.c_[zs_, zo_]), 3),
                  "spread_of_the_30_scans_in_dev_sd": round(float(np.std(np.r_[zs_, zo_])), 3),
                  "operating_point": {"rule": "90th percentile of development report-negatives (fixed before looking at pairs)", "value": round(op, 5),
                                      "positive_sharp": int(cs_.sum()), "positive_soft": int(co_.sum()), "agree": int((cs_ == co_).sum()),
                                      "changed": [r["pair"] for r, a_, b_ in zip(records, cs_, co_) if a_ != b_]},
                  "per_pair": [{"pair": r["pair"], "z_sharp": round(float(x), 3), "z_soft": round(float(y), 3), "rank_sharp": round(float(u), 1),
                                "rank_soft": round(float(v), 1)} for r, x, y, u, v in zip(records, zs_, zo_, rs_, ro_)]}
    py_s = np.array([fnum(r["sharp_NVR_P2_pyes"]) for r in records], float)
    py_o = np.array([fnum(r["soft_NVR_P2_pyes"]) for r in records], float)
    std["NV-Reason-CT P2 P(yes)"] = {"note": "first-token P(yes) of the direct question; no development distribution for standardisation (12-scan probe only)",
                                     "median_abs_diff": round(float(np.nanmedian(np.abs(py_s - py_o))), 4), "max_abs_diff": round(float(np.nanmax(np.abs(py_s - py_o))), 4),
                                     "answer_agreement": sum(r["sharp_NVR_P2"] == r["soft_NVR_P2"] for r in records),
                                     "values_distinct_from_0_or_1": int(((py_s > 0.01) & (py_s < 0.99)).sum() + ((py_o > 0.01) & (py_o < 0.99)).sum()),
                                     "dev_probe": "P2 yes on 3/4 report-positive and 0/4 report-negative development scans (PX05; 8 scans)"}
    robust = {"standardised": std,
              "colipri_temperature": {"stored_scores_formula": "sigmoid(margin x 0.07) (scripts/emphysema_clip_scores.py pair_score multiplies by the stored temperature)",
                                      "package_formula": "softmax(logits / softmax_temperature) (colipri/model/multimodal.py line 182), i.e. sigmoid(margin / 0.07)",
                                      "dev_range_stored": [round(x, 4) for x in rng_stored], "dev_range_package_convention": [round(x, 4) for x in rng_pkg],
                                      "consequence": "the narrow 0.49-0.51 range of the stored COLIPRI scores is a scaling artefact of our scoring script; ranks, "
                                                     "AUROC and ens_embed comparisons are unchanged (monotone transform); ens_mean (mean of sigmoids) would differ slightly"},
              "stored_score_reconstruction_check_max_abs_error": check}
    for k in ("LAA-950", "COLIPRI margin", "CT-CLIP margin"):
        devinfo[k].pop("dev_values")
    devinfo.pop("Perc15 (negated)", None)

    # ---- Cohort B candidates (metadata only)
    cohort_b = cohort_b_candidates(meta, SOFT_KERNELS, {r["patient_id"] for r in records})
    wcsv(out / "cohort_B_candidates.csv", cohort_b["rows"])

    stats = {"quantitative": quant, "model_robustness": robust, "development_discrimination": devinfo,
             "same_acquisition": {"verdict_counts": {v: sum(x["verdict"] == v for x in verdicts) for v in {x["verdict"] for x in verdicts}}},
             "regional_scans_done": len([r for r in regional.values() if "error" not in r]),
             "regional_errors": {k: v["error"] for k, v in regional.items() if "error" in v},
             "cohort_B": cohort_b["summary"]}
    pre = out / "preproc" / "preprocessing_inspection.json"
    if pre.exists():
        stats["preprocessing_inspection"] = json.loads(pre.read_text(encoding="utf-8"))
    (out / "stats.json").write_text(json.dumps(stats, indent=1, default=float), encoding="utf-8")
    inputs = [EM4, EM1 / "scan_summary.csv", EM1 / "regions_long.csv", CASES, QCRUN, META, LABELS, EM3 / "development_set.csv",
              EM3 / "cohort_manifest_NOT_FOR_READERS.csv", EM3 / "reserve_model_error_enrichment.csv", EM3 / "excluded.csv", PX05] + \
             [f for d in PX04.values() for f in d.glob("*.npz")] + [f for d in PX04.values() for f in d.glob("scores_long.csv")]
    man = {"run_id": out.name, "purpose": "EM7 reconstruction robustness (descriptive; consistency is not correctness)",
           "created_utc": datetime.now(timezone.utc).isoformat(), "seed": SEED, "command": " ".join(sys.argv),
           "inputs_sha256": {str(p.relative_to(ROOT)): sha(p) for p in inputs if p.exists()},
           "code_sha256": {"scripts/emphysema_recon_robustness.py": sha(Path(__file__)), "scripts/emphysema_case_study.py": sha(ROOT / "scripts/emphysema_case_study.py")},
           "nothing_downloaded": True, "gpu_used": False}
    (out / "run_manifest.json").write_text(json.dumps(man, indent=1), encoding="utf-8")
    print(json.dumps({k: stats[k] for k in ("same_acquisition", "regional_scans_done", "cohort_B")}, indent=1, default=float))
    print(f"-> {out}")
    return 0


def cohort_b_candidates(meta: dict, soft_kernels, existing: set) -> dict:
    """Scans with >= 2 reconstructions of the same acquisition (same patient-scan id) and at least one soft and one non-soft
    kernel. Metadata and report label only; no model output. One scan per patient (first scan letter)."""
    em3 = {}
    for fn, tag in (("cohort_manifest_NOT_FOR_READERS.csv", "cohort A"), ("reserve_model_error_enrichment.csv", "reserve"),
                    ("development_set.csv", "development")):
        for r in rcsv(EM3 / fn):
            em3[r["deid_patient_id"]] = tag
    for r in rcsv(EM3 / "excluded.csv"):
        why = r["reason"]
        em3.setdefault(r["patient"], "excluded: reader-seen" if why.startswith("readers already") else
                       "excluded: used in Phase 2" if why.startswith("used in") else "excluded: QC failed")
    labels = {r["VolumeName"].replace(".nii.gz", ""): r.get("Emphysema") for r in rcsv(LABELS)}
    on_disk = {p.name.replace(".nii.gz", "") for p in (ROOT / "data/raw/ct_rate/volumes").glob("valid_*.nii.gz")}
    on_disk |= {p.name.replace(".nii.gz", "") for p in CTRATE_DATASETS.rglob("valid_*.nii.gz")}
    groups = defaultdict(list)
    for name, m in meta.items():
        groups[name.rsplit("_", 1)[0]].append((name, m))
    rows, per_patient = [], defaultdict(list)
    for scan, recs in sorted(groups.items()):
        if len(recs) < 2:
            continue
        ks = {n: kernel_token(m.get("ConvolutionKernel", "")) for n, m in recs}
        soft = sorted(n for n in ks if ks[n] in soft_kernels)
        sharp = sorted(n for n in ks if ks[n] not in soft_kernels)
        if not soft or not sharp:
            continue
        patient = scan.rsplit("_", 1)[0]
        s, o = sharp[0], soft[0]
        same = all(meta[s].get(f) == meta[o].get(f) for f in ("StudyDate", "ManufacturerModelName", "CTDIvol", "Exposure", "TableHeight"))
        per_patient[patient].append({"scan": scan, "sharp": s, "soft": o, "sharp_kernel": ks[s], "soft_kernel": ks[o],
                                     "kernel_pair": f"{ks[s]} / {ks[o]}", "manufacturer": meta[o].get("Manufacturer"),
                                     "same_acquisition_fields_identical": same,
                                     "sharp_z_mm": meta[s].get("ZSpacing"), "soft_z_mm": meta[o].get("ZSpacing"),
                                     "sharp_xy": meta[s].get("XYSpacing"), "soft_xy": meta[o].get("XYSpacing"),
                                     "other_reconstructions": ";".join(n for n in ks if n not in (s, o)),
                                     "report_label_emphysema": labels.get(o),
                                     "both_on_disk": s in on_disk and o in on_disk, "sharp_on_disk": s in on_disk, "soft_on_disk": o in on_disk})
    for patient, lst in sorted(per_patient.items()):
        lst = sorted(lst, key=lambda x: x["scan"])
        c = lst[0]
        status = em3.get(patient, "not in EM3 pool")
        excl = []
        if patient == real("case047"):
            excl.append(real("case047 (laterality not verified)"))
        if not c["same_acquisition_fields_identical"]:
            excl.append("acquisition fields differ")
        rows.append({"patient": patient, **c, "scans_with_pairs_for_patient": len(lst), "existing_cohort_B_pair": patient in existing,
                     "em3_status": status, "overlap_cohort_A": status == "cohort A", "reader_seen": status == "excluded: reader-seen",
                     "excluded": "; ".join(excl), "eligible": not excl,
                     "selection_reason": "same patient-scan id, >= 1 soft and >= 1 non-soft kernel (scripts/ctrate_fetch soft list); metadata and report label only"})
    elig = [r for r in rows if r["eligible"]]
    def cnt(f):
        return {str(k): sum(1 for r in elig if f(r) == k) for k in sorted({f(r) for r in elig}, key=str)}
    summary = {"patients_with_sharp_soft_pair": len(rows), "eligible": len(elig), "excluded": len(rows) - len(elig),
               "eligible_both_on_disk": sum(r["both_on_disk"] for r in elig), "eligible_one_on_disk": sum(r["sharp_on_disk"] != r["soft_on_disk"] for r in elig),
               "eligible_none_on_disk": sum(not r["sharp_on_disk"] and not r["soft_on_disk"] for r in elig),
               "eligible_report_positive": sum(r["report_label_emphysema"] == "1" for r in elig),
               "by_kernel_pair": cnt(lambda r: r["kernel_pair"]), "by_em3_status": cnt(lambda r: r["em3_status"]),
               "existing_15_included": sum(r["existing_cohort_B_pair"] for r in elig),
               "eligible_new_both_on_disk_not_reader_seen": sum(r["both_on_disk"] and not r["existing_cohort_B_pair"] and not r["reader_seen"] for r in elig)}
    return {"rows": rows, "summary": summary}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("stage", choices=["regional", "preproc", "analyse"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--pairs", nargs="*", default=["case066_a", "case024_a", "case003_a"])
    a = ap.parse_args()
    a.pairs = real(a.pairs)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    a.out = str(ROOT / a.out) if not Path(a.out).is_absolute() else a.out
    return {"regional": cmd_regional, "preproc": cmd_preproc, "analyse": cmd_analyse}[a.stage](a)


if __name__ == "__main__":
    sys.exit(main())
