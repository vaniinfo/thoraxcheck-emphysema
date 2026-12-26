"""EM17 (fine-texture sensitivity) and EM18 (lung-aware preprocessing), plan: docs/emphysema/29_preprocessing_experiments_PLAN.md.

Development patients only. The original preprocessing code is not modified; every variant is a separate input file
(written under <datasets>/ct_rate/derived_em17_em18/, outside the repository) or one documented parameter change.

CT-CLIP attribution: the CT-CLIP input function with scaled spacings is adapted
from CT-CLIP (I. E. Hamamci et al., github.com/ibrahimethemhamamci/CT-CLIP, commit a2a155c6), CC BY-NC-SA 4.0
(https://creativecommons.org/licenses/by-nc-sa/4.0/). Those parts keep that licence: non-commercial use, attribution,
share-alike. See THIRD_PARTY.md section 5.

Stages
  prepare-em18 --out <run>              (core env) input files for strategies A / A_repeat / B / C of the 12 selected scans
  prepare-em17 --out <run> --pairs ...  (core env) identity / noise / unsharp / blur / global-shift inputs for 6 pairs
  encode --model colipri|ctclip --run <run>   (model env) encode every job; raw pos/neg similarity, margin, score
  analyse --run <run>                   (core env) coverage of each input, development-SD units, tables
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))  # thoraxcheck-emphysema: scripts/ on the path for _paths
from _paths import CTRATE_DATASETS  # noqa: E402  thoraxcheck-emphysema: configured data roots (was hard-coded <datasets>/...)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
DERIVED = (CTRATE_DATASETS / "derived_em17_em18")
PROMPTS = ROOT / "configs" / "emphysema_clip_prompts_v1.json"
TARGET = "emphysema"
PX04_COLIPRI = ROOT / "runs/PX04_colipri_emphysema_20261221_184225"
PX04_CTCLIP = ROOT / "runs/PX04_ctclip_emphysema_20261221_124916"   # the full 480-scan CT-CLIP run
DEV = ROOT / "runs/EM3_cohort_20261221_130429/development_set.csv"
MARGIN_MM = 10.0


def rcsv(p):
    with open(p, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def ct_file(cid: str) -> Path:
    import model_input_windows as W
    return W.ct_path(cid)


def lobes_of(cid: str):
    from lung_ct.emphysema import coverage as C
    import nibabel as nib
    seg = ROOT / "data" / "derived" / cid / "segmentation" / "total"
    lob = {}
    img = None
    for k, fn in C.LOBES.items():
        p = seg / f"{fn}.nii.gz"
        if p.exists():
            img = nib.load(str(p))
            lob[k] = np.asanyarray(img.dataobj) > 0
        else:
            lob[k] = None
    if img is None:
        return None, None, None
    return lob, img.affine, [float(s) for s in img.header.get_zooms()[:3]]


def save_like(arr, affine, header, path: Path):
    import nibabel as nib
    path.parent.mkdir(parents=True, exist_ok=True)
    h = header.copy()
    h.set_data_dtype(np.int16)
    img = nib.Nifti1Image(arr.astype(np.int16), affine, h)
    img.set_sform(affine, code=1)
    img.set_qform(affine, code=1)
    h["scl_slope"], h["scl_inter"] = 1.0, 0.0
    nib.save(img, str(path))


def index_crop(img, lo, hi):
    """Cut by index (no interpolation); the affine origin moves to the new first voxel."""
    data = np.asanyarray(img.dataobj)
    sl = tuple(slice(int(a), int(b) + 1) for a, b in zip(lo, hi))
    A = img.affine.copy()
    A[:3, 3] = (img.affine @ np.array([lo[0], lo[1], lo[2], 1.0]))[:3]
    return data[sl], A


# ---------------------------------------------------------------- EM18
def cmd_prepare_em18(a) -> int:
    import nibabel as nib
    from lung_ct.emphysema import coverage as C
    run = Path(a.out)
    sel = rcsv(run / "selection.csv")
    jobs, skipped = [], []
    for r in sel:
        cid = r["scan"]
        src = ct_file(cid)
        jobs += [{"id": f"{cid}|A", "scan": cid, "variant": "A", "file": str(src)},
                 {"id": f"{cid}|A_repeat", "scan": cid, "variant": "A_repeat", "file": str(src)}]
        lob, A, sp = lobes_of(cid)
        if lob is None:
            skipped.append({"scan": cid, "reason": "no lobe masks"})
            continue
        rel = C.mask_reliability(lob, A, sp)
        if not rel["reliable"]:
            skipped.append({"scan": cid, "reason": "mask failed reliability screen: " + "; ".join(rel["reasons"])})
            continue
        img = nib.load(str(src))
        if not np.allclose(img.affine, A, atol=1e-3):
            skipped.append({"scan": cid, "reason": "mask and CT affine differ"})
            continue
        lung = np.any([v for v in lob.values() if v is not None], axis=0)
        n = np.array(lung.shape)
        bb = [np.nonzero(lung.any(axis=tuple(j for j in range(3) if j != i)))[0] for i in range(3)]
        lo = np.array([b.min() for b in bb])
        hi = np.array([b.max() for b in bb])
        c = (lo + hi) / 2.0
        # B: trim the far side so the array centre equals the lung centre on each axis
        h = np.floor(np.minimum(c, (n - 1) - c))
        blo, bhi = np.ceil(c - h).astype(int), np.floor(c + h).astype(int)
        arr, Ab = index_crop(img, blo, bhi)
        fb = DERIVED / "em18" / f"{cid}__B.nii.gz"
        save_like(arr, Ab, img.header, fb)
        jobs.append({"id": f"{cid}|B", "scan": cid, "variant": "B", "file": str(fb), "index_box": [blo.tolist(), bhi.tolist()],
                     "lung_centre_index": c.tolist(), "array_centre_after_cut": ((blo + bhi) / 2.0).tolist()})
        # C: lung bounding box + 10 mm, then the model's resampling with an isotropic target spacing that fits the box
        m = np.ceil(MARGIN_MM / np.asarray(sp)).astype(int)
        clo, chi = np.maximum(lo - m, 0), np.minimum(hi + m, n - 1)
        arr, Ac = index_crop(img, clo, chi)
        fc = DERIVED / "em18" / f"{cid}__C.nii.gz"
        save_like(arr, Ac, img.header, fc)
        ext = (chi - clo + 1) * np.asarray(sp)
        jobs.append({"id": f"{cid}|C", "scan": cid, "variant": "C", "file": str(fc), "index_box": [clo.tolist(), chi.tolist()],
                     "box_extent_mm": ext.round(1).tolist(), "colipri_spacing_mm": round(float(ext.max() / 192.0), 4),
                     "ctclip_factor": round(float(max(ext[0] / 360.0, ext[1] / 360.0, ext[2] / 360.0)), 4)})
        print(f"[{cid}] B box {blo.tolist()}..{bhi.tolist()}  C extent {ext.round(0).tolist()} mm", flush=True)
    (run / "jobs.json").write_text(json.dumps({"experiment": "EM18", "jobs": jobs, "skipped_for_B_C": skipped,
                                               "created": datetime.now().isoformat(timespec="seconds")}, indent=1), encoding="utf-8")
    print(f"{len(jobs)} jobs, skipped for B/C: {skipped}")
    return 0


# ---------------------------------------------------------------- EM17
def fine_sd(x, m):
    from scipy import ndimage
    return float((x - ndimage.gaussian_filter(x, 1.0))[m].std())


def cmd_prepare_em17(a) -> int:
    import nibabel as nib
    from scipy import ndimage
    from lung_ct.emphysema import densitometry as D
    run = Path(a.out)
    run.mkdir(parents=True, exist_ok=True)
    jobs, info = [], {}
    rng = np.random.default_rng(2026122104)
    for pair in a.pairs:                       # "soft_scan:sharp_scan"
        soft, sharp = pair.split(":")
        pi = {}
        imgs, hus, valid = {}, {}, {}
        for role, cid in (("soft", soft), ("sharp", sharp)):
            img = nib.load(str(ct_file(cid)))
            hu = np.asanyarray(img.dataobj).astype(np.float32)
            lob, A, sp = lobes_of(cid)
            aw = ROOT / "data" / "derived" / cid / "segmentation" / "lung_vessels" / "lung_airways.nii.gz"
            awm = np.asanyarray(nib.load(str(aw)).dataobj) > 0 if aw.exists() else None
            d = D.measure(hu, {k: v for k, v in lob.items()}, awm, sp, (-950,))
            valid[role] = d.pop("masks")["valid"]
            ao = ROOT / "data" / "derived" / cid / "segmentation" / "total" / "aorta.nii.gz"
            aom = ndimage.binary_erosion(np.asanyarray(nib.load(str(ao)).dataobj) > 0, iterations=2)
            v = hu[aom]
            pi[f"{role}_noise_sd_hu"] = float(1.4826 * np.median(np.abs(v - np.median(v))))
            pi[f"{role}_fine_sd_hu"] = fine_sd(hu, valid[role])
            pi[f"{role}_lung_mean_hu"] = float(hu[valid[role]].mean())
            imgs[role], hus[role] = img, hu
        sd_diff = float(np.sqrt(max(pi["sharp_noise_sd_hu"] ** 2 - pi["soft_noise_sd_hu"] ** 2, 0.0)))
        pi["sigma_diff_hu"] = sd_diff
        target = pi["sharp_fine_sd_hu"] / pi["soft_fine_sd_hu"]
        # unsharp amount a1 so that fine SD(soft sharpened) / fine SD(soft) = sharp/soft ratio (solved by bisection on the soft scan)
        hs, ms = hus["soft"], valid["soft"]
        hp = hs - ndimage.gaussian_filter(hs, 1.0)
        f0 = fine_sd(hs, ms)
        lo_, hi_ = 0.0, 20.0
        for _ in range(30):
            mid = (lo_ + hi_) / 2
            (lo_, hi_) = (mid, hi_) if fine_sd(hs + mid * hp, ms) / f0 < target else (lo_, mid)
        a1 = (lo_ + hi_) / 2
        # blur sigma s1 so that fine SD(sharp blurred) = fine SD(soft)
        hz, mz = hus["sharp"], valid["sharp"]
        lo_, hi_ = 0.0, 5.0
        for _ in range(25):
            mid = (lo_ + hi_) / 2
            (lo_, hi_) = (mid, hi_) if fine_sd(ndimage.gaussian_filter(hz, mid), mz) > pi["soft_fine_sd_hu"] else (lo_, mid)
        s1 = (lo_ + hi_) / 2
        pi.update(target_fine_ratio=target, unsharp_a1=a1, blur_sigma1_vox=s1)
        shift = pi["sharp_lung_mean_hu"] - pi["soft_lung_mean_hu"]
        pi["global_shift_hu"] = shift

        def out(tag, arr, role):
            p = DERIVED / "em17" / f"{soft}__{tag}.nii.gz"
            save_like(np.clip(np.rint(arr), -1024, 3071), imgs[role].affine, imgs[role].header, p)
            jobs.append({"id": f"{soft}|{tag}", "scan": soft if role == "soft" else sharp, "pair_soft": soft, "pair_sharp": sharp,
                         "variant": tag, "file": str(p), "mask_scan": soft if role == "soft" else sharp})
        jobs.append({"id": f"{soft}|I", "scan": soft, "pair_soft": soft, "pair_sharp": sharp, "variant": "I", "file": str(ct_file(soft)), "mask_scan": soft})
        jobs.append({"id": f"{soft}|I_repeat", "scan": soft, "pair_soft": soft, "pair_sharp": sharp, "variant": "I_repeat", "file": str(ct_file(soft)), "mask_scan": soft})
        jobs.append({"id": f"{soft}|REAL_sharp", "scan": sharp, "pair_soft": soft, "pair_sharp": sharp, "variant": "REAL_sharp", "file": str(ct_file(sharp)), "mask_scan": sharp})
        for k in (0.5, 1.0, 2.0):
            out(f"N{k}", hs + rng.normal(0.0, k * sd_diff, hs.shape).astype(np.float32), "soft")
            out(f"U{k}", hs + (k * a1) * hp, "soft")
            out(f"Bsharp{k}", ndimage.gaussian_filter(hz, k * s1), "sharp")
        out("G", hs + shift, "soft")
        info[soft] = pi
        print(f"[{soft}/{sharp}] sigma_diff {sd_diff:.1f} HU, a1 {a1:.2f}, s1 {s1:.2f} vox, shift {shift:.1f} HU", flush=True)
    (run / "jobs.json").write_text(json.dumps({"experiment": "EM17", "jobs": jobs, "pairs": info,
                                               "created": datetime.now().isoformat(timespec="seconds")}, indent=1), encoding="utf-8")
    print(f"{len(jobs)} jobs")
    return 0


# ---------------------------------------------------------------- encode (model env)
def ctclip_tensor(path: Path, factor: float = 1.0):
    """scripts/run_ctclip.py to_tensor with the target spacings multiplied by `factor` (1.0 = the original function)."""
    import run_ctclip as R
    if factor == 1.0:
        return R.to_tensor(path)
    import nibabel as nib
    import torch
    import torch.nn.functional as F
    img = nib.load(str(path))
    z = [float(v) for v in img.header.get_zooms()[:3]]
    data = np.clip(img.get_fdata(), -1000, 1000).transpose(2, 0, 1)
    t = torch.tensor(data).unsqueeze(0).unsqueeze(0)
    cur, tgt = (z[2], z[0], z[0]), (1.5 * factor, 0.75 * factor, 0.75 * factor)
    new = [int(t.shape[2 + i] * cur[i] / tgt[i]) for i in range(3)]
    t = F.interpolate(t, size=new, mode="trilinear", align_corners=False)[0][0]
    t = (t.permute(1, 2, 0) / 1000).float()
    dh, dw, dd = 480, 480, 240
    h, w, d = t.shape
    hs, ws, ds = max((h - dh) // 2, 0), max((w - dw) // 2, 0), max((d - dd) // 2, 0)
    t = t[hs:min(hs + dh, h), ws:min(ws + dw, w), ds:min(ds + dd, d)]
    ph, pw, pd_ = (dh - t.size(0)) // 2, (dw - t.size(1)) // 2, (dd - t.size(2)) // 2
    t = F.pad(t, (pd_, dd - t.size(2) - pd_, pw, dw - t.size(1) - pw, ph, dh - t.size(0) - ph), value=-1)
    return t.permute(2, 0, 1).unsqueeze(0).unsqueeze(0), {"factor": factor, "resampled_shape_xyz": [new[1], new[2], new[0]]}


def cmd_encode(a) -> int:
    import torch
    import emphysema_clip_scores as S
    run = Path(a.run)
    J = json.loads((run / "jobs.json").read_text(encoding="utf-8"))
    cfg = json.loads(PROMPTS.read_text(encoding="utf-8"))
    tgt = [t for t in cfg["targets"] if t["key"] == TARGET][0]
    sent = [(i, side, p[0 if side == "pos" else 1]) for i, p in enumerate(tgt["pairs"]) for side in ("pos", "neg")]
    res = []
    if a.model == "colipri":
        os.environ.setdefault("HF_HOME", str(ROOT / "models" / "colipri" / "hf"))
        os.environ.setdefault("HF_HUB_OFFLINE", "1")
        from prompt_test_colipri import embed_text, load_model
        from colipri import get_processor
        mc = json.loads((ROOT / cfg["models"]["colipri"]).read_text(encoding="utf-8"))
        model, processor, weights = load_model(mc)
        temp = float(model.softmax_temperature)
        te, _ = embed_text(model, processor, [s[2] for s in sent])
        conv = "divide"
        procs = {}

        def encode(job):
            sp = job.get("colipri_spacing_mm") if job["variant"] == "C" else None
            proc = processor if sp is None else procs.setdefault(sp, get_processor(image_only=True, spacing=sp))
            ims = proc.process_images(job["file"])
            win = {"affine": np.asarray(ims[0].affine).tolist(), "shape": list(ims[0].spatial_shape)}
            x = proc.to_images_batch(ims).to(model.device)
            with torch.no_grad():
                with torch.autocast("cuda", dtype=torch.bfloat16):
                    e = model.encode_image(x, project=True, pool=True, normalize=True).float()
                if not bool(torch.isfinite(e).all()):
                    e = model.encode_image(x.float(), project=True, pool=True, normalize=True).float()
            return e[0].cpu().numpy(), win
    else:
        os.environ.setdefault("HF_HOME", str(ROOT / "models" / "ct_clip" / "hf"))
        import run_ctclip as R
        clip, tokenizer, info = S.build_ctclip(R)
        device = torch.device("cuda")
        clip.to(device).eval()
        tok = tokenizer([s[2] for s in sent], return_tensors="pt", padding="max_length", truncation=True, max_length=512).to(device)
        temp = float(clip.temperature.exp())
        conv = "multiply"
        te = None

        def encode(job):
            nonlocal te
            import nibabel as nib
            from lung_ct.emphysema.coverage import ctclip_window
            f = float(job.get("ctclip_factor") or 1.0) if job["variant"] == "C" else 1.0
            x, _ = ctclip_tensor(Path(job["file"]), f)
            img = nib.load(job["file"])
            Aw, sh = ctclip_window(img.shape[:3], img.header.get_zooms()[:3], img.affine, (0.75 * f, 0.75 * f, 1.5 * f))
            with torch.no_grad():
                out = clip(tok, x.to(device), device=device, return_latents=True)
                tl, il = out[0].float(), out[1].float()
                if len(out) == 4:
                    tl, il = out[2].float(), out[3].float()
            if te is None:
                te = tl.cpu().numpy()
            return il.reshape(-1, il.shape[-1])[0].cpu().numpy(), {"affine": Aw.tolist(), "shape": sh}
    for job in J["jobs"]:
        t0 = time.time()
        rec = {"id": job["id"], "variant": job["variant"], "scan": job["scan"], "model": a.model}
        try:
            e, win = encode(job)
            text = {(i, side): te[j] for j, (i, side, _) in enumerate(sent)}
            pe = S.unit(np.mean([S.unit(text[(i, "pos")]) for i in range(len(tgt["pairs"]))], axis=0))
            ne = S.unit(np.mean([S.unit(text[(i, "neg")]) for i in range(len(tgt["pairs"]))], axis=0))
            sp_, sn_ = float(e @ pe), float(e @ ne)
            rec.update(sim_pos=sp_, sim_neg=sn_, margin=sp_ - sn_, score=float(S.pair_score(e[None], pe, ne, temp, conv)[0]),
                       window=win, seconds=round(time.time() - t0, 1), status="ok")
        except Exception as ex:   # reported, never dropped
            rec.update(status="failed", error=f"{type(ex).__name__}: {ex}", seconds=round(time.time() - t0, 1))
        res.append(rec)
        print(f"[{a.model}] {job['id']} {rec['status']} margin {rec.get('margin', float('nan')):.5f} {rec['seconds']} s", flush=True)
    (run / f"encode_{a.model}.json").write_text(json.dumps({"model": a.model, "temperature": temp, "results": res,
                                                            "prompt_config": str(PROMPTS.relative_to(ROOT)), "target": TARGET}, indent=1), encoding="utf-8")
    # dev-set margin SD on the same text embeddings (development scans only; descriptive scale)
    dev = {r["scan_id"] for r in rcsv(DEV)}
    if a.model == "colipri":
        z = np.load(PX04_COLIPRI / "image_embeddings.npz")
        E, scans = z["emb"], [str(s) for s in z["scans"]]
    else:
        z = np.load(PX04_CTCLIP / "image_latents.npz")
        E, scans = z["emb"], [str(s) for s in z["scans"]]
    keep = [i for i, s in enumerate(scans) if s in dev]
    if keep:
        text = {(i, side): te[j] for j, (i, side, _) in enumerate(sent)}
        pe = S.unit(np.mean([S.unit(text[(i, "pos")]) for i in range(len(tgt["pairs"]))], axis=0))
        ne = S.unit(np.mean([S.unit(text[(i, "neg")]) for i in range(len(tgt["pairs"]))], axis=0))
        m = E[keep] @ pe - E[keep] @ ne
        (run / f"dev_margin_{a.model}.json").write_text(json.dumps({"n": len(keep), "sd": float(m.std(ddof=1)), "median": float(np.median(m))}), encoding="utf-8")
    return 0


# ---------------------------------------------------------------- analyse (core env)
def cmd_analyse(a) -> int:
    from lung_ct.emphysema import coverage as C
    run = Path(a.run)
    J = json.loads((run / "jobs.json").read_text(encoding="utf-8"))
    rows = []
    for model in ("colipri", "ctclip"):
        p = run / f"encode_{model}.json"
        if not p.exists():
            continue
        enc = {r["id"]: r for r in json.loads(p.read_text(encoding="utf-8"))["results"]}
        dsd = json.loads((run / f"dev_margin_{model}.json").read_text())["sd"] if (run / f"dev_margin_{model}.json").exists() else None
        cache = {}
        for job in J["jobs"]:
            r = enc.get(job["id"], {"status": "not encoded"})
            ms = job.get("mask_scan", job["scan"])
            if ms not in cache:
                cache[ms] = lobes_of(ms)
            lob, A, sp = cache[ms]
            cov = None
            if r.get("status") == "ok" and lob is not None:
                cov = C.coverage(lob, A, sp, np.asarray(r["window"]["affine"]), r["window"]["shape"])
            base_id = f"{job['scan']}|A" if J["experiment"] == "EM18" else f"{job.get('pair_soft')}|I"
            base = enc.get(base_id, {})
            dm = (r.get("margin") - base.get("margin")) if r.get("status") == "ok" and base.get("status") == "ok" else None
            rows.append({"experiment": J["experiment"], "model": model, "id": job["id"], "scan": job["scan"], "variant": job["variant"],
                         "status": r.get("status"), "sim_pos": r.get("sim_pos"), "sim_neg": r.get("sim_neg"), "margin": r.get("margin"),
                         "score": r.get("score"), "margin_change_vs_base": dm, "margin_change_dev_sd": (dm / dsd if dm is not None and dsd else None),
                         "coverage_whole": cov and cov["whole"], "coverage_min_lobe": cov and min(v for v in cov["lobes"].values() if v is not None),
                         "input_shape": r.get("window", {}).get("shape"), "seconds": r.get("seconds"), "error": r.get("error")})
    keys = list(rows[0]) if rows else []
    with open(run / "results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} rows -> {run / 'results.csv'}")
    return 0


# ---------------------------------------------------------------- EM17 texture metrics (core env, CPU)
def _grid_metrics(hu, valid, spacing, target):
    """Resample HU (linear) and the valid-lung mask (nearest) to target spacing; fine SD, mean HU, LAA-950 there.
    Approximates the model's resampling step only (no crop, no intensity clamp); documented as such in doc 20 / EM17."""
    from scipy import ndimage
    if target is None:
        h, m = hu, valid
    else:
        z = [s / t for s, t in zip(spacing, target)]
        h = ndimage.zoom(hu, z, order=1)
        m = ndimage.zoom(valid.astype(np.uint8), z, order=0) > 0
    return {"fine_sd_hu": round(fine_sd(h, m), 2), "mean_hu": round(float(h[m].mean()), 1), "laa950_pct": round(100 * float((h[m] < -950).mean()), 3)}


def cmd_texture(a) -> int:
    import nibabel as nib
    from lung_ct.emphysema import densitometry as D
    run = Path(a.run)
    J = json.loads((run / "jobs.json").read_text(encoding="utf-8"))
    out, valid_cache = [], {}
    for job in J["jobs"]:
        if job["variant"] == "I_repeat":
            continue
        ms = job["mask_scan"]
        img = nib.load(job["file"])
        hu = np.asanyarray(img.dataobj).astype(np.float32)
        sp = [float(x) for x in img.header.get_zooms()[:3]]
        if ms not in valid_cache:
            lob, _, _ = lobes_of(ms)
            aw = ROOT / "data" / "derived" / ms / "segmentation" / "lung_vessels" / "lung_airways.nii.gz"
            awm = np.asanyarray(nib.load(str(aw)).dataobj) > 0 if aw.exists() else None
            valid_cache[ms] = D.measure(np.asanyarray(nib.load(str(ct_file(ms))).dataobj).astype(np.float32), lob, awm, sp, (-950,))["masks"]["valid"]
        v = valid_cache[ms]
        rec = {"id": job["id"], "variant": job["variant"], "scan": job["scan"], "pair_soft": job["pair_soft"]}
        for g, t in (("original", None), ("colipri_2mm", (2.0, 2.0, 2.0)), ("ctclip_grid", (0.75, 0.75, 1.5))):
            for k, x in _grid_metrics(hu, v, sp, t).items():
                rec[f"{g}_{k}"] = x
        out.append(rec)
        print(job["id"], rec["original_fine_sd_hu"], rec["colipri_2mm_fine_sd_hu"], rec["ctclip_grid_fine_sd_hu"], flush=True)
    with open(run / "texture_metrics.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    print(f"{len(out)} rows -> {run / 'texture_metrics.csv'}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("prepare-em18")
    p.add_argument("--out", required=True)
    p = sp.add_parser("prepare-em17")
    p.add_argument("--out", required=True)
    p.add_argument("--pairs", nargs="+", required=True)
    p = sp.add_parser("encode")
    p.add_argument("--model", choices=["colipri", "ctclip"], required=True)
    p.add_argument("--run", required=True)
    p = sp.add_parser("analyse")
    p.add_argument("--run", required=True)
    p = sp.add_parser("texture")
    p.add_argument("--run", required=True)
    a = ap.parse_args()
    return {"prepare-em18": cmd_prepare_em18, "prepare-em17": cmd_prepare_em17, "encode": cmd_encode, "analyse": cmd_analyse, "texture": cmd_texture}[a.cmd](a)


if __name__ == "__main__":
    raise SystemExit(main())
