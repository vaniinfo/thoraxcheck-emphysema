"""Independent DICOM reference for validating src/lung_ct/ingest/dicom_series.py. It must never import lung_ct or pydicom.

Own minimal parser (implicit / explicit little endian, explicit big endian, encapsulated fragments), own lossless JPEG decoder
(ITU-T T.81 process 14, any predictor, one component) and own geometry, padding and densitometry arithmetic.
SimpleITK (GDCM) is a third reading of the pixels. Reads only the frozen public validation set.

Usage: .venv/Scripts/python.exe scripts/dicom_reference_reader.py --data <datasets>/idc_dicom_validation --out runs/DV1_.../reference
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

LONG = {b"OB", b"OW", b"OF", b"SQ", b"UT", b"UN", b"UC", b"UR", b"OD", b"OL", b"OV", b"SV", b"UV"}
NAMES = {0x00080008: "ImageType", 0x00080016: "SOPClassUID", 0x00080018: "SOPInstanceUID", 0x00080060: "Modality", 0x00080070: "Manufacturer",
         0x0020000E: "SeriesInstanceUID", 0x00200052: "FrameOfReferenceUID", 0x00200032: "ImagePositionPatient", 0x00200037: "ImageOrientationPatient",
         0x00180050: "SliceThickness", 0x00181120: "GantryDetectorTilt", 0x00181210: "ConvolutionKernel", 0x00280002: "SamplesPerPixel",
         0x00280004: "PhotometricInterpretation", 0x00280008: "NumberOfFrames", 0x00280010: "Rows", 0x00280011: "Columns", 0x00280030: "PixelSpacing",
         0x00280100: "BitsAllocated", 0x00280101: "BitsStored", 0x00280102: "HighBit", 0x00280103: "PixelRepresentation", 0x00280120: "PixelPaddingValue",
         0x00280121: "PixelPaddingRangeLimit", 0x00281052: "RescaleIntercept", 0x00281053: "RescaleSlope", 0x00281054: "RescaleType",
         0x00282110: "LossyImageCompression", 0x00200013: "InstanceNumber", 0x00200011: "SeriesNumber"}
US = {0x00280002, 0x00280010, 0x00280011, 0x00280100, 0x00280101, 0x00280102, 0x00280103}
XS = {0x00280120, 0x00280121}                       # US or SS, decided by Pixel Representation
PIXEL = 0x7FE00010
IMPLICIT, BIG, JPEG_LL = "1.2.840.10008.1.2", "1.2.840.10008.1.2.2", {"1.2.840.10008.1.2.4.57", "1.2.840.10008.1.2.4.70"}
UNCOMPRESSED = {IMPLICIT, "1.2.840.10008.1.2.1", BIG}


# ------------------------------------------------------------------ file parsing
def _elem(b, p, end, implicit):
    g, e = struct.unpack_from(end + "HH", b, p)
    if implicit or g == 0xFFFE:
        return (g << 16) | e, None, struct.unpack_from(end + "I", b, p + 4)[0], p + 8
    vr = b[p + 4:p + 6]
    if vr in LONG:
        return (g << 16) | e, vr, struct.unpack_from(end + "I", b, p + 8)[0], p + 12
    return (g << 16) | e, vr, struct.unpack_from(end + "H", b, p + 6)[0], p + 8


def _skip_sequence(b, p, end, implicit):
    """Position after an undefined-length sequence that starts at p."""
    while True:
        tag, _, n, q = _elem(b, p, end, implicit)
        if tag == 0xFFFEE0DD:
            return q
        if tag != 0xFFFEE000:
            raise ValueError("bad sequence")
        p = q + n if n != 0xFFFFFFFF else _skip_item(b, q, end, implicit)


def _skip_item(b, p, end, implicit):
    while True:
        tag, _, n, q = _elem(b, p, end, implicit)
        if tag == 0xFFFEE00D:
            return q
        p = q + n if n != 0xFFFFFFFF else _skip_sequence(b, q, end, implicit)


def parse(path) -> dict:
    b = Path(path).read_bytes()
    if b[128:132] != b"DICM":
        raise ValueError("no DICM marker")
    p, ts, raw = 132, None, {}
    while p < len(b) and struct.unpack_from("<H", b, p)[0] == 2:
        tag, _, n, q = _elem(b, p, "<", False)
        if tag == 0x00020010:
            ts = b[q:q + n].decode().strip("\0 ")
        p = q + n
    end, implicit = (">" if ts == BIG else "<"), ts == IMPLICIT
    out = {"TransferSyntax": ts, "fragments": None}
    while p < len(b):
        tag, vr, n, q = _elem(b, p, end, implicit)
        if n == 0xFFFFFFFF:
            if tag == PIXEL:
                fr = []
                while True:
                    t, _, m, r = _elem(b, q, "<", True)
                    if t == 0xFFFEE0DD:
                        break
                    fr.append(b[r:r + m])
                    q = r + m
                out["fragments"] = fr[1:]                    # the first item is the offset table
                break
            p = _skip_sequence(b, q, end, implicit)
            continue
        if tag == PIXEL:
            out["pixel_bytes"] = b[q:q + n]
            break
        if tag in NAMES:
            raw[tag] = b[q:q + n]
        p = q + n
    for t, v in raw.items():
        if t in US:
            out[NAMES[t]] = struct.unpack(end + "H", v[:2])[0]
        elif t in XS:
            out[NAMES[t]] = v
        else:
            out[NAMES[t]] = v.decode("latin-1").strip("\0 ")
    fmt = end + ("h" if out.get("PixelRepresentation") == 1 else "H")
    for t in XS:
        if out.get(NAMES[t]):
            out[NAMES[t]] = struct.unpack(fmt, out[NAMES[t]][:2])[0]
        else:
            out.pop(NAMES[t], None)
    out["endian"] = end
    return out


def ds(v) -> list[float]:
    return [float(x) for x in v.split("\\")]


# ------------------------------------------------------------------ pixels
def jpeg_lossless(buf: bytes) -> np.ndarray:
    """Decode one lossless-JPEG frame (Huffman, one component)."""
    p, tables, ri = 2, {}, 0
    while True:
        m, n = buf[p + 1], struct.unpack_from(">H", buf, p + 2)[0]
        seg = buf[p + 4:p + 2 + n]
        if m == 0xC4:
            i = 0
            while i < len(seg):
                tid, counts = seg[i] & 15, seg[i + 1:i + 17]
                vals = seg[i + 17:i + 17 + sum(counts)]
                lut, code, k = [None] * 65536, 0, 0
                for ln in range(1, 17):
                    for _ in range(counts[ln - 1]):
                        s = code << (16 - ln)
                        for x in range(s, s + (1 << (16 - ln))):
                            lut[x] = (ln, vals[k])
                        code, k = code + 1, k + 1
                    code <<= 1
                tables[tid] = lut
                i += 17 + len(vals)
        elif m == 0xC3:
            prec, rows, cols, nc = seg[0], *struct.unpack_from(">HH", seg, 1), seg[5]
            if nc != 1:
                raise ValueError("one component only")
        elif m == 0xDD:
            ri = struct.unpack(">H", seg)[0]
        elif m == 0xDA:
            lut, pred, pt = tables[seg[2] >> 4], seg[1 + 2 * seg[0]], seg[3 + 2 * seg[0]] & 15
            p += 2 + n
            break
        elif 0xC0 <= m <= 0xCF:
            raise ValueError("not lossless Huffman JPEG")
        p += 2 + n
    if ri:
        raise ValueError("restart intervals not supported by the reference")
    data = buf[p:].split(b"\xff\xd9")[0].replace(b"\xff\x00", b"\xff") + b"\0" * 8
    acc = nb = pos = 0
    out, prev = [], None
    for r in range(rows):
        row = [0] * cols
        for c in range(cols):
            while nb < 32:
                acc, pos, nb = ((acc << 8) | data[pos]) if pos < len(data) else acc << 8, pos + 1, nb + 8
            ln, s = lut[(acc >> (nb - 16)) & 0xFFFF]
            nb -= ln
            if s == 0:
                d = 0
            elif s == 16:
                d = 32768
            else:
                nb -= s
                d = (acc >> nb) & ((1 << s) - 1)
                if d < (1 << (s - 1)):
                    d -= (1 << s) - 1
            acc &= (1 << nb) - 1
            if r == 0:
                px = row[c - 1] if c else 1 << (prec - pt - 1)
            elif c == 0:
                px = prev[0]
            else:
                a, b_, cc = row[c - 1], prev[c], prev[c - 1]
                px = (a, b_, cc, a + b_ - cc, a + ((b_ - cc) >> 1), b_ + ((a - cc) >> 1), (a + b_) >> 1)[pred - 1]
            row[c] = (px + d) & 0xFFFF
        out.append(row)
        prev = row
    return (np.array(out, np.int64) << pt).astype(np.int64)


def stored(h: dict) -> np.ndarray:
    """Signed or unsigned stored values, rows x columns (int64)."""
    if h["fragments"] is not None:
        if h["TransferSyntax"] not in JPEG_LL:
            raise ValueError("no reference decoder for this transfer syntax")
        a = jpeg_lossless(b"".join(h["fragments"]))
    else:
        if h["BitsAllocated"] != 16:
            raise ValueError("16 bits allocated expected")
        n = h["Rows"] * h["Columns"]
        a = np.frombuffer(h["pixel_bytes"][:2 * n], h["endian"] + "u2").astype(np.int64).reshape(h["Rows"], h["Columns"])
    bs = h["BitsStored"]
    a = (a >> (h["HighBit"] + 1 - bs)) % (1 << bs)
    return np.where(a >= 1 << (bs - 1), a - (1 << bs), a) if h["PixelRepresentation"] == 1 else a


def padding_of(h: dict, st: np.ndarray, series_value=None) -> np.ndarray:
    v, lim = h.get("PixelPaddingValue"), h.get("PixelPaddingRangeLimit")
    if v is None:
        if series_value is None:
            return np.zeros(st.shape, bool)
        v, lim = series_value
    a, b = min(v, v if lim is None else lim), max(v, v if lim is None else lim)
    return ~((st < a) | (st > b))


# ------------------------------------------------------------------ densitometry (own arithmetic, no lung_ct)
def densitometry(values: np.ndarray, voxel_mm3: float) -> dict:
    v = np.sort(np.asarray(values).ravel())
    n = len(v)
    if not n:
        return {"n": 0}
    lt, le = int(np.searchsorted(v, -950, "left")), int(np.searchsorted(v, -950, "right"))
    pos = (n - 1) * 15 / 100                                                  # linear interpolation between order statistics
    k = int(pos)
    p15 = float(v[k]) + (pos - k) * (float(v[min(k + 1, n - 1)]) - float(v[k]))
    edges = np.arange(-1100, 201, 1)
    cum = np.searchsorted(v, edges, "left")
    return {"n": n, "volume_ml": n * voxel_mm3 / 1000, "lt": lt, "le": le, "eq": le - lt, "lav_lt_ml": lt * voxel_mm3 / 1000, "lav_le_ml": le * voxel_mm3 / 1000,
            "laa_lt": 100 * lt / n, "laa_le": 100 * le / n, "perc15": p15, "cumulative_from_minus_1100": cum.tolist()}


def masks(shape_xyz) -> dict:
    """Synthetic masks in (x, y, z) order: central box and inscribed ellipsoid. No anatomical meaning."""
    nx, ny, nz = shape_xyz
    box = np.zeros(shape_xyz, bool)
    box[nx // 4:nx - nx // 4, ny // 4:ny - ny // 4, nz // 4:nz - nz // 4] = True
    ax = [((np.arange(n) - (n - 1) / 2) / (0.45 * n)) ** 2 for n in shape_xyz]
    ell = ax[0][:, None, None] + ax[1][None, :, None] + ax[2][None, None, :] <= 1
    return {"box": box, "ellipsoid": ell}


# ------------------------------------------------------------------ one series
def _one_file(path) -> tuple:
    h = parse(path)
    try:
        st = stored(h)
    except (ValueError, KeyError) as e:
        return {k: v for k, v in h.items() if k not in ("pixel_bytes", "fragments")}, None, str(e)
    return {k: v for k, v in h.items() if k not in ("pixel_bytes", "fragments")}, st.astype(np.int32), None


def _sitk(path) -> np.ndarray:
    import SimpleITK as sitk
    return sitk.GetArrayFromImage(sitk.ReadImage(str(path)))[0]


def series(job) -> dict:
    folder, out = Path(job[0]), Path(job[1])
    files = sorted(folder.glob("*.dcm"))
    got = [_one_file(f) for f in files]
    H = [g[0] for g in got]
    vals = lambda k: Counter(str(h.get(k)) for h in H)                                       # noqa: E731
    keep = ("TransferSyntax", "Modality", "ImageType", "Manufacturer", "ConvolutionKernel", "SliceThickness", "GantryDetectorTilt", "BitsAllocated", "BitsStored",
            "HighBit", "PixelRepresentation", "RescaleSlope", "RescaleIntercept", "RescaleType", "PixelPaddingValue", "PixelPaddingRangeLimit",
            "PhotometricInterpretation", "LossyImageCompression", "NumberOfFrames", "Rows", "Columns", "PixelSpacing", "ImageOrientationPatient")
    r = {"label": folder.name, "files": len(files), "metadata": {k: dict(vals(k).most_common(6)) for k in keep}}
    r["undecodable"] = sorted({g[2] for g in got if g[2]})
    if any("ImagePositionPatient" not in h or "PixelSpacing" not in h for h in H):
        return r | {"volume": False, "why": "no complete geometry tags"}
    iop = np.array([ds(h["ImageOrientationPatient"]) for h in H])
    pos = np.array([ds(h["ImagePositionPatient"]) for h in H])
    row, col = iop[0, :3], iop[0, 3:]
    nrm = np.array([row[1] * col[2] - row[2] * col[1], row[2] * col[0] - row[0] * col[2], row[0] * col[1] - row[1] * col[0]])
    s = pos @ nrm
    o = np.argsort(s, kind="stable")
    d = np.diff(s[o])
    lat = pos[o] - np.outer(s[o], nrm)
    r["geometry"] = {"normal": nrm.tolist(), "orientation_spread": float(np.ptp(iop, axis=0).max()), "spacing_min": float(d.min()), "spacing_median": float(np.median(d)),
                     "spacing_max": float(d.max()), "same_position_pairs": int((d < 1e-3).sum()), "lateral_shift_mm": float(np.linalg.norm(lat - lat[0], axis=1).max()),
                     "instance_numbers_follow_position": bool(np.all(np.diff([int(H[i].get("InstanceNumber") or 0) for i in o]) > 0))}
    regular = d.min() > 1e-3 and d.max() - d.min() < 0.02 * np.median(d) + 0.02
    same = all(len(vals(k)) == 1 for k in ("Rows", "Columns", "PixelSpacing"))
    if r["undecodable"] or not same:
        return r | {"volume": False, "why": "; ".join(r["undecodable"]) or "mixed matrix or pixel size"}
    tagged = sorted({(h["PixelPaddingValue"], h.get("PixelPaddingRangeLimit")) for h in H if "PixelPaddingValue" in h}, key=str)
    sv = tagged[0] if len(tagged) == 1 else None
    rows_sp, cols_sp = ds(H[0]["PixelSpacing"])
    dz = float(np.median(d))
    vol, pad, sitk_diff, sitk_max = [], [], 0, 0.0
    for i in o:
        h, st = H[i], got[i][1]
        hu = st * ds(h["RescaleSlope"])[0] + ds(h["RescaleIntercept"])[0]
        t = _sitk(files[i]).astype(np.float64)
        sitk_diff += int((t != hu).sum())
        sitk_max = max(sitk_max, float(np.abs(t - hu).max()))
        vol.append(hu)
        pad.append(padding_of(h, st, sv))
    vol, pad = np.stack(vol).transpose(2, 1, 0), np.stack(pad).transpose(2, 1, 0)                    # x = column, y = row, z = slice
    r["simpleitk_vs_own"] = {"voxels": int(vol.size), "different": sitk_diff, "max_abs_difference": sitk_max}
    if not regular:
        return r | {"volume": False, "why": "slices not evenly spaced"}
    corners = {f"{i}{j}{k}": (pos[o[0]] + row * cols_sp * i * (vol.shape[0] - 1) + col * rows_sp * j * (vol.shape[1] - 1) + nrm * dz * k * (vol.shape[2] - 1)).tolist()
               for i in (0, 1) for j in (0, 1) for k in (0, 1)}
    vv = rows_sp * cols_sp * dz
    r.update(volume=True, shape=list(vol.shape), spacing_mm=[cols_sp, rows_sp, dz], corners_lps=corners, padding_tags=[list(x) for x in tagged],
             files_without_padding_tag=sum("PixelPaddingValue" not in h for h in H), padding_voxels=int(pad.sum()), hu_min=float(vol.min()), hu_max=float(vol.max()),
             voxels_at_minus_950=int((vol == -950).sum()), slice_order=[hashlib.sha256(H[i]["SOPInstanceUID"].encode()).hexdigest()[:12] for i in o])
    r["densitometry"] = {}
    for name, m in masks(vol.shape).items():
        r["densitometry"][name] = {"valid": densitometry(vol[m & ~pad], vv), "padding_in_mask": int((m & pad).sum())}
    out.mkdir(parents=True, exist_ok=True)
    integral = bool(np.all(vol == np.round(vol)))
    np.save(out / f"{folder.name}_hu.npy", vol.astype(np.int32) if integral else vol)
    np.save(out / f"{folder.name}_pad.npy", np.packbits(pad))
    return r


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True, help="folder for reference.json")
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    lab = sorted(p for p in a.data.iterdir() if p.is_dir() and p.name.startswith("V"))
    with ProcessPoolExecutor(a.workers) as ex:
        res = list(ex.map(series, [(str(p), str(a.data / "_reference")) for p in lab]))
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "reference.json").write_text(json.dumps({r["label"]: r for r in res}, indent=0), encoding="utf-8")
    bad = [m for m in sys.modules if m.split(".")[0] in ("lung_ct", "pydicom")]
    print(len(res), "series; forbidden modules loaded:", bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
