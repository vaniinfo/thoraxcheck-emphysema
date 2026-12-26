"""D3 (Phase 5 brief section 6): original (A) vs lung-centred (B) model input on the 278 development scans.
Protocol: docs/emphysema/35_D3_preprocessing_protocol.md, frozen in runs/EM23_D3_protocol_freeze/frozen.json BEFORE this ran.

Stages
  prepare --out <run>                      (core env)   eligibility (protocol section 2), B input files, jobs.json
  encode  --run <run> --model colipri|ctclip  (model env)  A and B: PX04 margin, (COLIPRI) TR02 classifier p, input window
  analyse --run <run>                      (core env)   protocol section 5 -> results.csv, stats.json, tables.md
  render  --run <run> --model colipri|ctclip  (model env)  protocol section 6: the actual final model input tensors, mid
                                                          planes, lung mask outline; local_only/ (contains CT)
The B construction is the EM18 strategy B code (scripts/emphysema_preproc_experiments.py, frozen, imported unchanged).
Nothing here selects a method or tunes a threshold.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))  # thoraxcheck-emphysema: scripts/ on the path for _case_ids
from _case_ids import real  # noqa: E402  thoraxcheck-emphysema: dataset ids come from a local map

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
import emphysema_preproc_experiments as P  # noqa: E402  (frozen helpers: lobes_of, index_crop, save_like, ctclip_tensor)
sys.path.insert(0, str(Path(__file__).resolve().parent))  # thoraxcheck-emphysema: scripts/ on the path for _paths
from _paths import CTRATE_DATASETS  # noqa: E402  thoraxcheck-emphysema: configured data roots (was hard-coded <datasets>/...)

DERIVED = (CTRATE_DATASETS / "derived_d3")
DEV = ROOT / "runs/EM3_cohort_20261221_130429/development_set.csv"
FLAGS = ROOT / "configs/scan_quality_flags_v2.json"
FREEZE = ROOT / "runs/EM23_D3_protocol_freeze/frozen.json"
TR02_CFG = ROOT / "configs/colipri_ct_v1.json"
TR02_CUT = 0.9890375
DEV_SD = {"colipri": 0.1807, "ctclip": 0.2614}      # fixed Phase 4 constants (ddof 1), protocol section 4
SEED, NBOOT = 20261221, 5000
PX04 = {"colipri": ROOT / "runs/PX04_colipri_emphysema_20261221_184225", "ctclip": ROOT / "runs/PX04_ctclip_emphysema_20261221_124916"}


def rcsv(p):
    with open(p, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def check_freeze():
    import hashlib
    fz = json.loads(FREEZE.read_text(encoding="utf-8"))
    bad = [f for f, h in fz["sha256"].items() if hashlib.sha256((ROOT / f).read_bytes()).hexdigest() != h]
    if bad:
        raise SystemExit(f"frozen files changed since the D3 freeze: {bad}")
    return fz["frozen_utc"]


# ------------------------------------------------------------------ prepare (core env)
def cmd_prepare(a) -> int:
    import nibabel as nib
    from lung_ct.emphysema import coverage as C
    frozen = check_freeze()
    run = Path(a.out)
    run.mkdir(parents=True, exist_ok=True)
    flags = {f["scan"] for f in real(json.loads(FLAGS.read_text(encoding="utf-8")))["flags"] if f["status"].startswith("EXCLUDED")}
    dev = rcsv(DEV)
    jobs, excl, elig = [], [], []
    for r in dev:
        cid = r["scan_id"]
        if cid in flags:
            excl.append({"scan": cid, "rule": 1, "reason": "geometry exclusion (D4)"})
            continue
        lob, A, sp = P.lobes_of(cid)
        if lob is None or any(v is None for v in lob.values()):
            excl.append({"scan": cid, "rule": 2, "reason": "no full lobe masks / segmentation failed"})
            continue
        rel = C.mask_reliability(lob, A, sp)
        if not rel["reliable"]:
            excl.append({"scan": cid, "rule": 3, "reason": "mask failed reliability screen: " + "; ".join(rel["reasons"])})
            continue
        src = P.ct_file(cid)
        img = nib.load(str(src))
        if not np.allclose(img.affine, A, atol=1e-3):
            excl.append({"scan": cid, "rule": 4, "reason": "mask and CT affine differ"})
            continue
        # B: EM18 strategy B, unchanged: trim the far side so the array centre equals the lung-box centre on each axis
        lung = np.any([v for v in lob.values() if v is not None], axis=0)
        n = np.array(lung.shape)
        bb = [np.nonzero(lung.any(axis=tuple(j for j in range(3) if j != i)))[0] for i in range(3)]
        lo, hi = np.array([b.min() for b in bb]), np.array([b.max() for b in bb])
        c = (lo + hi) / 2.0
        h = np.floor(np.minimum(c, (n - 1) - c))
        blo, bhi = np.ceil(c - h).astype(int), np.floor(c + h).astype(int)
        fb = DERIVED / f"{cid}__B.nii.gz"
        if not fb.exists() or a.force:
            arr, Ab = P.index_crop(img, blo, bhi)
            P.save_like(arr, Ab, img.header, fb)
        jobs += [{"id": f"{cid}|A", "scan": cid, "variant": "A", "file": str(src)},
                 {"id": f"{cid}|B", "scan": cid, "variant": "B", "file": str(fb), "index_box": [blo.tolist(), bhi.tolist()], "lung_centre_index": c.tolist()}]
        elig.append(cid)
        print(f"[{cid}] B box {blo.tolist()}..{bhi.tolist()}", flush=True)
    (run / "jobs.json").write_text(json.dumps({"experiment": "D3", "protocol_frozen_utc": frozen, "jobs": jobs, "excluded": excl,
                                               "eligible": elig, "created_utc": datetime.now(timezone.utc).isoformat()}, indent=1), encoding="utf-8")
    print(f"eligible {len(elig)}, excluded {len(excl)}: {excl}")
    return 0


# ------------------------------------------------------------------ encode (model env)
def _text_dirs(te, sent, npairs):
    import emphysema_clip_scores as S
    text = {(i, side): te[j] for j, (i, side, _) in enumerate(sent)}
    pe = S.unit(np.mean([S.unit(text[(i, "pos")]) for i in range(npairs)], axis=0))
    ne = S.unit(np.mean([S.unit(text[(i, "neg")]) for i in range(npairs)], axis=0))
    return pe, ne


def cmd_encode(a) -> int:
    import torch
    import emphysema_clip_scores as S
    run = Path(a.run)
    J = json.loads((run / "jobs.json").read_text(encoding="utf-8"))
    cfg = json.loads(P.PROMPTS.read_text(encoding="utf-8"))
    tgt = [t for t in cfg["targets"] if t["key"] == P.TARGET][0]
    sent = [(i, side, p[0 if side == "pos" else 1]) for i, p in enumerate(tgt["pairs"]) for side in ("pos", "neg")]
    tr02 = None
    if a.model == "colipri":
        os.environ.setdefault("HF_HOME", str(ROOT / "models" / "colipri" / "hf"))
        os.environ.setdefault("HF_HUB_OFFLINE", "1")
        from prompt_test_colipri import embed_text, load_model
        mc = json.loads((ROOT / cfg["models"]["colipri"]).read_text(encoding="utf-8"))
        model, processor, weights = load_model(mc)
        temp, conv = float(model.softmax_temperature), "divide"
        te, _ = embed_text(model, processor, [s[2] for s in sent])
        f = [x for x in json.loads(TR02_CFG.read_text(encoding="utf-8"))["findings"] if x["key"] == "emphysema"][0]
        ids, mask = processor.process_text([f["negative"], f["positive"]])
        with torch.no_grad():
            tr02 = model.encode_text(ids.to(model.device), mask.to(model.device)).float()

        def encode(job):
            ims = processor.process_images(job["file"])
            win = {"affine": np.asarray(ims[0].affine).tolist(), "shape": list(ims[0].spatial_shape)}
            x = processor.to_images_batch(ims).to(model.device)
            prec = "bf16"
            with torch.no_grad():
                with torch.autocast("cuda", dtype=torch.bfloat16):
                    e = model.encode_image(x, project=True, pool=True, normalize=True).float()
                if not bool(torch.isfinite(e).all()):
                    e, prec = model.encode_image(x.float(), project=True, pool=True, normalize=True).float(), "fp32"
                p = float(model.classify(e, tr02)[0][1])
            return e[0].cpu().numpy(), win, {"tr02_p": p, "precision": prec}
    else:
        os.environ.setdefault("HF_HOME", str(ROOT / "models" / "ct_clip" / "hf"))
        import run_ctclip as R
        clip, tokenizer, info = S.build_ctclip(R)
        device = torch.device("cuda")
        clip.to(device).eval()
        tok = tokenizer([s[2] for s in sent], return_tensors="pt", padding="max_length", truncation=True, max_length=512).to(device)
        temp, conv = float(clip.temperature.exp()), "multiply"
        te = None

        def encode(job):
            nonlocal te
            import nibabel as nib
            from lung_ct.emphysema.coverage import ctclip_window
            x, _ = P.ctclip_tensor(Path(job["file"]), 1.0)
            img = nib.load(job["file"])
            Aw, sh = ctclip_window(img.shape[:3], img.header.get_zooms()[:3], img.affine, (0.75, 0.75, 1.5))
            with torch.no_grad():
                out = clip(tok, x.to(device), device=device, return_latents=True)
                tl, il = out[0].float(), out[1].float()
                if len(out) == 4:
                    tl, il = out[2].float(), out[3].float()
            if te is None:
                te = tl.cpu().numpy()
            return il.reshape(-1, il.shape[-1])[0].cpu().numpy(), {"affine": Aw.tolist(), "shape": sh}, {}
    res = []
    for job in J["jobs"]:
        t0 = time.time()
        rec = {"id": job["id"], "variant": job["variant"], "scan": job["scan"], "model": a.model}
        try:
            e, win, extra = encode(job)
            pe, ne = _text_dirs(te, sent, len(tgt["pairs"]))
            sp_, sn_ = float(e @ pe), float(e @ ne)
            rec.update(sim_pos=sp_, sim_neg=sn_, margin=sp_ - sn_, score=float(S.pair_score(e[None], pe, ne, temp, conv)[0]),
                       window=win, seconds=round(time.time() - t0, 1), status="ok", **extra)
        except Exception as ex:   # reported, never dropped
            rec.update(status="failed", error=f"{type(ex).__name__}: {ex}", seconds=round(time.time() - t0, 1))
        res.append(rec)
        print(f"[{a.model}] {job['id']} {rec['status']} margin {rec.get('margin', float('nan')):.5f} {rec['seconds']} s", flush=True)
    (run / f"encode_{a.model}.json").write_text(json.dumps({"model": a.model, "temperature": temp, "results": res,
                                                            "prompt_config": str(P.PROMPTS.relative_to(ROOT)), "target": P.TARGET,
                                                            "finished_utc": datetime.now(timezone.utc).isoformat()}, indent=1), encoding="utf-8")
    return 0


# ------------------------------------------------------------------ analyse (core env)
def auroc(y, s):
    from scipy.stats import rankdata
    y, s = np.asarray(y), np.asarray(s, float)
    n1, n0 = int(y.sum()), int((1 - y).sum())
    if n1 == 0 or n0 == 0:
        return None
    r = rankdata(s)
    return float((r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def boot_ci(vals, fn, rng_seed=SEED, nboot=NBOOT):
    vals = np.asarray(vals, float)
    if len(vals) == 0:
        return None
    rng = np.random.default_rng(rng_seed)
    bs = [fn(vals[rng.integers(0, len(vals), len(vals))]) for _ in range(nboot)]
    return [round(float(np.percentile(bs, 2.5)), 4), round(float(np.percentile(bs, 97.5)), 4)]


def summ(v):
    v = np.asarray([x for x in v if x is not None], float)
    if not len(v):
        return {"n": 0}
    return {"n": int(len(v)), "median": round(float(np.median(v)), 4), "q1": round(float(np.percentile(v, 25)), 4),
            "q3": round(float(np.percentile(v, 75)), 4), "min": round(float(v.min()), 4), "max": round(float(v.max()), 4),
            "ci_median": boot_ci(v, np.median)}


def paired_auroc(y, a, b):
    y, a, b = np.asarray(y), np.asarray(a, float), np.asarray(b, float)
    rng = np.random.default_rng(SEED)
    d = []
    for _ in range(NBOOT):
        i = rng.integers(0, len(y), len(y))
        aa, bb = auroc(y[i], a[i]), auroc(y[i], b[i])
        if aa is not None and bb is not None:
            d.append((aa, bb, bb - aa))
    d = np.array(d)
    q = lambda k: [round(float(np.percentile(d[:, k], 2.5)), 4), round(float(np.percentile(d[:, k], 97.5)), 4)]
    A_, B_ = auroc(y, a), auroc(y, b)
    return {"n": int(len(y)), "positives": int(y.sum()), "A": round(A_, 4), "A_ci": q(0), "B": round(B_, 4), "B_ci": q(1),
            "B_minus_A": round(B_ - A_, 4), "B_minus_A_ci": q(2)}


def cmd_analyse(a) -> int:
    from lung_ct.emphysema import coverage as C
    run = Path(a.run)
    J = json.loads((run / "jobs.json").read_text(encoding="utf-8"))
    dev = {r["scan_id"]: r for r in rcsv(DEV)}
    rows = []
    for model in ("colipri", "ctclip"):
        p = run / f"encode_{model}.json"
        if not p.exists():
            continue
        enc = {r["id"]: r for r in json.loads(p.read_text(encoding="utf-8"))["results"]}
        for cid in J["eligible"]:
            lob, A, sp = P.lobes_of(cid)
            row = {"model": model, "scan": cid, "report_label": int(dev[cid]["report_label_emphysema_ctrate"]),
                   "kernel_class": dev[cid]["kernel_class"].split(" ")[0], "manufacturer": dev[cid]["manufacturer"],
                   "tr02_fit_half": dev[cid]["pool_source"] == "calib400 (fit)"}
            for v in ("A", "B"):
                r = enc.get(f"{cid}|{v}", {"status": "not encoded"})
                row[f"{v}_status"] = r.get("status")
                if r.get("status") == "ok":
                    cov = C.coverage(lob, A, sp, np.asarray(r["window"]["affine"]), r["window"]["shape"])
                    lobes = [x for x in cov["lobes"].values() if x is not None]
                    row.update({f"{v}_margin": r["margin"], f"{v}_score": r["score"], f"{v}_tr02_p": r.get("tr02_p"),
                                f"{v}_cov_whole": cov["whole"], f"{v}_cov_min_lobe": min(lobes) if lobes else None,
                                f"{v}_excluded_ml": cov.get("excluded_ml")})
            if row["A_status"] == "ok" and row["B_status"] == "ok":
                d = (row["B_margin"] - row["A_margin"]) / DEV_SD[model]
                row.update(change_dev_sd=d, abs_change_dev_sd=abs(d),
                           A_class="fully" if min(row["A_cov_whole"], row["A_cov_min_lobe"]) >= 99.9 else "partially",
                           B_class="fully" if min(row["B_cov_whole"], row["B_cov_min_lobe"]) >= 99.9 else "partially")
            rows.append(row)
    keys = sorted({k for r in rows for k in r}, key=lambda k: (k not in ("model", "scan"), k))
    with open(run / "results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    st = {"protocol": "docs/emphysema/35_D3_preprocessing_protocol.md", "excluded": J["excluded"], "eligible": len(J["eligible"]), "models": {}}
    for model in ("colipri", "ctclip"):
        R = [r for r in rows if r["model"] == model and "change_dev_sd" in r]
        if not R:
            continue
        fails = [r["scan"] for r in rows if r["model"] == model and "change_dev_sd" not in r]
        M = {"n_paired": len(R), "failures": fails,
             "coverage": {v: {"whole": summ([r[f"{v}_cov_whole"] for r in R]), "min_lobe": summ([r[f"{v}_cov_min_lobe"] for r in R]),
                              "partially": sum(r[f"{v}_class"] == "partially" for r in R)} for v in ("A", "B")},
             "class_transitions": {f"{x}->{y}": sum(r["A_class"] == x and r["B_class"] == y for r in R) for x in ("fully", "partially") for y in ("fully", "partially")},
             "partially_covered_under_A": [{k: r[k] for k in ("scan", "A_cov_whole", "A_cov_min_lobe", "B_cov_whole", "B_cov_min_lobe", "change_dev_sd")} for r in R if r["A_class"] == "partially"]}
        groups = {"all": R, "fully_A": [r for r in R if r["A_class"] == "fully"], "partially_A": [r for r in R if r["A_class"] == "partially"],
                  "kernel_sharp": [r for r in R if r["kernel_class"] == "sharp"], "kernel_soft": [r for r in R if r["kernel_class"] == "soft"],
                  "philips": [r for r in R if r["manufacturer"] == "Philips"],
                  "siemens": [r for r in R if r["manufacturer"].upper().startswith("SIEMENS")],
                  "other_manufacturer": [r for r in R if r["manufacturer"] != "Philips" and not r["manufacturer"].upper().startswith("SIEMENS")]}
        M["change"] = {g: {"signed": summ([r["change_dev_sd"] for r in G]), "absolute": summ([r["abs_change_dev_sd"] for r in G])} for g, G in groups.items()}
        M["auroc"] = {g: paired_auroc([r["report_label"] for r in G], [r["A_margin"] for r in G], [r["B_margin"] for r in G])
                      for g, G in groups.items() if G and 0 < sum(r["report_label"] for r in G) < len(G)}
        M["margin_sign_table"] = {f"A{'+' if x else '-'}_B{'+' if y else '-'}": sum((r["A_margin"] > 0) == x and (r["B_margin"] > 0) == y for r in R)
                                  for x in (True, False) for y in (True, False)}
        if model == "colipri":
            def tab(G):
                return {f"A_{'present' if x else 'absent'}->B_{'present' if y else 'absent'}":
                        sum((r["A_tr02_p"] >= TR02_CUT) == x and (r["B_tr02_p"] >= TR02_CUT) == y for r in G) for x in (True, False) for y in (True, False)}
            M["tr02_classifier"] = {"cut_off": TR02_CUT, "all": tab(R), "report_positive": tab([r for r in R if r["report_label"] == 1]),
                                    "report_negative": tab([r for r in R if r["report_label"] == 0]),
                                    "excluding_tr02_fit_half": tab([r for r in R if not r["tr02_fit_half"]]),
                                    "kernel_sharp": tab(groups["kernel_sharp"]), "kernel_soft": tab(groups["kernel_soft"]),
                                    "changed": [{k: r[k] for k in ("scan", "report_label", "A_tr02_p", "B_tr02_p", "tr02_fit_half")} for r in R
                                                if (r["A_tr02_p"] >= TR02_CUT) != (r["B_tr02_p"] >= TR02_CUT)]}
        # identity check vs PX04 (arm A) and invalid-mask sensitivity (arm A on all 278 using PX04 for scans not encoded here)
        px = _px04_margins(model)
        diffs = [abs(r["A_margin"] - px[r["scan"]]) for r in R if r["scan"] in px]
        M["identity_A_vs_PX04"] = {"n": len(diffs), "max_abs_margin_diff": max(diffs) if diffs else None}
        if model == "colipri":
            stored = [(r["A_tr02_p"], P3) for r in R for P3 in [_stored_tr02(r["scan"])] if P3 is not None]
            M["identity_A_tr02_vs_stored"] = {"n": len(stored), "max_abs_diff": max(abs(a_ - b_) for a_, b_ in stored) if stored else None,
                                              "note": "stored p is rounded to 4 decimals"}
        allA = {r["scan"]: r["A_margin"] for r in R}
        full = [(int(dev[s]["report_label_emphysema_ctrate"]), allA.get(s, px.get(s))) for s in dev]
        full = [(y, m) for y, m in full if m is not None]
        M["invalid_mask_sensitivity"] = {"A_auroc_all_scans_with_a_margin": {"n": len(full), "auroc": round(auroc([y for y, _ in full], [m for _, m in full]), 4),
                                                                              "note": "this run's arm A where encoded, PX04 margin otherwise"},
                                         "A_auroc_analysed_subset": M["auroc"]["all"]["A"]}
        st["models"][model] = M
    (run / "stats.json").write_text(json.dumps(st, indent=1), encoding="utf-8")
    print(json.dumps({m: {"n": v["n_paired"], "partially_A": v["coverage"]["A"]["partially"], "partially_B": v["coverage"]["B"]["partially"],
                          "signed": v["change"]["all"]["signed"].get("median"), "abs": v["change"]["all"]["absolute"].get("median"),
                          "auroc": v["auroc"]["all"]} for m, v in st["models"].items()}, indent=1))
    return 0


def _px04_margins(model):
    """PX04 margin per scan from the stored PX04 embeddings (ens_embed, target emphysema): the Cohort B helper, unchanged."""
    import emphysema_cohortB_robustness as CB
    out, _ = CB.model_margins([PX04[model]])
    return {s: m for s, (m, _) in out.items()}


def _stored_tr02(scan):
    for f in sorted(ROOT.glob(f"runs/P3_colipri_*/{scan}/classifier.json"), key=lambda p: p.parts[-3][-15:], reverse=True):
        for x in json.loads(f.read_text(encoding="utf-8"))["findings"]:
            if x["key"] == "emphysema":
                return x["p_present"]
    return None


# ------------------------------------------------------------------ render (model env)
def _to_ras(vol, affine):
    import nibabel as nib
    ornt = nib.orientations.io_orientation(affine)
    return nib.orientations.apply_orientation(vol, ornt), nib.orientations.inv_ornt_aff(ornt, vol.shape)


def _mask_in_grid(lung, src_affine, win_affine, shape):
    """Nearest-neighbour lung mask in the model-input grid (window voxel -> world -> source index)."""
    M = np.linalg.inv(src_affine) @ np.asarray(win_affine)
    out = np.zeros(shape, bool)
    ii, jj = np.meshgrid(np.arange(shape[0]), np.arange(shape[1]), indexing="ij")
    for k in range(shape[2]):
        pts = np.stack([ii.ravel(), jj.ravel(), np.full(ii.size, k), np.ones(ii.size)])
        src = np.rint(M @ pts)[:3].astype(int)
        ok = np.all((src >= 0) & (src < np.array(lung.shape)[:, None]), axis=0)
        v = np.zeros(ii.size, bool)
        v[ok] = lung[src[0, ok], src[1, ok], src[2, ok]]
        out[:, :, k] = v.reshape(shape[:2])
    return out


def _render_selection(run):
    """Protocol §6: every scan partially covered under A for EITHER model, plus the 3 lowest-id fully covered scans."""
    res = rcsv(run / "results.csv")
    partial = sorted({r["scan"] for r in res if r.get("A_class") == "partially"})
    fully = sorted({r["scan"] for r in res if r.get("A_class") == "fully"} - set(partial))[:3]
    return res, partial, fully


def cmd_render(a) -> int:
    """Model env: compute the FINAL model-input tensor for A and B and save its three mid planes (RAS) plus the lung
    mask resampled into the same grid. No plotting here (the model envs have no matplotlib); `plot` draws in core."""
    import nibabel as nib
    import torch  # noqa: F401
    run = Path(a.run)
    _, partial, fully = _render_selection(run)
    J = {j["id"]: j for j in json.loads((run / "jobs.json").read_text(encoding="utf-8"))["jobs"]}
    out = run / "local_only" / "model_inputs"
    out.mkdir(parents=True, exist_ok=True)
    if a.model == "colipri":
        os.environ.setdefault("HF_HOME", str(ROOT / "models" / "colipri" / "hf"))
        from colipri import get_processor
        proc = get_processor(image_only=True)
    else:
        os.environ.setdefault("HF_HOME", str(ROOT / "models" / "ct_clip" / "hf"))
    from lung_ct.emphysema.coverage import ctclip_window
    done = []
    for cid in partial + fully:
        lob, A, sp = P.lobes_of(cid)
        lung = np.any([v for v in lob.values() if v is not None], axis=0)
        arrs = {}
        for v in ("A", "B"):
            job = J[f"{cid}|{v}"]
            if a.model == "colipri":
                im = proc.process_images(job["file"])[0]
                vol, waff = im.data[0].numpy(), np.asarray(im.affine)
            else:
                x, _ = P.ctclip_tensor(Path(job["file"]), 1.0)
                vol = x[0, 0].permute(1, 2, 0).numpy()        # (z, x, y) tensor -> source index axes (x, y, z)
                img = nib.load(job["file"])
                waff, sh = ctclip_window(img.shape[:3], img.header.get_zooms()[:3], img.affine, (0.75, 0.75, 1.5))
                waff = np.asarray(waff)
                if list(vol.shape) != list(sh):
                    raise SystemExit(f"{cid}: CT-CLIP tensor {vol.shape} and window {sh} differ")
            m = _mask_in_grid(lung, A, waff, vol.shape)
            vr, _ = _to_ras(vol, waff)
            mr, _ = _to_ras(m.astype(np.uint8), waff)
            c = [s // 2 for s in vr.shape]
            arrs.update({f"{v}_axial": vr[:, :, c[2]].T[::-1], f"{v}_axial_mask": mr[:, :, c[2]].T[::-1],
                         f"{v}_coronal": vr[:, c[1], :].T[::-1], f"{v}_coronal_mask": mr[:, c[1], :].T[::-1],
                         f"{v}_sagittal": vr[c[0], ::-1, :].T[::-1], f"{v}_sagittal_mask": mr[c[0], ::-1, :].T[::-1],
                         f"{v}_shape": np.asarray(vol.shape)})
        np.savez_compressed(out / f"{cid}_{a.model}.npz", **{k: (np.asarray(x, np.float32) if "mask" not in k and "shape" not in k else x)
                                                           for k, x in arrs.items()})
        done.append(cid)
        print(f"saved planes {cid} {a.model}", flush=True)
    (out / f"render_{a.model}.json").write_text(json.dumps({"partially_covered_under_A_any_model": partial,
                                                            "fully_covered_shown": fully, "rendered": done}, indent=1))
    return 0


def cmd_plot(a) -> int:
    """Core env: draw the saved model-input planes (radiological display, lung outline). LOCAL ONLY (contains CT)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    run = Path(a.run)
    res, partial, fully = _render_selection(run)
    R = {(r["model"], r["scan"]): r for r in res}
    out = run / "local_only" / "model_inputs"
    n = 0
    for model in ("colipri", "ctclip"):
        for cid in partial + fully:
            f = out / f"{cid}_{model}.npz"
            if not f.exists():
                print(f"MISSING {f.name}")
                continue
            d = np.load(f)
            fig, axes = plt.subplots(2, 3, figsize=(12, 8))
            for row, v in enumerate(("A", "B")):
                for col, nm in enumerate(("axial", "coronal", "sagittal")):
                    ax = axes[row, col]
                    # physical aspect: CT-CLIP grid is 0.75 x 0.75 x 1.5 mm (rows of coronal/sagittal planes are z); COLIPRI is 2 mm isotropic
                    asp = 2.0 if (model == "ctclip" and nm != "axial") else 1.0
                    ax.imshow(d[f"{v}_{nm}"], cmap="gray", aspect=asp)
                    mk = d[f"{v}_{nm}_mask"]
                    if mk.any():
                        ax.contour(mk, levels=[0.5], colors="#22d3ee", linewidths=0.6)
                    ax.set_title(f"{v} {nm} (model input {tuple(int(s) for s in d[f'{v}_shape'])})", fontsize=8)
                    ax.axis("off")
            r = R[(model, cid)]
            fig.suptitle(f"{cid} {model}: final model input, A (top) vs B (bottom); lung outline = TotalSegmentator mask in the "
                         f"input grid. Whole-lung coverage A {float(r['A_cov_whole']):.2f}% / B {float(r['B_cov_whole']):.2f}%; "
                         f"lowest lobe A {float(r['A_cov_min_lobe']):.2f}% / B {float(r['B_cov_min_lobe']):.2f}%. "
                         "Mid planes of the input array. Radiological display. LOCAL ONLY.", fontsize=7, wrap=True)
            fig.savefig(out / f"{cid}_{model}.png", dpi=90, bbox_inches="tight")
            plt.close(fig)
            n += 1
    print(f"plotted {n}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="stage", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("--out", required=True)
    p.add_argument("--force", action="store_true")
    for nm in ("encode", "render"):
        p = sub.add_parser(nm)
        p.add_argument("--run", required=True)
        p.add_argument("--model", choices=["colipri", "ctclip"], required=True)
    for nm in ("analyse", "plot"):
        p = sub.add_parser(nm)
        p.add_argument("--run", required=True)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    return {"prepare": cmd_prepare, "encode": cmd_encode, "analyse": cmd_analyse, "render": cmd_render, "plot": cmd_plot}[a.stage](a)


if __name__ == "__main__":
    sys.exit(main())
