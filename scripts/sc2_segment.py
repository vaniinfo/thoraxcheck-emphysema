"""SC2: make candidate lung masks (configs/independent_segmentation_v1.json). Runs in the model environment, one model per process.

Reads <run>/local/jobs.json (code, CT path) and writes, under <run>/local/masks/<model>/, for every scan:
  <code>_raw.nii.gz    the model's own labels on the native CT grid, unchanged
  <code>_lungs.nii.gz  1 = right lung, 2 = left lung, from the documented labels
  <code>.json          geometry checks, times, memory, hashes
An existing result is never overwritten; a second attempt needs --retry with a reason and is recorded. Nothing is downloaded or sent.
Usage: <model python> scripts/sc2_segment.py --run runs/SC2_... --model NV --weights <hub folder>
       <model python> scripts/sc2_segment.py --run runs/SC2_... --model LM --weights <folder with pkgs and weights>"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata as md
import json
import os
import platform
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
os.environ["HF_HUB_OFFLINE"] = "1"
CFG_FILE = ROOT / "configs/independent_segmentation_v1.json"
CFG = json.loads(CFG_FILE.read_text(encoding="utf-8"))


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def centre_dice(a, b) -> float:
    """Overlap in the central 60 % of each axis; outside its own crop a model has no data."""
    i = tuple(slice(n // 5, n - n // 5) for n in b.shape)
    return float(2 * (a[i] & b[i]).sum() / max(1, a[i].sum() + b[i].sum()))


class NV:
    def __init__(self, weights: Path, spec: dict):
        import run_nvsegment as R
        self.R, R.MODEL_CACHE = R, weights
        self.cfg = json.loads((ROOT / "configs/nvsegment_ct_v1.json").read_text(encoding="utf-8"))
        m = self.cfg["model"]
        if (m["revision"], m["weights_sha256"]) != (spec["revision"], spec["weights_sha256"]):
            raise RuntimeError("the two configs name different weights")
        self.net, self.info = R.load_network(m, R.snapshot_dir(m))          # checks the weights hash
        self.pre, self.allowed = R.preprocessing(self.cfg), set(self.cfg["passes"]["everything"]["labels"])

    def __call__(self, ct: Path, img, out: Path):
        import nibabel as nib
        import numpy as np
        import torch
        from monai.apps.vista3d.transforms import VistaPostTransformd
        ev = self.cfg["passes"]["everything"]["labels"]
        data = self.pre({"image": str(ct)})
        scores = self.R.run_pass(self.net, data["image"], ev, self.cfg)
        post = VistaPostTransformd(keys="pred")({"pred": scores, "label_prompt": torch.as_tensor(ev)})
        del scores
        g = np.nan_to_num(post["pred"].cpu().numpy()[0], nan=0.0).round().astype(np.uint8)
        ga = post["pred"].affine.cpu().numpy().astype(float)
        nib.save(nib.Nifti1Image(g, ga), out.with_name(out.name + "_modelgrid.nii.gz"))
        pat = post["pred"].clone()                                    # known pattern (air below -500 HU) through the same way back: position check without the network
        p = self.cfg["preprocessing"]
        pat[...] = (data["image"] * (p["hu_max"] - p["hu_min"]) + p["hu_min"] < -500).to(pat.dtype)
        back, src = np.nan_to_num(self.R.to_source_grid(pat, data, self.pre).cpu().numpy()[0], nan=0.0) > 0.5, np.asanyarray(img.dataobj) < -500
        pos = centre_dice(back, src)
        lab = self.R.to_source_grid(post["pred"], data, self.pre)
        d = float(np.abs(lab.affine.cpu().numpy().astype(float) - img.affine).max())
        a = lab.cpu().numpy()[0]
        nan = int(np.isnan(a).sum())
        return np.nan_to_num(a, nan=0.0).round().astype(np.uint8), {"model_grid": list(g.shape), "model_affine": ga.tolist(), "inverted_affine_max_difference_mm": d, "voxels_without_prediction": nan, "position_check_dice": pos}


class LM:
    def __init__(self, weights: Path, spec: dict):
        w = weights / "weights" / spec["weights_file"]
        if sha(w) != spec["weights_sha256"]:
            raise RuntimeError("weights hash differs from the config")
        from lungmask.mask import LMInferer
        if "lungmask " + md.version("lungmask") != spec["package"]:
            raise RuntimeError("lungmask version differs from the config")
        self.inf, self.info, self.allowed = LMInferer(modelpath=str(w), tqdm_disable=True), {"weights_sha256": spec["weights_sha256"]}, {1, 2}

    def __call__(self, ct: Path, img, out: Path):
        import numpy as np
        import SimpleITK as sitk
        im = sitk.ReadImage(str(ct))
        arr = sitk.GetArrayViewFromImage(im).transpose(2, 1, 0)
        same = arr.shape == img.shape and bool(np.array_equal(arr, np.asanyarray(img.dataobj)))
        if not same:
            raise RuntimeError("SimpleITK and nibabel do not read the same HU in the same order")
        n = [s - 1 for s in img.shape]
        far = np.array(im.TransformIndexToPhysicalPoint([int(x) for x in n])) * [-1, -1, 1]        # LPS -> RAS, explicit
        d = float(np.abs(far - (img.affine @ np.append(n, 1))[:3]).max())
        from lungmask import utils
        lps = sitk.DICOMOrient(im, "LPS")                            # position check without the network: known pattern through its own resizing and back
        a = sitk.GetArrayFromImage(lps)
        small, boxes = utils.preprocess(a.copy(), resolution=[256, 256])
        pat = np.asarray([utils.reshape_mask((small[k] < -500).astype(np.uint8), boxes[k], a.shape[1:]) for k in range(a.shape[0])], np.uint8)
        pos = centre_dice(pat > 0, a < -500)
        return self.inf.apply(im).transpose(2, 1, 0).astype(np.uint8), {"position_check_dice": pos, "same_hu_in_both_readers": same, "far_corner_difference_mm": d}


def one(model, spec, job, out: Path, attempt: dict) -> dict:
    import nibabel as nib
    import numpy as np
    import torch
    t, ct = time.time(), Path(job["ct"])
    img = nib.load(ct)
    torch.cuda.reset_peak_memory_stats()
    rec = {"code": job["code"], "model": spec["id"], "attempt": attempt, "config_sha256": sha(CFG_FILE), "ct_sha256": sha(ct), "started_utc": datetime.now(timezone.utc).isoformat()}
    if job.get("ct_sha256") and rec["ct_sha256"] != job["ct_sha256"]:
        raise RuntimeError("CT file hash differs from the job")
    raw, extra = model(ct, img, out)
    rec.update(extra)
    rec["checks"] = {"shape": raw.shape == img.shape, "affine": max(extra.get("inverted_affine_max_difference_mm", 0), extra.get("far_corner_difference_mm", 0)) < 1e-2,
                     "labels_documented": set(np.unique(raw).tolist()) <= {0} | model.allowed}
    lungs = np.zeros(raw.shape, np.uint8)
    lungs[np.isin(raw, spec["right_labels"])] = 1
    lungs[np.isin(raw, spec["left_labels"])] = 2
    for name, a in (("raw", raw), ("lungs", lungs)):
        nib.save(nib.Nifti1Image(a, img.affine), out.with_name(f"{out.name}_{name}.nii.gz"))
    rec.update(status="ok" if all(rec["checks"].values()) else "failed check", lungs_array_sha256=hashlib.sha256(lungs.tobytes()).hexdigest(), seconds=round(time.time() - t, 1),
               peak_gpu_mb=round(torch.cuda.max_memory_allocated() / 2**20))
    return rec


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--jobs", default="local/jobs.json")
    ap.add_argument("--out", default="local/masks", help="local/synthetic_masks for the phantom")
    ap.add_argument("--model", choices=["NV", "LM"], required=True)
    ap.add_argument("--weights", type=Path, required=True)
    ap.add_argument("--retry", help="reason for the one permitted second attempt of failed scans")
    a = ap.parse_args()
    if a.model == "LM":
        sys.path.insert(0, str(a.weights / "pkgs"))
    run = a.run if a.run.is_absolute() else ROOT / a.run
    spec = next(c for c in CFG["candidates"] if c["id"] == a.model)
    out = run / a.out / a.model
    out.mkdir(parents=True, exist_ok=True)
    jobs = json.loads((run / a.jobs).read_text(encoding="utf-8"))
    if sum(j["kind"] == "scan" for j in jobs) > CFG["scans"]["maximum"]:
        raise SystemExit("more scans than the design permits")
    import torch
    t = time.time()
    model = {"NV": NV, "LM": LM}[a.model](a.weights, spec)
    env = {"python": platform.python_version(), "platform": platform.platform(), "gpu": torch.cuda.get_device_name(0), "load_seconds": round(time.time() - t, 1),
           "packages": {p: md.version(p) for p in ("torch", "numpy", "scipy", "nibabel") + (("monai", "safetensors") if a.model == "NV" else ("lungmask", "SimpleITK", "scikit-image", "fill-voids"))}}
    bad = 0
    for j in jobs:
        p, prev = out / f"{j['code']}.json", None
        if p.exists():
            prev = json.loads(p.read_text(encoding="utf-8"))
            if prev["status"] == "ok" or not a.retry or prev["attempt"]["number"] > 1:
                print(j["code"], "kept:", prev["status"])
                continue
        att = {"number": 1 if prev is None else 2, "reason": a.retry if prev else None, "previous": prev}
        try:
            rec = one(model, spec, j, out / j["code"], att)
        except Exception as e:  # noqa: BLE001
            rec = {"code": j["code"], "model": a.model, "attempt": att, "status": "failed", "error": f"{type(e).__name__}: {e}", "traceback": traceback.format_exc()}
        p.write_text(json.dumps({**rec, "environment": env, "model_info": model.info}, indent=1), encoding="utf-8")
        bad += rec["status"] != "ok"
        print(j["code"], rec["status"], rec.get("seconds"), "s", rec.get("peak_gpu_mb"), "MB", rec.get("error", ""), flush=True)
        torch.cuda.empty_cache()
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
