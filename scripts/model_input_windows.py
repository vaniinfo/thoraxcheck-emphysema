"""EM16 step 1: the actual input window of each model, from the model's own preprocessing code (brief §3).

For each scan this records the world-space (nibabel RAS+, mm) affine and shape of the array the model receives:

  colipri   environments/colipri: colipri.get_processor(image_only=True).process_images(ScalarImage) - the package's own
            torchio transform (RAS, 2 mm linear, clamp, rescale, CropOrPad 192^3). The output image's affine is read.
            Geometry does not depend on intensities, so a zero image with the CT's affine and shape is used (fast).
  nvreason  environments/nvreason: the model snapshot's processor ImageLoader3D transforms (LoadImage, LPS, 2 mm,
            pad, AnatomySpatialCropd 'chest') on the REAL CT, because its crop depends on intensities (lung detection).
            The final Transposed / ToTensor steps are left out; the MetaTensor affine after the crop is read.
  ctclip    core env: lung_ct.emphysema.coverage.ctclip_window, the exact index arithmetic of scripts/run_ctclip.py
            (that code carries no affine; tested in tests/test_emphysema_coverage.py).

Usage: <env python> scripts/model_input_windows.py <model> --scans-file <txt> --out <json>
No model weights are loaded; nothing is sent anywhere.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import warnings
from pathlib import Path

import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))  # thoraxcheck-emphysema: scripts/ on the path for _paths
from _paths import CTRATE_DATASETS  # noqa: E402  thoraxcheck-emphysema: configured data roots (was hard-coded <datasets>/...)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
NVR_SNAPSHOT = ROOT / "models/nvreason/hub/models--nvidia--NV-Reason-CT/snapshots/386b93e034983f6c1fc841a43833a1b6a0cd9c13"


def ct_path(cid: str) -> Path:
    cands = [ROOT / "data/raw/ct_rate/volumes", (CTRATE_DATASETS / "em_followup/volumes"), (CTRATE_DATASETS / "cohortB/volumes")]
    try:
        import emphysema_clip_scores as S          # its resolver first (includes the calibration folder)
        p = S.ct_path(cid)
        if p.exists():
            return p
    except Exception:
        pass
    for d in cands:
        if (d / f"{cid}.nii.gz").exists():
            return d / f"{cid}.nii.gz"
    raise FileNotFoundError(cid)


def win_colipri(scans):
    import nibabel as nib
    import torch
    import torchio as tio
    from colipri import get_processor
    proc = get_processor(image_only=True)
    out = {}
    for cid in scans:
        t0 = time.time()
        p = ct_path(cid)
        img = nib.load(str(p))
        zero = tio.ScalarImage(tensor=torch.zeros((1, *img.shape[:3]), dtype=torch.float32), affine=img.affine)
        o = proc.process_images(zero)[0]
        out[cid] = {"affine": np.asarray(o.affine).tolist(), "shape": list(o.spatial_shape), "ct": str(p),
                    "source_affine": img.affine.tolist(), "source_shape": list(img.shape[:3]), "seconds": round(time.time() - t0, 1)}
        print(f"[colipri] {cid} {out[cid]['shape']} {out[cid]['seconds']} s", flush=True)
    return out


def win_nvreason(scans):
    import nibabel as nib
    sys.path.insert(0, str(NVR_SNAPSHOT))
    import importlib.util
    spec = importlib.util.spec_from_file_location("nvr_processor", NVR_SNAPSHOT / "processor.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    loader = mod.ImageLoader3D(pixdim=(2.0, 2.0, 2.0), spatial_size=(192, 192, 192))
    tr = loader.get_transforms()
    from monai.transforms import Compose
    names = [type(t).__name__ for t in tr.transforms]
    k = names.index("AnatomySpatialCropd")
    pre = Compose(tr.transforms[:k])                 # load, LPS, 2 mm, pad (MONAI tracks the affine through these)
    crop = tr.transforms[k]
    out = {}
    for cid in scans:
        t0 = time.time()
        p = ct_path(cid)
        src = nib.load(str(p))
        d = pre({"image": str(p), "anatomy_region": "chest"})
        im = d["image"]
        # AnatomySpatialCropd._crop_one slices the MetaTensor directly, which does not update its affine. The crop start is
        # therefore recomputed with the processor's own methods (same code path as _crop_one) and applied to the affine.
        sh = tuple(int(x) for x in im.shape[-3:])
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            bounds = crop._region_bounds(im, "chest")
        roi = crop.roi_size
        xs = crop._axis_start(sh[0], roi[0], (sh[0] - 1) / 2.0)
        ys = crop._axis_start(sh[1], roi[1], (sh[1] - 1) / 2.0)
        fallback = bounds is None
        zs = sh[2] - roi[2] if bounds is None else crop._axis_start(sh[2], roi[2], (float(bounds[0]) + float(bounds[1])) / 2.0)
        T = np.eye(4)
        T[:3, 3] = [xs, ys, zs]
        aff = np.asarray(im.affine, float) @ T
        orig = np.asarray(im.meta.get("original_affine", src.affine), float)
        out[cid] = {"affine": aff.tolist(), "shape": [int(r) for r in roi], "ct": str(p), "crop_start_on_2mm_grid": [int(xs), int(ys), int(zs)],
                    "lung_z_bounds_on_2mm_grid": list(bounds) if bounds is not None else None, "pre_crop_shape": list(sh),
                    "source_affine": src.affine.tolist(), "source_shape": list(src.shape[:3]),
                    "monai_original_affine_equals_nibabel": bool(np.allclose(orig, src.affine, atol=1e-3)),
                    "lung_detection_fallback": fallback, "warnings": [str(x.message) for x in w][:3], "seconds": round(time.time() - t0, 1)}
        print(f"[nvreason] {cid} {out[cid]['shape']} fallback={bool(fallback)} {out[cid]['seconds']} s", flush=True)
    return out


def win_ctclip(scans):
    import nibabel as nib
    from lung_ct.emphysema.coverage import ctclip_window
    out = {}
    for cid in scans:
        p = ct_path(cid)
        img = nib.load(str(p))
        A, sh = ctclip_window(img.shape[:3], img.header.get_zooms()[:3], img.affine)
        out[cid] = {"affine": A.tolist(), "shape": sh, "ct": str(p), "source_affine": img.affine.tolist(), "source_shape": list(img.shape[:3])}
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("model", choices=["colipri", "nvreason", "ctclip"])
    ap.add_argument("--scans-file", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    scans = [s.strip() for s in Path(a.scans_file).read_text().split() if s.strip()]
    outp = Path(a.out)
    done = json.loads(outp.read_text()) if outp.exists() else {}
    todo = [s for s in scans if s not in done]
    fn = {"colipri": win_colipri, "nvreason": win_nvreason, "ctclip": win_ctclip}[a.model]
    for i in range(0, len(todo), 10):                     # save every 10 scans (resumable)
        done.update(fn(todo[i:i + 10]))
        outp.write_text(json.dumps(done), encoding="utf-8")
    print(f"{a.model}: {len(done)} scans -> {outp}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
