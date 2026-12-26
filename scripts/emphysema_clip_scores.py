"""Zero-shot emphysema prompt scores for CT-CLIP and COLIPRI (Phase 2, test PX04; plan docs/prompt_tests/PX04_emphysema_clip_PLAN.md).

Prompts come from a frozen config (configs/emphysema_clip_prompts_v1.json): paired positive / negative sentences per target
(emphysema, centrilobular, paraseptal, panlobular, bullous, upper- / lower-lobe predominance). Every scan is encoded ONCE;
every prompt is then a dot product, so all individual prompt scores and both ensembles are saved:
  pair score    softmax over (negative, positive) of image . text x temperature  -> 'positive' share
  ens_embed     per side: normalised mean of normalised text embeddings, then scored as one pair
  ens_mean      mean of the pair scores
Scores are uncalibrated similarity shares, NOT probabilities; no threshold is applied anywhere in this script.

CT-CLIP attribution: build_ctclip (model construction) is adapted
from CT-CLIP (I. E. Hamamci et al., github.com/ibrahimethemhamamci/CT-CLIP, commit a2a155c6), CC BY-NC-SA 4.0
(https://creativecommons.org/licenses/by-nc-sa/4.0/). Those parts keep that licence: non-commercial use, attribution,
share-alike. See THIRD_PARTY.md section 5.

Modes (each in its own environment):
  colipri   environments/colipri/Scripts/python.exe scripts/emphysema_clip_scores.py colipri --embeddings <npz> [<npz> ...]
            [--encode-missing CASE ...]   reuse stored COLIPRI image embeddings (same model revision), encode only the text
  ctclip    environments/ct_clip/Scripts/python.exe scripts/emphysema_clip_scores.py ctclip --cases CASE ... | --case-file FILE
            encode each scan once (published CT-CLIP preprocessing, scripts/run_ctclip.py), store the image latent
  analyse   .venv/Scripts/python.exe scripts/emphysema_clip_scores.py analyse --scores <run>/scores_long.csv --dev <development_set.csv>
            DEVELOPMENT patients only; AUROC vs report-derived references with a patient bootstrap; applies the frozen rule
Writes runs/PX04_<model>_emphysema_<time>/ (scores_long.csv, scores_wide.csv, embeddings, run_manifest.json) or PX04_analysis_<time>/.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))  # thoraxcheck-emphysema: scripts/ on the path for _paths
from _paths import CTRATE_DATASETS  # noqa: E402  thoraxcheck-emphysema: configured data roots (was hard-coded <datasets>/...)

ROOT = Path(__file__).resolve().parent.parent
CFG_PATH = ROOT / "configs/emphysema_clip_prompts_v1.json"
CALIB_VOL = (CTRATE_DATASETS / "calib400/volumes")
LOCAL_VOL = ROOT / "data/raw/ct_rate/volumes"


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


FOLLOWUP_VOL = (CTRATE_DATASETS / "em_followup/volumes")     # Phase 3 follow-up downloads
COHORTB_VOL = (CTRATE_DATASETS / "cohortB/volumes")            # Phase 4 Cohort B downloads (EM11)


def ct_path(cid: str) -> Path:
    for d in (LOCAL_VOL, CALIB_VOL, FOLLOWUP_VOL, COHORTB_VOL):
        if (d / f"{cid}.nii.gz").exists():
            return d / f"{cid}.nii.gz"
    return CALIB_VOL / f"{cid}.nii.gz"


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


# Logit convention per model (fixed 2026-12-21, EM7 finding):
#   COLIPRI  colipri/model/multimodal.py classify(): softmax(logits / softmax_temperature)   -> divide
#   CT-CLIP  CTCLIP forward: logits * temperature.exp()                                       -> multiply
# Runs before the fix (PX04_colipri_emphysema_20261221_124830) multiplied for COLIPRI too: same ranks / AUROC for every
# single pair and ens_embed (monotone), different ens_mean and absolute values. Kept as written; see `rescore`.
SCORE_CONVENTION = {"COLIPRI": "divide", "CT-CLIP": "multiply"}


def pair_score(img, pos, neg, temp, convention: str = "multiply"):
    m = img @ pos - img @ neg
    d = m / temp if convention == "divide" else m * temp
    return 1.0 / (1.0 + np.exp(-d))          # softmax over two logits = sigmoid of the difference


def score_all(img: np.ndarray, scans: list[str], text: dict, cfg: dict, temp: float, model: str) -> list[dict]:
    rows = []
    for t in cfg["targets"]:
        k = t["key"]
        per = []
        for i, _ in enumerate(t["pairs"]):
            s = pair_score(img, text[(k, i, "pos")], text[(k, i, "neg")], temp, SCORE_CONVENTION[model])
            per.append(s)
            rows += [{"model": model, "scan": c, "target": k, "prompt": f"pair{i}", "score": round(float(v), 6)} for c, v in zip(scans, s)]
        pe = unit(np.mean([unit(text[(k, i, "pos")]) for i in range(len(t["pairs"]))], axis=0))
        ne = unit(np.mean([unit(text[(k, i, "neg")]) for i in range(len(t["pairs"]))], axis=0))
        se = pair_score(img, pe, ne, temp, SCORE_CONVENTION[model])
        sm = np.mean(per, axis=0)
        rows += [{"model": model, "scan": c, "target": k, "prompt": "ens_embed", "score": round(float(v), 6)} for c, v in zip(scans, se)]
        rows += [{"model": model, "scan": c, "target": k, "prompt": "ens_mean", "score": round(float(v), 6)} for c, v in zip(scans, sm)]
    return rows


def write_run(run: Path, rows: list[dict], manifest: dict):
    with open(run / "scores_long.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["model", "scan", "target", "prompt", "score"])
        w.writeheader()
        w.writerows(rows)
    wide = {}
    for r in rows:
        if r["prompt"] in ("ens_embed",):
            wide.setdefault(r["scan"], {"scan": r["scan"]})[f"{r['target']}_ens_embed"] = r["score"]
    with open(run / "scores_wide.csv", "w", newline="", encoding="utf-8") as f:
        keys = ["scan"] + sorted({k for v in wide.values() for k in v if k != "scan"})
        w = csv.DictWriter(f, keys)
        w.writeheader()
        w.writerows(wide.values())
    manifest["finished_utc"] = datetime.now(timezone.utc).isoformat()
    (run / "run_manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")


def base_manifest(run: Path, model: str) -> dict:
    return {"run_id": run.name, "test": "PX04", "model": model, "prompt_config": str(CFG_PATH.relative_to(ROOT)), "prompt_config_sha256": sha(CFG_PATH),
            "command": " ".join(sys.argv), "started_utc": datetime.now(timezone.utc).isoformat(),
            "git_commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
            "score_note": "uncalibrated similarity share, not a probability; no threshold applied", "failed": []}


def cmd_colipri(a, cfg):
    os.environ.setdefault("HF_HOME", str(ROOT / "models" / "colipri" / "hf"))
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
    import torch
    sys.path.insert(0, str(ROOT / "scripts"))
    from prompt_test_colipri import embed_text, load_model
    mc = json.loads((ROOT / cfg["models"]["colipri"]).read_text(encoding="utf-8"))
    run = ROOT / "runs" / f"PX04_colipri_emphysema_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    run.mkdir(parents=True)
    man = base_manifest(run, f"COLIPRI {mc['model']['repo_id']}@{mc['model']['revision']}")
    model, processor, weights = load_model(mc)
    temp = float(model.softmax_temperature)
    man.update(weights_sha256=sha(weights), temperature=temp, gpu=torch.cuda.get_device_name(0), image_embedding_sources=[])
    embs, scans = [], []
    for f in a.embeddings:
        z = np.load(ROOT / f)
        if abs(float(z["temperature"]) - temp) > 1e-6:
            raise SystemExit(f"{f}: temperature differs from the loaded model; embeddings from another model version")
        src_man = json.loads((ROOT / f).parent.joinpath("run_manifest.json").read_text(encoding="utf-8"))
        if src_man.get("model") and mc["model"]["revision"] not in str(src_man.get("model")):
            raise SystemExit(f"{f}: produced by {src_man.get('model')}, not revision {mc['model']['revision']}")
        for e, s in zip(z["emb"], [str(x) for x in z["scans"]]):
            if s not in scans:
                embs.append(e)
                scans.append(s)
        man["image_embedding_sources"].append({"file": f, "sha256": sha(ROOT / f), "scans": int(len(z["scans"])), "source_model": src_man.get("model")})
    new = [c for c in (a.encode_missing or []) if c not in scans]
    for cid in new:
        t0 = time.time()
        try:
            imgs = processor.to_images_batch(processor.process_images(str(ct_path(cid)))).to(model.device)
            torch.cuda.reset_peak_memory_stats()
            with torch.no_grad():
                with torch.autocast("cuda", dtype=torch.bfloat16):
                    e = model.encode_image(imgs, project=True, pool=True, normalize=True).float()
                if not bool(torch.isfinite(e).all()):
                    e = model.encode_image(imgs.float(), project=True, pool=True, normalize=True).float()
            if not bool(torch.isfinite(e).all()):
                raise RuntimeError("non-finite image embedding")
            embs.append(e[0].cpu().numpy())
            scans.append(cid)
            print(f"[{cid}] encoded {time.time() - t0:.1f} s peak {torch.cuda.max_memory_allocated() / 2**20:.0f} MB", flush=True)
        except Exception as ex:  # reported, never dropped
            man["failed"].append({"scan": cid, "error": f"{type(ex).__name__}: {ex}"})
            print(f"[{cid}] FAILED {ex}", flush=True)
    img = np.stack(embs)
    np.savez(run / "image_embeddings.npz", emb=img, scans=np.array(scans), temperature=temp)
    sent = [(t["key"], i, side, p[0 if side == "pos" else 1]) for t in cfg["targets"] for i, p in enumerate(t["pairs"]) for side in ("pos", "neg")]
    te, cut = embed_text(model, processor, [s[3] for s in sent])
    text = {(k, i, side): te[j] for j, (k, i, side, _) in enumerate(sent)}
    np.savez(run / "text_embeddings.npz", **{f"{k}|{i}|{side}": v for (k, i, side), v in text.items()})
    man.update(scans=len(scans), encoded_here=[c for c in new if c in scans], truncated_prompts=[s[3] for s, c in zip(sent, cut) if c])
    write_run(run, score_all(img, scans, text, cfg, temp, "COLIPRI"), man)
    print(f"-> {run.relative_to(ROOT)} ({len(scans)} scans)")
    return 0


def cmd_ctclip(a, cfg):
    os.environ.setdefault("HF_HOME", str(ROOT / "models" / "ct_clip" / "hf"))
    os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
    os.environ.pop("HF_TOKEN", None)
    import torch
    sys.path.insert(0, str(ROOT / "scripts"))
    import run_ctclip as R
    cases = a.cases or [c["case"] if isinstance(c, dict) else c for c in json.loads(Path(a.case_file).read_text(encoding="utf-8"))]
    run = ROOT / "runs" / f"PX04_ctclip_emphysema_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    run.mkdir(parents=True)
    man = base_manifest(run, "CT-CLIP base (CT-CLIP_v2.pt), zero-shot")
    clip, tokenizer, info = build_ctclip(R)
    man.update(info)
    device = torch.device("cuda")
    clip.to(device).eval()
    sent = [(t["key"], i, side, p[0 if side == "pos" else 1]) for t in cfg["targets"] for i, p in enumerate(t["pairs"]) for side in ("pos", "neg")]
    tok_all = tokenizer([s[3] for s in sent], return_tensors="pt", padding="max_length", truncation=True, max_length=512).to(device)
    temp = float(clip.temperature.exp())
    imgs, scans, text = [], [], None
    for cid in cases:
        t0 = time.time()
        try:
            x, pinfo = R.to_tensor(ct_path(cid))
            torch.cuda.reset_peak_memory_stats()
            with torch.no_grad():
                xg = x.to(device)
                out = clip(tok_all, xg, device=device, return_latents=True)
                tl, il = out[0].float(), out[1].float()
                if len(out) == 4:          # extra latent projection: the published logits use the extra latents
                    tl, il = out[2].float(), out[3].float()
                # check against the published two-prompt call for the first pair
                tok2 = tokenizer([sent[0][3], sent[1][3]], return_tensors="pt", padding="max_length", truncation=True, max_length=512).to(device)
                ref = float(torch.softmax(clip(tok2, xg, device=device).float().reshape(-1), dim=0)[0])
            il_np = il.reshape(-1, il.shape[-1])[0].cpu().numpy()
            tl_np = tl.cpu().numpy()
            if text is None:
                text = {(k, i, side): tl_np[j] for j, (k, i, side, _) in enumerate(sent)}
            mine = float(pair_score(il_np[None], text[(sent[0][0], 0, "pos")], text[(sent[0][0], 0, "neg")], temp)[0])
            if abs(mine - ref) > 1e-3:
                raise RuntimeError(f"latent score {mine:.5f} differs from the published call {ref:.5f}")
            imgs.append(il_np)
            scans.append(cid)
            print(f"[{cid}] ok {time.time() - t0:.1f} s peak {torch.cuda.max_memory_allocated() / 2**20:.0f} MB check {mine:.4f}={ref:.4f}", flush=True)
            man.setdefault("cases", []).append({"scan": cid, "seconds": round(time.time() - t0, 1), "peak_gpu_mb": round(torch.cuda.max_memory_allocated() / 2**20),
                                                "preprocess": pinfo, "check_pair0_latent_vs_published": [round(mine, 6), round(ref, 6)]})
        except Exception as ex:  # reported, never dropped
            man["failed"].append({"scan": cid, "error": f"{type(ex).__name__}: {ex}"})
            print(f"[{cid}] FAILED {ex}", flush=True)
    img = np.stack(imgs)
    np.savez(run / "image_latents.npz", emb=img, scans=np.array(scans), temperature=temp)
    np.savez(run / "text_latents.npz", **{f"{k}|{i}|{side}": v for (k, i, side), v in text.items()})
    man.update(temperature=temp, scans=len(scans))
    write_run(run, score_all(img, scans, text, cfg, temp, "CT-CLIP"), man)
    print(f"-> {run.relative_to(ROOT)} ({len(scans)} scans)")
    return 0


def build_ctclip(R):
    """Model construction copied from scripts/run_ctclip.py main() (base variant)."""
    import torch
    from transformers import BertModel, BertTokenizer
    from transformer_maskgit import CTViT
    from ct_clip import CTCLIP
    tokenizer = BertTokenizer.from_pretrained(R.TEXT_MODEL, do_lower_case=True, cache_dir=str(R.HF_CACHE))
    text_encoder = BertModel.from_pretrained(R.TEXT_MODEL, cache_dir=str(R.HF_CACHE))
    text_encoder.resize_token_embeddings(len(tokenizer))          # as in the repository scripts
    image_encoder = CTViT(dim=512, codebook_size=8192, image_size=480, patch_size=20, temporal_patch_size=10, spatial_depth=4,
                          temporal_depth=4, dim_head=32, heads=8)
    clip = CTCLIP(image_encoder=image_encoder, text_encoder=text_encoder, dim_image=294912, dim_text=768, dim_latent=512,
                  extra_latent_projection=False, use_mlm=False, downsample_image_embeds=False, use_all_token_embeds=False)
    ck = R.ROOT / "models" / "ct_clip" / R.CKPTS["base"]
    state = torch.load(str(ck), map_location="cpu")
    res = clip.load_state_dict(state, strict=False)
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=R.CODE, capture_output=True, text=True).stdout.strip()
    return clip, tokenizer, {"checkpoint": str(ck.relative_to(R.ROOT)).replace("\\", "/"), "checkpoint_sha256": sha(ck), "code_commit": commit,
                             "missing_keys": list(res.missing_keys), "unexpected_keys": list(res.unexpected_keys), "text_encoder": R.TEXT_MODEL}


# ------------------------------------------------------------------ analysis (development patients only)
MENTION = {
    "centrilobular": r"centrilob", "paraseptal": r"parasept", "panlobular": r"panlob", "bullous": r"\bbull",
}


def report_refs() -> dict:
    """{scan: {target: 0/1}} from CT-RATE labels and report text (weak, development use only)."""
    sys.path.insert(0, str(ROOT / "scripts"))
    from emphysema_quant import ctrate_tables
    _, lab = ctrate_tables()
    rep = {}
    for p in (ROOT / "data/raw/ct_rate/cases.json", (CTRATE_DATASETS / "calib400/cases.json")):
        for c, v in json.loads(p.read_text(encoding="utf-8"))["cases"].items():
            rep[c] = (v.get("findings") or "") + " " + (v.get("impression") or "")
    out = {}
    for c, l in lab.items():
        r = {"emphysema": int(l.get("Emphysema") == "1")}
        t = rep.get(c)
        if t is not None:
            sents = [s for s in re.split(r"(?<=[.;])\s+", t) if re.search(r"emphysem", s, re.I)]
            for k, rx in MENTION.items():
                r[k] = int(any(re.search(rx, s, re.I) for s in sents) or (k == "bullous" and bool(re.search(r"\bbull", t, re.I))))
            r["upper_predominance"] = int(any(re.search(r"upper", s, re.I) for s in sents))
            r["lower_predominance"] = int(any(re.search(r"lower", s, re.I) for s in sents))
        out[c] = r
    return out


def auroc(s, y):
    s, y = np.asarray(s, float), np.asarray(y, int)
    npos, nneg = int(y.sum()), int((1 - y).sum())
    if npos == 0 or nneg == 0:
        return None
    from scipy.stats import rankdata
    r = rankdata(s)
    return float((r[y == 1].sum() - npos * (npos + 1) / 2) / (npos * nneg))


def cmd_analyse(a, cfg):
    dev = {r["scan_id"]: r["deid_patient_id"] for r in csv.DictReader(open(a.dev, encoding="utf-8"))}
    refs = report_refs()
    sc = {}
    for r in csv.DictReader(open(a.scores, encoding="utf-8")):
        if r["scan"] in dev:
            sc.setdefault((r["target"], r["prompt"]), {})[r["scan"]] = float(r["score"])
    an = cfg["analysis"]
    rng = np.random.default_rng(an["bootstrap"]["seed"])
    out = {"scores_file": a.scores, "dev_file": a.dev, "dev_scans_scored": 0, "targets": {}}
    for t in cfg["targets"]:
        k = t["key"]
        scans = sorted(s for s in sc.get((k, "ens_embed"), {}) if k in refs.get(s, {}))
        out["dev_scans_scored"] = max(out["dev_scans_scored"], len(scans))
        y = np.array([refs[s][k] for s in scans])
        npos = int(y.sum())
        prompts = sorted({p for (tk, p) in sc if tk == k})
        res = {"n_scans": len(scans), "n_positive": npos, "reference": cfg["development_references"].get(k) or next(v for kk, v in cfg["development_references"].items() if k in kk.split("|")),
               "interpretable": npos >= 10, "prompts": {}}
        boot = [rng.integers(0, len(scans), len(scans)) for _ in range(an["bootstrap"]["resamples"])] if npos >= 10 else []
        base = np.array([sc[(k, "ens_embed")][s] for s in scans])
        for p in prompts:
            v = np.array([sc[(k, p)][s] for s in scans])
            au = auroc(v, y)
            e = {"auroc": None if au is None else round(au, 4)}
            if boot and p != "ens_embed":
                diffs = [d for d in ((auroc(v[i], y[i]), auroc(base[i], y[i])) for i in boot) if None not in d]
                dd = np.array([x - b for x, b in diffs])
                e["diff_vs_ens_embed_ci"] = [round(float(np.percentile(dd, q)), 4) for q in an["bootstrap"]["interval"]]
            res["prompts"][p] = e
        better = [p for p, e in res["prompts"].items() if e.get("diff_vs_ens_embed_ci", [0])[0] > 0]
        res["selected"] = (max(better, key=lambda p: res["prompts"][p]["auroc"]) if better and res["interpretable"] else "ens_embed")
        res["selection_note"] = ("frozen rule applied" if res["interpretable"] else "< 10 positive patients: ens_embed kept, descriptive only")
        out["targets"][k] = res
    run = ROOT / "runs" / f"PX04_analysis_{Path(a.scores).parent.name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    run.mkdir(parents=True)
    (run / "analysis.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    for k, r in out["targets"].items():
        print(f"{k}: n {r['n_scans']} pos {r['n_positive']} ens_embed AUROC {r['prompts'].get('ens_embed', {}).get('auroc')} selected {r['selected']}")
    print(f"-> {run.relative_to(ROOT)}")
    return 0


def cmd_rescore(a, cfg):
    """CPU only: recompute scores from a run's stored image and text embeddings with the per-model convention."""
    src = ROOT / a.run
    sm = json.loads((src / "run_manifest.json").read_text(encoding="utf-8"))
    model = "COLIPRI" if "COLIPRI" in sm["model"] else "CT-CLIP"
    zi = np.load(src / ("image_embeddings.npz" if model == "COLIPRI" else "image_latents.npz"))
    zt = np.load(src / "text_embeddings.npz")
    text = {(k.split("|")[0], int(k.split("|")[1]), k.split("|")[2]): zt[k] for k in zt.files}
    run = ROOT / "runs" / f"{src.name.rsplit('_', 2)[0]}_rescored_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    run.mkdir(parents=True)
    man = base_manifest(run, sm["model"])
    man.update(rescored_from=str(src.relative_to(ROOT)), source_files_sha256={f: sha(src / f) for f in ("text_embeddings.npz", "image_embeddings.npz", "image_latents.npz") if (src / f).exists()},
               temperature=float(zi["temperature"]), score_convention=SCORE_CONVENTION[model], scans=int(len(zi["scans"])),
               reason="EM7 found that COLIPRI scores were computed as sigmoid(margin x temperature); the COLIPRI package divides by the temperature")
    write_run(run, score_all(zi["emb"], [str(x) for x in zi["scans"]], text, cfg, float(zi["temperature"]), model), man)
    print(f"-> {run.relative_to(ROOT)}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    c = sp.add_parser("colipri")
    c.add_argument("--embeddings", nargs="+", required=True)
    c.add_argument("--encode-missing", nargs="*", default=[])
    t = sp.add_parser("ctclip")
    g = t.add_mutually_exclusive_group(required=True)
    g.add_argument("--cases", nargs="+")
    g.add_argument("--case-file")
    r = sp.add_parser("rescore")
    r.add_argument("--run", required=True)
    n = sp.add_parser("analyse")
    n.add_argument("--scores", required=True)
    n.add_argument("--dev", required=True)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    cfg = json.loads(CFG_PATH.read_text(encoding="utf-8"))
    return {"colipri": cmd_colipri, "ctclip": cmd_ctclip, "rescore": cmd_rescore, "analyse": cmd_analyse}[a.cmd](a, cfg)


if __name__ == "__main__":
    sys.exit(main())
