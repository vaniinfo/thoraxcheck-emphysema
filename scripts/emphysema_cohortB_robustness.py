"""EM12: Cohort B segmentation-controlled reconstruction robustness (docs/emphysema/24_cohortB_protocol.md, frozen 2026-12-21). Core env.

Stage "measure" (CPU, per pair; every value on the ORIGINAL grid of each reconstruction, CT values never interpolated):
  arm A  each reconstruction with its own valid-lung mask (EM1 definition: lobes eroded 1 voxel minus airways dilated 1 voxel)
  arm B  the SOFT valid-lung mask used in both: mapped into the sharp grid through the two affines (nearest neighbour)
  arm C  the intersection of the soft mask and the sharp mask, mapped into each grid
  mapping validation: Dice(mapped soft valid lung, sharp valid lung), lung-centroid offset (mm), body-outline Dice (HU > -500).
  Pairs failing body Dice >= 0.95 and centroid offset <= 3 mm are 'mapping not validated' and get no arm B / C values.
  factors: lung volume, lobe Dice (soft lobes mapped to sharp), airway-in-lung volume, aorta noise (robust SD), spacing, kernel,
  share of valid lung at <= -1024 HU (clipping / padding), LAA-950 with the valid lung eroded a further 2 mm (partial volume),
  threshold curve -1000..-850 HU in 10 HU steps (arm A).
Stage "stats": paired statistics per protocol section 4 (quantitative part) -> stats.json, pairs.csv, Bland-Altman figures.
Model outputs are added by stage "models" (reads the model run folders; never re-runs a model).

Usage:
  .venv/Scripts/python.exe scripts/emphysema_cohortB_robustness.py measure --out runs/EM12_cohortB_<time> [--workers 4]
  .venv/Scripts/python.exe scripts/emphysema_cohortB_robustness.py stats --out runs/EM12_cohortB_<time>
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import nibabel as nib  # noqa: E402
import numpy as np  # noqa: E402
from scipy import ndimage  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from lung_ct.agent.conditions import _load  # noqa: E402
from lung_ct.emphysema import densitometry as D  # noqa: E402

SAMPLE = ROOT / "runs/EM11_cohortB_manifest_20261221_191632/sample.csv"
EXISTING = ROOT / "runs/test_logs/cases_em_recon_pairs15.json"
NEWQC = ROOT / "runs/P1_qc_cohortB45_20261221_192455/run_manifest.json"
LOBE_FILES = {"RUL": "total/lung_upper_lobe_right", "RML": "total/lung_middle_lobe_right", "RLL": "total/lung_lower_lobe_right",
              "LUL": "total/lung_upper_lobe_left", "LLL": "total/lung_lower_lobe_left"}
THR = tuple(range(-1000, -845, 10))
BODY_DICE_MIN, CENTROID_MAX_MM = 0.95, 3.0
SEED = 20261221


def rcsv(p):
    with open(p, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def wcsv(p, rows):
    keys = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, keys)
        w.writeheader()
        w.writerows(rows)


def qc_records() -> dict:
    """scan -> QC record (ct file, laterality). New pairs: the combined Cohort B QC run (its verified copy if present);
    existing 15: the A1 run qc.json used by EM1 / EM7."""
    recs = {}
    for c in json.loads(EXISTING.read_text(encoding="utf-8")):
        recs[c["case"]] = json.loads((ROOT / "runs" / c["run"] / "qc.json").read_text(encoding="utf-8"))
    ver = sorted(ROOT.glob(f"runs/P1_qc_verified_{NEWQC.parent.name}_*/run_manifest.json"))
    src = ver[-1] if ver else NEWQC
    for c in json.loads(src.read_text(encoding="utf-8"))["cases"]:
        recs.setdefault(c["case_id"], c)
    return recs, str(src.relative_to(ROOT))


def ct_file(rec) -> Path:
    p = Path(rec["ct"]["file"])
    return p if p.is_absolute() else ROOT / p


def load(scan, rec):
    img = nib.load(str(ct_file(rec)))
    hu = np.asanyarray(img.dataobj)
    hu = hu.astype(np.int16) if np.all(np.mod(hu[::9, ::9, ::9], 1) == 0) else hu.astype(np.float32)
    seg = ROOT / "data/derived" / scan / "segmentation"
    lobes = {k: _load(seg, rel, img) for k, rel in LOBE_FILES.items()}
    aw = _load(seg, "lung_vessels/lung_airways", img)
    aorta = _load(seg, "total/aorta", img)
    sp = np.sqrt((img.affine[:3, :3] ** 2).sum(axis=0))
    return img, hu, lobes, aw, aorta, sp


def map_mask(mask_src, aff_src, aff_dst, shape_dst):
    """Nearest-neighbour sampling of a label from the source grid onto the destination grid via the affines (no CT interpolation)."""
    M = np.linalg.inv(aff_src) @ aff_dst
    return ndimage.affine_transform(mask_src.astype(np.uint8), M[:3, :3], offset=M[:3, 3], output_shape=shape_dst, order=0,
                                    mode="constant", cval=0).astype(bool)


def dice(a, b):
    s = a.sum() + b.sum()
    return round(float(2 * (a & b).sum() / s), 4) if s else None


def centroid_mm(mask, aff):
    idx = np.argwhere(mask)
    return (aff @ np.append(idx.mean(0), 1.0))[:3] if idx.size else None


def body(hu):
    return ndimage.binary_opening(hu > -500, iterations=2)


def stats_in(hu, m, vml):
    return D._stats(hu[m], vml, THR)


def noise_sd(hu, aorta):
    if aorta is None or not aorta.any():
        return None
    core = ndimage.binary_erosion(aorta, iterations=3)
    core = core if core.sum() > 200 else aorta
    v = hu[core].astype(np.float32)
    return round(float(1.4826 * np.median(np.abs(v - np.median(v)))), 1)


def summary(st):
    return {"laa950": st["laa_pct"]["-950"], "laa910": st["laa_pct"]["-910"], "perc15": st["perc15_hu"], "mean_hu": st["mean_hu"],
            "volume_ml": st["volume_ml"], "lav950_ml": st["lav_ml"]["-950"]}


def one_pair(args):
    row, recs = args
    t0 = time.time()
    out = {"patient_id": row["patient_id"], "sharp": row["sharp_volume"], "soft": row["soft_volume"], "kernel_pair": f"{row['sharp_kernel']} / {row['soft_kernel']}",
           "manufacturer": row["manufacturer"], "in_sample": row["in_sample"]}
    try:
        L = {}
        for role in ("sharp", "soft"):
            scan = row[f"{role}_volume"]
            rec = recs.get(scan)
            if rec is None:
                raise RuntimeError(f"{scan}: no QC record")
            lat = (rec.get("laterality") or {})
            if lat.get("verified") is False and "carried" not in str(lat.get("reason", "")):
                out[f"{role}_laterality_note"] = lat.get("reason")
            img, hu, lobes, aw, aorta, sp = load(scan, rec)
            if any(v is None for v in lobes.values()):
                raise RuntimeError(f"{scan}: lobe masks missing")
            d = D.measure(hu, lobes, aw, sp, THR)
            masks = d.pop("masks")
            valid = masks["valid"]
            vml = d["voxel_ml"]
            lung = np.any(list(lobes.values()), axis=0)
            L[role] = dict(img=img, hu=hu, lobes=lobes, valid=valid, lung=lung, vml=vml, d=d, sp=sp)
            out[f"{role}_A"] = summary(d["regions"]["lung"])
            out[f"{role}_A_lobes_laa950"] = {k: d["regions"][k]["laa_pct"]["-950"] for k in D.LOBES}
            out[f"{role}_threshold_curve"] = [x["laa_pct"] for x in d["threshold_curve"]]
            out[f"{role}_noise_sd_hu"] = noise_sd(hu, aorta)
            out[f"{role}_spacing_mm"] = [round(float(s), 4) for s in sp]
            out[f"{role}_airway_in_lung_ml"] = round(d["exclusions"]["airway_voxels_inside_lung_mask"] * vml, 2) if d["exclusions"]["airway_voxels_inside_lung_mask"] is not None else None
            out[f"{role}_clip_share_pct"] = round(100.0 * float((hu[valid] <= -1024).mean()), 3)
            er = ndimage.binary_erosion(valid, iterations=max(1, int(round(2.0 / float(min(sp))))))
            out[f"{role}_laa950_eroded2mm"] = round(100.0 * float((hu[er] < -950).mean()), 3) if er.any() else None
            del aw, aorta
        S, O = L["sharp"], L["soft"]
        A_s, A_o = S["img"].affine, O["img"].affine
        soft_on_sharp = map_mask(O["valid"], A_o, A_s, S["hu"].shape)
        sharp_on_soft = map_mask(S["valid"], A_s, A_o, O["hu"].shape)
        body_on_sharp = map_mask(body(O["hu"]), A_o, A_s, S["hu"].shape)
        c_s, c_o = centroid_mm(S["lung"], A_s), centroid_mm(O["lung"], A_o)
        val = {"valid_lung_dice": dice(soft_on_sharp, S["valid"]), "body_dice": dice(body_on_sharp, body(S["hu"])),
               "lung_centroid_offset_mm": round(float(np.linalg.norm(c_s - c_o)), 2)}
        val["mapping_validated"] = bool(val["body_dice"] is not None and val["body_dice"] >= BODY_DICE_MIN and val["lung_centroid_offset_mm"] <= CENTROID_MAX_MM)
        out["mapping"] = val
        out["lobe_dice"] = {k: dice(map_mask(O["lobes"][k], A_o, A_s, S["hu"].shape), S["lobes"][k]) for k in D.LOBES}
        if val["mapping_validated"]:
            out["sharp_B"] = summary(stats_in(S["hu"], soft_on_sharp, S["vml"]))
            out["soft_B"] = out["soft_A"]
            inter_sharp = S["valid"] & soft_on_sharp
            inter_soft = O["valid"] & sharp_on_soft
            out["sharp_C"] = summary(stats_in(S["hu"], inter_sharp, S["vml"]))
            out["soft_C"] = summary(stats_in(O["hu"], inter_soft, O["vml"]))
        out["status"] = "ok"
    except Exception as e:  # reported, never dropped
        out["status"] = f"failed: {type(e).__name__}: {e}"
        out["traceback"] = traceback.format_exc()
    out["seconds"] = round(time.time() - t0, 1)
    return out


def cmd_measure(a):
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    recs, qc_src = qc_records()
    rows = rcsv(SAMPLE)
    done = {}
    pf = out / "pairs_measure.jsonl"
    if pf.exists():
        for line in pf.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if r["status"] == "ok":
                done[r["patient_id"]] = r
    todo = [r for r in rows if r["patient_id"] not in done]
    print(f"{len(rows)} pairs, {len(done)} already measured, {len(todo)} to do; QC source {qc_src}", flush=True)
    with ProcessPoolExecutor(a.workers) as ex, open(pf, "a", encoding="utf-8") as f:
        for r in ex.map(one_pair, [(r, recs) for r in todo]):
            f.write(json.dumps(r) + "\n")
            f.flush()
            print(f"[{r['patient_id']}] {r['status']} {r['seconds']} s", flush=True)
    man = {"run_id": out.name, "stage": "measure", "updated_utc": datetime.now(timezone.utc).isoformat(), "protocol": "docs/emphysema/24_cohortB_protocol.md",
           "sample": str(SAMPLE.relative_to(ROOT)), "qc_source": qc_src, "thresholds_hu": list(THR),
           "mapping_rule": {"body_dice_min": BODY_DICE_MIN, "centroid_max_mm": CENTROID_MAX_MM}}
    (out / "run_manifest_measure.json").write_text(json.dumps(man, indent=1), encoding="utf-8")
    return 0


# ---------------------------------------------------------------- statistics

def boot_ci(d, n=5000, seed=SEED):
    rng = np.random.default_rng(seed)
    d = np.asarray(d, float)
    meds = np.median(d[rng.integers(0, len(d), (n, len(d)))], axis=1)
    return [round(float(np.percentile(meds, 2.5)), 3), round(float(np.percentile(meds, 97.5)), 3)]


def paired(sh, so):
    sh, so = np.asarray(sh, float), np.asarray(so, float)
    d = sh - so
    q1, q3 = np.percentile(d, [25, 75])
    mean, sd = float(d.mean()), float(d.std(ddof=1)) if len(d) > 1 else 0.0
    return {"n": int(len(d)), "median_diff": round(float(np.median(d)), 3), "iqr": [round(float(q1), 3), round(float(q3), 3)],
            "median_diff_ci95_boot": boot_ci(d), "median_abs_diff": round(float(np.median(np.abs(d))), 3),
            "bland_altman": {"bias": round(mean, 3), "loa_low": round(mean - 1.96 * sd, 3), "loa_high": round(mean + 1.96 * sd, 3)},
            "sharp_higher": f"{int((d > 0).sum())} / {len(d)}", "soft_median": round(float(np.median(so)), 3), "sharp_median": round(float(np.median(sh)), 3)}


def cmd_stats(a):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    out = Path(a.out)
    rows = [json.loads(l) for l in (out / "pairs_measure.jsonl").read_text(encoding="utf-8").splitlines()]
    last = {}
    for r in rows:
        last[r["patient_id"]] = r
    rows = list(last.values())
    ok = [r for r in rows if r["status"] == "ok"]
    res = {"pairs": len(rows), "ok": len(ok), "failed": [{"patient_id": r["patient_id"], "status": r["status"]} for r in rows if r["status"] != "ok"],
           "mapping_validated": sum(r["mapping"]["mapping_validated"] for r in ok), "arms": {}, "strata": {}}
    measures = ("laa950", "laa910", "perc15", "mean_hu", "volume_ml", "lav950_ml")
    def strat(r):
        return "kernel only (Siemens)" if r["manufacturer"].upper().startswith("SIEMENS") else "kernel + geometry (Philips)"
    groups = {"all": ok, "kernel only (Siemens)": [r for r in ok if strat(r) == "kernel only (Siemens)"],
              "kernel + geometry (Philips)": [r for r in ok if strat(r) == "kernel + geometry (Philips)"],
              "existing 15": [r for r in ok if r["in_sample"] == "existing 15"], "new 45": [r for r in ok if r["in_sample"].startswith("new")]}
    for arm in ("A", "B", "C"):
        res["arms"][arm] = {}
        for g, rs in groups.items():
            rs = [r for r in rs if f"sharp_{arm}" in r]
            if not rs:
                continue
            res["arms"][arm][g] = {m: paired([r[f"sharp_{arm}"][m] for r in rs], [r[f"soft_{arm}"][m] for r in rs]) for m in measures}
    res["lobar_A"] = {k: paired([r["sharp_A_lobes_laa950"][k] for r in ok if r["sharp_A_lobes_laa950"][k] is not None and r["soft_A_lobes_laa950"][k] is not None],
                                [r["soft_A_lobes_laa950"][k] for r in ok if r["sharp_A_lobes_laa950"][k] is not None and r["soft_A_lobes_laa950"][k] is not None]) for k in D.LOBES}
    res["threshold_curve_A"] = {"thresholds_hu": list(THR),
                                "median_sharp": [round(float(np.median([r["sharp_threshold_curve"][i] for r in ok])), 3) for i in range(len(THR))],
                                "median_soft": [round(float(np.median([r["soft_threshold_curve"][i] for r in ok])), 3) for i in range(len(THR))]}
    res["factors"] = {"lobe_dice_median": {k: round(float(np.median([r["lobe_dice"][k] for r in ok if r["lobe_dice"][k] is not None])), 4) for k in D.LOBES},
                      "valid_lung_dice_median": round(float(np.median([r["mapping"]["valid_lung_dice"] for r in ok])), 4),
                      "body_dice_min": min(r["mapping"]["body_dice"] for r in ok), "centroid_offset_max_mm": max(r["mapping"]["lung_centroid_offset_mm"] for r in ok),
                      "noise": paired([r["sharp_noise_sd_hu"] for r in ok if r["sharp_noise_sd_hu"] and r["soft_noise_sd_hu"]],
                                      [r["soft_noise_sd_hu"] for r in ok if r["sharp_noise_sd_hu"] and r["soft_noise_sd_hu"]]),
                      "airway_in_lung_ml": paired([r["sharp_airway_in_lung_ml"] for r in ok], [r["soft_airway_in_lung_ml"] for r in ok]),
                      "clip_share_pct": paired([r["sharp_clip_share_pct"] for r in ok], [r["soft_clip_share_pct"] for r in ok]),
                      "laa950_eroded2mm": paired([r["sharp_laa950_eroded2mm"] for r in ok], [r["soft_laa950_eroded2mm"] for r in ok])}
    flat = []
    for r in ok:
        f = {"patient_id": r["patient_id"], "kernel_pair": r["kernel_pair"], "stratum": strat(r), "in_sample": r["in_sample"], **{f"map_{k}": v for k, v in r["mapping"].items()}}
        for arm in ("A", "B", "C"):
            for role in ("sharp", "soft"):
                for m, v in (r.get(f"{role}_{arm}") or {}).items():
                    f[f"{m}_{arm}_{role}"] = v
        for k in ("sharp_noise_sd_hu", "soft_noise_sd_hu", "sharp_clip_share_pct", "soft_clip_share_pct", "sharp_laa950_eroded2mm", "soft_laa950_eroded2mm",
                  "sharp_airway_in_lung_ml", "soft_airway_in_lung_ml"):
            f[k] = r[k]
        f.update({f"lobe_dice_{k}": v for k, v in r["lobe_dice"].items()})
        flat.append(f)
    wcsv(out / "pairs.csv", flat)
    fig, axs = plt.subplots(1, 3, figsize=(15, 4.6))
    for ax, arm in zip(axs, ("A", "B", "C")):
        rs = [r for r in ok if f"sharp_{arm}" in r]
        sh = np.array([r[f"sharp_{arm}"]["laa950"] for r in rs])
        so = np.array([r[f"soft_{arm}"]["laa950"] for r in rs])
        m, d = (sh + so) / 2, sh - so
        col = ["#1f77b4" if strat(r).startswith("kernel only") else "#d62728" for r in rs]
        ax.scatter(m, d, c=col, s=18)
        if len(d) > 1:
            b, s = d.mean(), d.std(ddof=1)
            for y in (b, b - 1.96 * s, b + 1.96 * s):
                ax.axhline(y, ls="--", c="grey", lw=1)
        ax.set_title(f"Arm {arm}: LAA-950 sharp - soft (n={len(rs)})", fontsize=10)
        ax.set_xlabel("mean of sharp and soft (%)")
        ax.set_ylabel("sharp - soft (points)")
    fig.suptitle("Bland-Altman, LAA-950; blue = Siemens kernel-only pairs, red = Philips kernel + geometry pairs", fontsize=10)
    fig.tight_layout()
    fig.savefig(out / "bland_altman_laa950_arms.png", dpi=100)
    plt.close(fig)
    (out / "stats_quant.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("pairs", "ok", "mapping_validated", "failed")}, indent=1))
    for arm in ("A", "B", "C"):
        if "all" in res["arms"].get(arm, {}):
            print(arm, "LAA-950", res["arms"][arm]["all"]["laa950"])
    return 0


# ---------------------------------------------------------------- model outputs (protocol section 4; reads stored outputs only)

PX04_COLIPRI = [ROOT / "runs/PX04_colipri_emphysema_20261221_220345"]
PX04_CTCLIP = [ROOT / "runs/PX04_ctclip_emphysema_20261221_124916", ROOT / "runs/PX04_ctclip_emphysema_20261221_220935"]
EM3_DEV = ROOT / "runs/EM3_cohort_20261221_130429/development_set.csv"
TR02_FIT = ROOT / "runs/TR02_calibration_20261127_053515/fit_half.json"
NVR_RUNS = [ROOT / "runs/PX05_nvreason_emphysema_cohortB90_20261221_221259", ROOT / "runs/PX05_nvreason_emphysema_recon_20261221_144815"]


def _unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def model_margins(dirs):
    """scan -> (margin, score); margin = img.pos - img.neg on ens_embed text (target emphysema), text from the FIRST run (EM7 rule)."""
    t = np.load(next(dirs[0].glob("text_*.npz")))
    npair = len({k.split("|")[1] for k in t.files if k.startswith("emphysema|")})
    pe = _unit(np.mean([_unit(t[f"emphysema|{i}|pos"]) for i in range(npair)], axis=0))
    ne = _unit(np.mean([_unit(t[f"emphysema|{i}|neg"]) for i in range(npair)], axis=0))
    out, src = {}, {}
    for d in dirs:
        z = np.load(next(d.glob("image_*.npz")))
        sc = {r["scan"]: float(r["emphysema_ens_embed"]) for r in rcsv(d / "scores_wide.csv")}
        for s, e in zip([str(x) for x in z["scans"]], z["emb"]):
            out[s] = (float(e @ pe - e @ ne), sc.get(s))
            src[s] = d.name
    return out, src


def icc_a1(x, y):
    """ICC(A,1): two-way random effects, absolute agreement, single measurement (McGraw and Wong 1996)."""
    Y = np.c_[np.asarray(x, float), np.asarray(y, float)]
    n, k = Y.shape
    gm = Y.mean()
    msr = k * ((Y.mean(1) - gm) ** 2).sum() / (n - 1)
    msc = n * ((Y.mean(0) - gm) ** 2).sum() / (k - 1)
    mse = ((Y - Y.mean(1, keepdims=True) - Y.mean(0, keepdims=True) + gm) ** 2).sum() / ((n - 1) * (k - 1))
    return float((msr - mse) / (msr + (k - 1) * mse + k / n * (msc - mse)))


def auroc(v, y):
    v, y = np.asarray(v, float), np.asarray(y, int)
    p, q = v[y == 1], v[y == 0]
    if not len(p) or not len(q):
        return None
    return round(float(((p[:, None] > q[None]).sum() + 0.5 * (p[:, None] == q[None]).sum()) / (len(p) * len(q))), 3)


def classifier_p(scan):
    """Latest COLIPRI condition-classifier emphysema p_present for a scan across P3_colipri_* runs (None if never run)."""
    for f in sorted(ROOT.glob(f"runs/P3_colipri_*/{scan}/classifier.json"), key=lambda p: p.parts[-3][-15:], reverse=True):
        d = json.loads(f.read_text(encoding="utf-8"))
        for x in d["findings"]:
            if x["key"] == "emphysema":
                return x["p_present"], f.parts[-3]
    return None, None


def nvr_answers(scan):
    from lung_ct.emphysema import active as A
    for d in NVR_RUNS:
        if (d / scan / "P2.json").exists():
            fl = {p: json.loads((d / scan / f"{p}.json").read_text(encoding="utf-8"))["reading"]["first_line_answer"]
                  for p in ("P2", "P7") if (d / scan / f"{p}.json").exists()}
            return A.nvreason_presence(fl), fl, d.name
        csvp = d / "answers_px05_reader_v3.csv"
        if csvp.exists():
            fl = {r["prompt"]: r["first_line_answer"] for r in rcsv(csvp) if r["case"] == scan and r["prompt"] in ("P2", "P7")}
            if fl:
                return A.nvreason_presence(fl), fl, d.name
    return None, {}, None


def cmd_models(a):
    from scipy.stats import spearmanr
    out = Path(a.out)
    rows = rcsv(SAMPLE)
    dev = [r["scan_id"] for r in rcsv(EM3_DEV)]
    cut = json.loads(TR02_FIT.read_text(encoding="utf-8"))["cutoffs"]["Emphysema"]["cutoff"]
    res = {"protocol": "docs/emphysema/24_cohortB_protocol.md section 4", "pairs": len(rows), "models": {},
           "comparability_rule": "LAA-950 point differences are never compared with raw score differences; cross-method only via development-SD units, Spearman and ICC."}
    per = {r["patient_id"]: {"patient_id": r["patient_id"], "kernel_pair": f"{r['sharp_kernel']}/{r['soft_kernel']}", "manufacturer": r["manufacturer"],
                             "in_sample": r["in_sample"], "report_label_TEAM_ONLY": int(r["report_label_emphysema_TEAM_ONLY"])} for r in rows}
    strata = {"all": lambda r: True, "kernel only (Siemens)": lambda r: r["manufacturer"].upper().startswith("SIEMENS"),
              "kernel + geometry (Philips)": lambda r: not r["manufacturer"].upper().startswith("SIEMENS"),
              "existing 15": lambda r: r["in_sample"] == "existing 15", "new 45": lambda r: r["in_sample"].startswith("new")}
    for mname, dirs in (("COLIPRI", PX04_COLIPRI), ("CT-CLIP", PX04_CTCLIP)):
        mg, src = model_margins(dirs)
        dv = np.array([mg[s][0] for s in dev if s in mg])
        dsd, dsd_score = float(np.std(dv)), float(np.std([mg[s][1] for s in dev if s in mg and mg[s][1] is not None]))
        info = {"runs": [d.name for d in dirs], "dev_n": int(dv.size), "dev_margin_sd": round(dsd, 6), "dev_score_sd": round(dsd_score, 6),
                "missing_scans": [], "strata": {}}
        for r in rows:
            for role in ("sharp", "soft"):
                s = r[f"{role}_volume"]
                if s in mg:
                    per[r["patient_id"]][f"{mname}_margin_{role}"] = round(mg[s][0], 6)
                    per[r["patient_id"]][f"{mname}_score_{role}"] = mg[s][1]
                else:
                    info["missing_scans"].append(s)
        for g, f in strata.items():
            rs = [r for r in rows if f(r) and f"{mname}_margin_sharp" in per[r["patient_id"]] and f"{mname}_margin_soft" in per[r["patient_id"]]]
            if len(rs) < 3:
                continue
            msh = np.array([per[r["patient_id"]][f"{mname}_margin_sharp"] for r in rs])
            mso = np.array([per[r["patient_id"]][f"{mname}_margin_soft"] for r in rs])
            ssh = np.array([per[r["patient_id"]][f"{mname}_score_sharp"] for r in rs], float)
            sso = np.array([per[r["patient_id"]][f"{mname}_score_soft"] for r in rs], float)
            dz = (msh - mso) / dsd
            info["strata"][g] = {"n": len(rs), "score": paired(ssh, sso), "margin": paired(msh, mso),
                                 "margin_diff_dev_sd": {"median": round(float(np.median(dz)), 3), "median_abs": round(float(np.median(np.abs(dz))), 3),
                                                        "iqr": [round(float(x), 3) for x in np.percentile(dz, [25, 75])], "ci95_boot": boot_ci(dz)},
                                 "spearman_margin": round(float(spearmanr(msh, mso)[0]), 3), "icc_a1_margin": round(icc_a1(msh, mso), 3),
                                 "spearman_score": round(float(spearmanr(ssh, sso)[0]), 3), "icc_a1_score": round(icc_a1(ssh, sso), 3)}
        y = [per[r["patient_id"]]["report_label_TEAM_ONLY"] for r in rows if f"{mname}_margin_sharp" in per[r["patient_id"]]]
        info["report_label_auroc_descriptive"] = {role: auroc([per[r["patient_id"]][f"{mname}_margin_{role}"] for r in rows if f"{mname}_margin_sharp" in per[r["patient_id"]]], y)
                                                  for role in ("sharp", "soft")}
        for r in rows:
            for role in ("sharp", "soft"):
                if f"{mname}_margin_{role}" in per[r["patient_id"]]:
                    per[r["patient_id"]][f"{mname}_margin_{role}_dev_sd_units"] = round(per[r["patient_id"]][f"{mname}_margin_{role}"] / dsd, 3)
        res["models"][mname] = info
    # LAA-950 (arm A) in the same development-SD units as EM7: z on log10(LAA + 0.1), development mean / SD (ddof 0)
    meas = {}
    for line in (out / "pairs_measure.jsonl").read_text(encoding="utf-8").splitlines():
        m_ = json.loads(line)
        if m_["status"] == "ok":
            meas[m_["patient_id"]] = m_
    dl = np.log10(np.array([float(r["proxy_laa950_pct"]) for r in rcsv(EM3_DEV) if r["proxy_laa950_pct"] not in ("", None)]) + 0.1)
    lmu, lsd = float(dl.mean()), float(dl.std())
    linfo = {"definition": "z = (log10(LAA-950 % + 0.1) - development mean) / development SD (EM7 rule), arm A", "dev_n": int(dl.size),
             "dev_mean": round(lmu, 4), "dev_sd": round(lsd, 4), "strata": {}}
    for r in rows:
        mm = meas.get(r["patient_id"])
        if mm:
            for role in ("sharp", "soft"):
                per[r["patient_id"]][f"laa950_A_z_{role}"] = round((np.log10(mm[f"{role}_A"]["laa950"] + 0.1) - lmu) / lsd, 3)
    for g, f in strata.items():
        rs = [r for r in rows if f(r) and "laa950_A_z_sharp" in per[r["patient_id"]]]
        if len(rs) < 3:
            continue
        zs = np.array([per[r["patient_id"]]["laa950_A_z_sharp"] for r in rs])
        zo = np.array([per[r["patient_id"]]["laa950_A_z_soft"] for r in rs])
        linfo["strata"][g] = {"n": len(rs), "median_diff_dev_sd": round(float(np.median(zs - zo)), 3), "ci95_boot": boot_ci(zs - zo),
                              "spearman": round(float(spearmanr(zs, zo)[0]), 3), "icc_a1": round(icc_a1(zs, zo), 3)}
    res["laa950_standardised"] = linfo
    # COLIPRI condition classifier, frozen TR02 cut-off
    cl = {"cutoff": cut, "rule": "present if p_present >= cutoff (p_present stored to 4 decimals)", "runs_used": {}, "missing": [], "changed": []}
    agree = n = 0
    for r in rows:
        p = per[r["patient_id"]]
        for role in ("sharp", "soft"):
            v, run = classifier_p(r[f"{role}_volume"])
            p[f"classifier_p_{role}"] = v
            if v is None:
                cl["missing"].append(r[f"{role}_volume"])
            else:
                cl["runs_used"][run] = cl["runs_used"].get(run, 0) + 1
        if p["classifier_p_sharp"] is not None and p["classifier_p_soft"] is not None:
            a_, b_ = p["classifier_p_sharp"] >= cut, p["classifier_p_soft"] >= cut
            n += 1
            agree += a_ == b_
            if a_ != b_:
                cl["changed"].append({"patient_id": r["patient_id"], "kernel_pair": p["kernel_pair"], "sharp": "present" if a_ else "absent",
                                      "soft": "present" if b_ else "absent", "p_sharp": p["classifier_p_sharp"], "p_soft": p["classifier_p_soft"]})
    cl.update(pairs_compared=n, same_class=agree, present_sharp=sum(1 for x in per.values() if x["classifier_p_sharp"] is not None and x["classifier_p_sharp"] >= cut),
              present_soft=sum(1 for x in per.values() if x["classifier_p_soft"] is not None and x["classifier_p_soft"] >= cut))
    res["colipri_condition_classifier"] = cl
    # NV-Reason-CT presence (severity not analysed)
    nv = {"runs": [d.name for d in NVR_RUNS], "per_reconstruction": {}, "missing": [], "agreement_table": {}, "changed": []}
    for role in ("sharp", "soft"):
        cnt = {"present": 0, "absent": 0, "indeterminate": 0, "invalid_response": 0}
        contra = p7_unreadable = tot = 0
        for r in rows:
            pr, fl, run = nvr_answers(r[f"{role}_volume"])
            p = per[r["patient_id"]]
            if pr is None:
                nv["missing"].append(r[f"{role}_volume"])
                p[f"nvr_presence_{role}"] = None
                continue
            tot += 1
            cnt[pr["presence"]] += 1
            contra += pr["raw_contradiction"]
            p7_unreadable += (fl.get("P7") or "") in ("unreadable", "")
            p[f"nvr_presence_{role}"] = pr["presence"]
            p[f"nvr_P2_{role}"], p[f"nvr_P7_first_line_{role}"], p[f"nvr_contradiction_{role}"], p[f"nvr_run_{role}"] = fl.get("P2"), fl.get("P7"), pr["raw_contradiction"], run
        nv["per_reconstruction"][role] = {"n": tot, **cnt, "raw_P2_P7_contradictions": contra, "P7_unreadable_or_empty": p7_unreadable}
    for p in per.values():
        if p.get("nvr_presence_sharp") and p.get("nvr_presence_soft"):
            k = f"{p['nvr_presence_sharp']} (sharp) / {p['nvr_presence_soft']} (soft)"
            nv["agreement_table"][k] = nv["agreement_table"].get(k, 0) + 1
            if p["nvr_presence_sharp"] != p["nvr_presence_soft"]:
                nv["changed"].append({"patient_id": p["patient_id"], "kernel_pair": p["kernel_pair"], "sharp": p["nvr_presence_sharp"], "soft": p["nvr_presence_soft"]})
    nv["same_presence"] = sum(1 for p in per.values() if p.get("nvr_presence_sharp") and p["nvr_presence_sharp"] == p.get("nvr_presence_soft"))
    res["nvreason_presence"] = nv
    res["updated_utc"] = datetime.now(timezone.utc).isoformat()
    wcsv(out / "pairs_models.csv", list(per.values()))
    (out / "stats_models.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    for m, i in res["models"].items():
        s = i["strata"].get("all", {})
        print(m, "n", s.get("n"), "missing", len(i["missing_scans"]), "margin diff (dev SD)", s.get("margin_diff_dev_sd"), "spearman", s.get("spearman_margin"), "ICC", s.get("icc_a1_margin"))
    print("classifier", {k: cl[k] for k in ("pairs_compared", "same_class", "present_sharp", "present_soft")}, "missing", len(cl["missing"]), "changed", len(cl["changed"]))
    print("NV-Reason", nv["per_reconstruction"], "same", nv["same_presence"], "missing", len(nv["missing"]))
    return 0


def cmd_posthoc(a):
    """POST-HOC, descriptive (Phase 5 brief section 2): results split by CT-RATE report label, after the external reviewer's
    calculations. Not part of the frozen protocol; no new hypothesis. Report-negative is not disease-free."""
    out = Path(a.out)
    m = rcsv(out / "pairs_models.csv")
    cut = json.loads(TR02_FIT.read_text(encoding="utf-8"))["cutoffs"]["Emphysema"]["cutoff"]
    res = {"status": "POST-HOC DESCRIPTIVE (Phase 5 brief section 2); not prespecified; report labels are not a reference standard; "
                     "report-negative does not mean disease-free", "bootstrap": "5,000 patient resamples, seed 20261221, CI of the median",
           "groups": {}, "classifier_cutoff": cut}
    rows = []
    for lab, name in (("0", "report-negative"), ("1", "report-positive"), (None, "all")):
        rs = [r for r in m if lab is None or r["report_label_TEAM_ONLY"] == lab]
        g = {"n": len(rs)}
        for model in ("COLIPRI", "CT-CLIP"):
            d = np.array([float(r[f"{model}_margin_sharp_dev_sd_units"]) - float(r[f"{model}_margin_soft_dev_sd_units"]) for r in rs])
            g[model] = {"signed_median_dev_sd": round(float(np.median(d)), 4), "signed_ci95": boot_ci(d),
                        "abs_median_dev_sd": round(float(np.median(np.abs(d))), 4), "abs_ci95": boot_ci(np.abs(d)),
                        "sharp_higher": f"{int((d > 0).sum())} / {len(d)}"}
            rows.append({"group": name, "n": len(rs), "model": model, **{k: (";".join(map(str, v)) if isinstance(v, list) else v) for k, v in g[model].items()}})
        for role in ("sharp", "soft"):
            g[f"nvreason_present_{role}"] = sum(r[f"nvr_presence_{role}"] == "present" for r in rs)
            pos = [float(r[f"classifier_p_{role}"]) >= cut for r in rs]
            g[f"classifier_present_{role}"] = int(sum(pos))
        g["nvreason_present_both"] = sum(r["nvr_presence_sharp"] == "present" and r["nvr_presence_soft"] == "present" for r in rs)
        g["nvreason_absent_both"] = sum(r["nvr_presence_sharp"] == "absent" and r["nvr_presence_soft"] == "absent" for r in rs)
        g["nvreason_discordant"] = sum(r["nvr_presence_sharp"] != r["nvr_presence_soft"] for r in rs)
        g["classifier_discordant"] = sum((float(r["classifier_p_sharp"]) >= cut) != (float(r["classifier_p_soft"]) >= cut) for r in rs)
        res["groups"][name] = g
    for role in ("sharp", "soft"):
        y = [r["report_label_TEAM_ONLY"] == "1" for r in m]
        p = [float(r[f"classifier_p_{role}"]) >= cut for r in m]
        res[f"classifier_vs_report_label_{role}"] = {"TP": sum(a and b for a, b in zip(y, p)), "FN": sum(a and not b for a, b in zip(y, p)),
                                                     "FP": sum(b and not a for a, b in zip(y, p)), "TN": sum(not a and not b for a, b in zip(y, p))}
        q = [r[f"nvr_presence_{role}"] == "present" for r in m]
        res[f"nvreason_vs_report_label_{role}"] = {"TP": sum(a and b for a, b in zip(y, q)), "FN": sum(a and not b for a, b in zip(y, q)),
                                                   "FP": sum(b and not a for a, b in zip(y, q)), "TN": sum(not a and not b for a, b in zip(y, q))}
    res["sample_size_note"] = "12 report-positive patients: medians and counts are unstable; a single patient moves the positive-group median; no test is done"
    (out / "stats_posthoc_by_label.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    wcsv(out / "posthoc_margin_by_label.csv", rows)
    print(json.dumps(res, indent=1))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("stage", choices=["measure", "stats", "models", "posthoc"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    a.out = str(ROOT / a.out) if not Path(a.out).is_absolute() else a.out
    return {"measure": cmd_measure, "stats": cmd_stats, "models": cmd_models, "posthoc": cmd_posthoc}[a.stage](a)


if __name__ == "__main__":
    sys.exit(main())
