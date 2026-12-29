"""Build the local SC2 comparison pages (docs/parenchyma/94). Study team only; the pages hold CT and never enter Git or leave this computer.

One page per scan of <run>/local/jobs_all.json plus index.html, in <run>/local/viewer. Reads finished masks and results; runs no model.
Usage: .venv/Scripts/python.exe scripts/build_sc2_viewer.py --run runs/SC2_..."""
from __future__ import annotations

import argparse
import base64
import gzip
import html
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import nibabel as nib
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
import sc2_viewer_assets as A  # noqa: E402
from lung_ct.parenchyma import methods as M  # noqa: E402
from lung_ct.parenchyma.hu import nifti_native_hu, voxel_geometry  # noqa: E402

CFG = json.loads((ROOT / "configs/independent_segmentation_v1.json").read_text(encoding="utf-8"))
NOTE = ("5 % reference: whole voxel counts, at or below -950 HU. Comparison only; criterion not applied for interpretation. ")
WHY = {"sharp": "The kernel is not suitable.", "soft": "Contrast and breath-hold are not recorded."}
MARGIN_MM = 30


def lps(a: np.ndarray, aff: np.ndarray) -> np.ndarray:
    """Axes reordered and flipped to x = left, y = back, z = up. No interpolation; the side comes from the affine."""
    o = nib.orientations.ornt_transform(nib.io_orientation(aff), nib.orientations.axcodes2ornt("LPS"))
    return nib.orientations.apply_orientation(a, o)


def spacing_lps(aff) -> list[float]:
    voxel_geometry(aff)                                                          # refuses oblique grids
    return [float(np.abs(aff[i, :3]).max()) for i in range(3)]


def chunk(cls: str, a: np.ndarray) -> str:
    return f'<script type="text/plain" class="{cls}">{base64.b64encode(gzip.compress(a.tobytes(), 4)).decode()}</script>'


def build_page(code: str, hu, aff, base, stored: dict, cands: list[dict], kernel: str) -> str:
    """base and cands[i]['mask']: 1 right, 2 left. stored: whole-lung counts of the measurement. A candidate without mask keeps its reason."""
    if not np.issubdtype(hu.dtype, np.integer) or hu.min() < -32768 or hu.max() > 32767:
        raise ValueError("whole-number HU within 16 bits needed")
    sp = spacing_lps(aff)
    bits = base.astype(np.uint8).copy()
    for c in cands:
        if c["status"] == "ok":
            bits |= (c["mask"].astype(np.uint8) << {"NV": 2, "LM": 4}[c["id"]]).astype(np.uint8)
    H, B = lps(hu, aff), lps(bits, aff)
    cut = []
    for ax in range(3):
        i, m = np.flatnonzero(B.any(axis=tuple(a for a in range(3) if a != ax))), int(np.ceil(MARGIN_MM / sp[ax]))
        cut.append(slice(max(0, i[0] - m), min(B.shape[ax], i[-1] + 1 + m)))
    full, H, B = H.shape, np.ascontiguousarray(H[tuple(cut)].transpose(2, 1, 0)).astype(np.int16), np.ascontiguousarray(B[tuple(cut)].transpose(2, 1, 0))
    nz, ny, nx = H.shape
    d = H.copy()
    d[..., 1:] = H[..., 1:] - H[..., :-1]                                        # wraps like the page's 16-bit sum
    n = max(1, 6_000_000 // (nx * ny))
    parts = [chunk("hu", d[k:k + n]) for k in range(0, nz, n)] + [chunk("mk", B[k:k + n]) for k in range(0, nz, n)]
    area = ((B & 3) > 0).sum((1, 2))
    z = int(np.argmax(area))
    yx = np.argwhere((B[z] & 3) == 1).mean(0)
    row = lambda c, s: {"id": c["id"], "name": c["name"], "region": c["region"], "status": c["status"], "reason": c.get("reason", ""), "warnings": c.get("warnings", []),  # noqa: E731
                        **({k: int(s[k]) for k in ("n", "lt", "le")} if c["status"] == "ok" else {})}
    meta = {"version": A.VERSION, "code": code, "shape": [nx, ny, nz], "spacing": sp, "voxel_ml": float(np.prod(sp) / 1000), "start": [int(yx[1]), int(yx[0]), z],
            "baseline": row({"id": "TS", "name": "TotalSegmentator", "region": "Five lobes (Method A), saved mask. " + CFG["baseline"]["definition_note"].capitalize() + ".", "status": "ok"}, stored),
            "candidates": [row(c, c.get("stored")) for c in cands], "reference_note": NOTE + WHY[kernel],
            "crop_note": f"Shown: {nx} x {ny} x {nz} of {full[0]} x {full[1]} x {full[2]} voxels, all masks plus {MARGIN_MM} mm. Nothing inside a mask is left out."}
    t = json.dumps(meta).replace("<", "\\u003c")
    return A.PAGE.replace("__TITLE__", html.escape(code) + " - segmentation comparison").replace("__META__", t).replace("__CHUNKS__", "".join(parts))


def index_page(rows: list[dict]) -> str:
    e = html.escape
    tr = "".join(f"<tr><td><a href='{e(r['code'])}.html'>{e(r['code'])}</a></td><td>{e(r['kernel'])}</td>" + "".join(f"<td>{e(x)}</td>" for x in r["state"]) + "<td>not reviewed</td></tr>" for r in rows)
    return ("<!doctype html><html lang=en><meta charset=utf-8><meta http-equiv=Content-Security-Policy content=\"default-src 'none';style-src 'unsafe-inline'\"><title>SC2 segmentation comparison</title>"
            "<style>body{font:16px/1.45 Segoe UI,Arial;margin:24px;max-width:1100px}td,th{border:1px solid #999;padding:6px 10px;text-align:left}table{border-collapse:collapse}.w{color:#a33;font-weight:600}</style>"
            "<h1>Segmentation comparison, ten development scans</h1><p class=w>Study team only. Not approved for distribution. These pages contain CT images: do not copy, send or upload them.</p>"
            "<p>Each page shows the same CT with the baseline mask and with a second mask. No mask is the truth. The warnings are automatic and not confirmed errors.</p>"
            f"<table><tr><th>Scan</th><th>Kernel</th>{''.join('<th>' + e(c['name']) + '</th>' for c in CFG['candidates'])}<th>Review by a person</th></tr>{tr}</table>"
            "<p>Large scans need up to a minute to load.</p></html>")


def scan(a) -> dict:
    job, run = a
    run, code = Path(run), job["code"]
    state = {"code": code, "kernel": job["kernel"]}
    if job["ineligible"]:
        return {**state, "state": ["not eligible: " + "; ".join(job["ineligible"])] * 2, "page": False}
    rec = json.loads((run / "local/cases" / f"{code}.json").read_text(encoding="utf-8"))
    img = nib.load(job["ct"])
    hu = nifti_native_hu(img)
    c1 = json.loads((ROOT / "configs/parenchyma_feasibility_v1.json").read_text(encoding="utf-8"))
    seg = ROOT / "data/derived" / job["case"] / "segmentation"
    idx, _ = M.lobe_index({k: np.asanyarray(nib.load(seg / f"{r}.nii.gz").dataobj) > 0 for k, r in c1["lobes"].items()}, hu.shape)
    base, cands = np.where(np.isin(idx, (1, 2, 3)), 1, np.where(idx > 0, 2, 0)).astype(np.uint8), []
    for c in CFG["candidates"]:
        r = rec["models"][c["id"]]
        ok = r["status"] == "ok"
        cands.append({"id": c["id"], "name": c["name"], "region": c["region"], "status": r["status"], "reason": "; ".join(r["reasons"]), "warnings": r.get("warnings", []), "stored": r.get("whole"),
                      "mask": np.asanyarray(nib.load(run / "local/masks" / c["id"] / f"{code}_lungs.nii.gz").dataobj) if ok else None})
    (run / "local/viewer" / f"{code}.html").write_text(build_page(code, hu, img.affine, base, rec["TS"]["whole"], cands, job["kernel"]), encoding="utf-8")
    return {**state, "state": [("; ".join(c["warnings"]) or "mask present") if c["status"] == "ok" else "no mask: " + c["reason"] for c in cands], "page": True}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run", type=Path, required=True)
    a = ap.parse_args()
    run = a.run if a.run.is_absolute() else ROOT / a.run
    (run / "local/viewer").mkdir(parents=True, exist_ok=True)
    jobs = json.loads((run / "local/jobs_all.json").read_text(encoding="utf-8"))
    with ProcessPoolExecutor(4) as ex:
        rows = list(ex.map(scan, [(j, str(run)) for j in jobs]))
    (run / "local/viewer/index.html").write_text(index_page(rows), encoding="utf-8")
    print(sum(r["page"] for r in rows), "pages of", len(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
