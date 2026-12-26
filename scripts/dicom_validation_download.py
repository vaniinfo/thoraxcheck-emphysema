"""Download the frozen public DICOM validation set (configs/dicom_validation_v1.json). Files go outside Git.

Every object is checked against its size and storage MD5 (ETag); SHA-256 values are written beside the data. Existing good files are kept.
Usage: .venv/Scripts/python.exe scripts/dicom_validation_download.py --out <datasets>/idc_dicom_validation
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def one(job):
    url, dst, size, md5 = job
    if dst.exists() and dst.stat().st_size == size:
        b = dst.read_bytes()
    else:
        for attempt in range(4):
            try:
                b = urllib.request.urlopen(url, timeout=60).read()
                break
            except OSError as e:
                if attempt == 3:
                    return dst, None, f"download failed: {e}"
        dst.write_bytes(b)
    if len(b) != size:
        return dst, None, "size differs"
    if "-" not in md5 and hashlib.md5(b).hexdigest() != md5:
        return dst, None, "MD5 differs"
    return dst, hashlib.sha256(b).hexdigest(), "ok" if "-" not in md5 else "ok (multipart ETag: size only)"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--inventory", type=Path, default=ROOT / "local/dicom_plan/inventory_v1.json")
    a = ap.parse_args()
    cfg = json.loads((ROOT / "configs/dicom_validation_v1.json").read_text(encoding="utf-8"))
    raw = a.inventory.read_bytes()
    if hashlib.sha256(raw).hexdigest() != cfg["inventory_sha256"]:
        raise SystemExit("STOP: inventory differs from the frozen one")
    if ROOT in a.out.resolve().parents:
        raise SystemExit("STOP: the data folder must be outside the repository")
    jobs = []
    for s in json.loads(raw)["series"]:
        d = a.out / s["label"]
        d.mkdir(parents=True, exist_ok=True)
        jobs += [(f"https://{s['bucket']}.s3.amazonaws.com/{k}", d / k.split("/")[-1], n, e) for k, n, e in s["objects"]]
    with ThreadPoolExecutor(24) as ex:
        res = list(ex.map(one, jobs))
    bad = [(str(p), m) for p, h, m in res if h is None]
    man = {"source": cfg["source"], "config_id": cfg["config_id"], "files": len(res), "bytes": sum(j[2] for j in jobs), "failed": bad,
           "series": [{k: s[k] for k in ("label", "collection", "licence", "doi", "files", "bytes")} for s in cfg["series"]],
           "sha256": {p.relative_to(a.out).as_posix(): h for p, h, _ in res}}
    (a.out / "MANIFEST.json").write_text(json.dumps(man, indent=1), encoding="utf-8")
    print(json.dumps({"files": len(res), "bytes": man["bytes"], "failed": len(bad), "status": sorted({m for _, _, m in res})}))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
