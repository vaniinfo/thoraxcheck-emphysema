"""Read the loadable validation series a second time with DCMTK (dcmdump, dcmdjpeg) and compare with the project loader.

DCMTK shares no code with pydicom, which the project loader and the earlier reference reader both use for the header. Everything is
local and read-only; decoded pixels stay in a temporary folder that is removed. Output: counts and labels V01.. only.
Usage: .venv/Scripts/python.exe scripts/dicom_dcmtk_check.py --data <datasets>/idc_dicom_validation --dcmtk <3D Slicer folder> --out runs/DV2_..."""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
LOADED = ["V01", "V02", "V03", "V04", "V05", "V06", "V07", "V09", "V10", "V11", "V14"]
TAGS = {"0028,0010": "rows", "0028,0011": "cols", "0028,0100": "alloc", "0028,0101": "stored", "0028,0103": "signed", "0028,1052": "inter", "0028,1053": "slope", "0020,0032": "ipp", "0020,0037": "iop",
        "0028,0030": "ps", "0028,0120": "pad", "0002,0010": "syntax"}
NATIVE = ("LittleEndianExplicit", "LittleEndianImplicit")


def dcmtk(tools: str, exe: str, *args) -> str:
    env = os.environ | {"PATH": f"{tools}/lib/Slicer-5.12;{tools}/bin;{os.environ['PATH']}"}
    p = subprocess.run([f"{tools}/bin/{exe}", *args], env=env, capture_output=True, text=True, errors="replace")
    if p.returncode:
        raise RuntimeError(f"{exe}: {p.stderr.strip()[:200]}")
    return p.stdout


def header(tools, f) -> dict:
    h = {}
    for ln in dcmtk(tools, "dcmdump.exe", "-q", *[x for t in TAGS for x in ("+P", t)], str(f)).splitlines():
        m = re.match(r"\s*\(([0-9a-f]{4},[0-9a-f]{4})\) \w\w (?:\[(.*?)\]|=?(\S+))", ln)
        if m and m.group(1) in TAGS:
            h.setdefault(TAGS[m.group(1)], m.group(2) if m.group(2) is not None else m.group(3))
    return h


def one_slice(a):
    tools, f, tmp = a
    with tempfile.TemporaryDirectory(dir=tmp) as t:
        src, h = f, header(tools, f)
        first = h["syntax"]
        if first not in NATIVE:                                                         # big-endian or lossless JPEG: DCMTK converts to plain little-endian first
            src = Path(t) / "plain.dcm"
            dcmtk(tools, "dcmdjpeg.exe", "+te", str(f), str(src))
            h = header(tools, src)
        raw = Path(t) / "raw"
        raw.mkdir()
        dcmtk(tools, "dcmdump.exe", "-q", "+W", str(raw), str(src))
        r, c = int(h["rows"]), int(h["cols"])
        big = [p for p in raw.iterdir() if p.stat().st_size == r * c * 2]
        if len(big) != 1 or h["alloc"] != "16":
            raise RuntimeError("pixel data not written as one 16-bit image")
        v = np.fromfile(big[0], "<i2" if h["signed"] == "1" else "<u2").reshape(r, c).astype(np.int64)
    hu = v * float(h["slope"]) + float(h["inter"])
    iop = np.array([float(x) for x in h["iop"].split("\\")])
    ipp = np.array([float(x) for x in h["ipp"].split("\\")])
    return float(ipp @ np.cross(iop[:3], iop[3:])), ipp.tolist(), iop.tolist(), [float(x) for x in h["ps"].split("\\")], h.get("pad"), first, hu.astype(np.int32)


def series(a):
    lab, data, tools, tmp, workers = a
    from lung_ct.ingest import dicom_series as D
    s = D.candidates(Path(data) / lab)["series"]
    if len(s) != 1:
        raise RuntimeError(f"{lab}: {len(s)} series")
    ours = D.load_files(s[0]["files"], padding="keep")
    with ProcessPoolExecutor(workers) as ex:
        sl = sorted(ex.map(one_slice, [(tools, f, tmp) for f in s[0]["files"]], chunksize=4), key=lambda x: x[0])
    vol = np.stack([x[6].T for x in sl], axis=2)
    iop, ps, p0 = np.array(sl[0][2]), sl[0][3], np.array(sl[0][1])
    n = np.cross(iop[:3], iop[3:])
    dz = (sl[-1][0] - sl[0][0]) / (len(sl) - 1)
    lps = np.eye(4)
    lps[:3, 0], lps[:3, 1], lps[:3, 2], lps[:3, 3] = iop[:3] * ps[1], iop[3:] * ps[0], n * dz, p0
    ras = np.diag([-1.0, -1, 1, 1]) @ lps
    far = np.array([[i, j, k, 1] for i in (0, vol.shape[0] - 1) for j in (0, vol.shape[1] - 1) for k in (0, vol.shape[2] - 1)], float).T
    q = ours["hu"]
    return {"label": lab, "slices": len(sl), "syntax": sorted({x[5] for x in sl}), "same_shape": vol.shape == q.shape, "voxels": int(vol.size), "different_voxels": int((vol != q).sum()) if vol.shape == q.shape else None,
            "corner_mm": float(np.abs((ras - ours["affine_ras"]) @ far).max()), "padding_tag": sorted({str(x[4]) for x in sl}), "padding_tag_loader": ours["report"]["padding"]["tag_value"],
            "at_or_below_m950": int((vol <= -950).sum()), "below_m1024": int((vol < -1024).sum()), "loader_warns_untagged": ours["report"]["padding"]["suspected_untagged_padding"]}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for x in ("--data", "--dcmtk", "--out"):
        ap.add_argument(x, required=True)
    ap.add_argument("--only", nargs="*", default=LOADED)
    ap.add_argument("--workers", type=int, default=20)
    a = ap.parse_args()
    out = ROOT / a.out if not Path(a.out).is_absolute() else Path(a.out)
    (out / "local").mkdir(parents=True, exist_ok=True)
    res = []
    for lab in a.only:
        try:
            r = series((lab, a.data, a.dcmtk, str(out / "local"), a.workers))
        except Exception as e:  # noqa: BLE001  a failure is a result here
            r = {"label": lab, "failed": f"{type(e).__name__}: {e}"}
        res.append(r)
        print(json.dumps(r), flush=True)
    (out / ("dcmtk_check_" + "_".join(a.only) + ".json" if a.only != LOADED else "dcmtk_check.json")).write_text(json.dumps(res, indent=1), encoding="utf-8")
    return int(any("failed" in r or r["different_voxels"] or not r["same_shape"] for r in res))


if __name__ == "__main__":
    sys.exit(main())
