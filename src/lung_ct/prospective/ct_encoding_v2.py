"""PROSPECTIVE DESIGN, version 2 of the encoding rules (configs/ct_encoding_design_v2.json, docs/parenchyma/86). Not a production rule.

Replaces rules S2 to S5 and E1 of version 1. Version 1 refused samples whose container had bits set above Bits Stored. That was wrong:
DICOM PS3.5 2026e section 8.1.1 says a receiver may assume nothing about unused bits. The existing decoder (stored_to_hu) ignores them, correctly.

Three things are kept apart:
  cell     the 16-bit container as read from the file (unsigned, byte order already applied). Unused bits: any content, never judged
  sample   the meaningful value: Bits Stored bits ending at High Bit, read as unsigned or two's complement
  decoded  samples that a library already extracted (for example pydicom pixel_array). Checked as numbers, never as raw bits
Image checks (padding, position, lower bound) are those of version 1, passed in by the caller. Nothing here accepts a scan."""
from __future__ import annotations

import math

import numpy as np

from lung_ct.parenchyma.hu import InvalidHU, stored_to_hu

CT_IMAGE = "1.2.840.10008.5.1.4.1.1.2"
REFUSED, INDETERMINATE = "refused", "indeterminate"
CODES = {"M1_metadata_malformed": REFUSED, "M2_encoding_not_supported": REFUSED, "S2_scaling_invalid": REFUSED, "S3_records_disagree": REFUSED, "U2_unit_not_hu": REFUSED,
         "D1_decoded_sample_out_of_range": REFUSED, "D2_hu_overflow": REFUSED, "U1_unit_uncertain": INDETERMINATE, "E1_not_from_source_header": INDETERMINATE}


class EncodingProblem(ValueError):
    def __init__(self, code: str, text: str):
        super().__init__(f"{code}: {text}")
        self.code = code


class ContractError(TypeError):
    """The caller passed the wrong kind of array (cells where decoded samples are expected, or the reverse)."""


def _int(x) -> bool:
    return isinstance(x, (int, np.integer)) and not isinstance(x, bool)


def _finite(x) -> bool:
    try:
        return x is not None and not isinstance(x, bool) and math.isfinite(float(x))
    except (TypeError, ValueError):
        return False


def sample_range(m: dict) -> tuple[int, int]:
    b = int(m["bits_stored"])
    return (-(1 << (b - 1)), (1 << (b - 1)) - 1) if m["pixel_representation"] == 1 else (0, (1 << b) - 1)


def unit_state(m: dict) -> str:
    """'recorded', 'implied', 'uncertain' or 'not_hu' (PS3.3 2026e Table C.8-3). Modality CT alone proves nothing."""
    t = m.get("rescale_type")
    if t not in (None, "", "HU"):
        return "not_hu"
    if m.get("multi_energy") not in (None, "NO"):
        return "uncertain"                                             # several kinds of multi-energy image exist; left open
    if t == "HU":
        return "recorded"
    it = [str(x).upper() for x in (m.get("image_type") or [])]
    return "implied" if len(it) >= 3 and it[0] == "ORIGINAL" and it[2] != "LOCALIZER" else "uncertain"


def encoding_codes(m: dict) -> list[str]:
    """Problems of the metadata. Harmless unused bits are not a problem and are not looked at here."""
    out = []
    ba, bs, hb, pr = (m.get(k) for k in ("bits_allocated", "bits_stored", "high_bit", "pixel_representation"))
    if not all(_int(x) for x in (ba, bs, hb, pr)) or not 1 <= bs <= ba or hb != bs - 1 or pr not in (0, 1):
        out.append("M1_metadata_malformed")
    elif ba != 16 or not 12 <= bs <= 16:
        out.append("M2_encoding_not_supported")
    it = [str(x).upper() for x in (m.get("image_type") or [])]
    if "M2_encoding_not_supported" not in out and (m.get("sop_class") != CT_IMAGE or m.get("samples_per_pixel") != 1 or m.get("photometric") not in ("MONOCHROME1", "MONOCHROME2")
                                                  or m.get("modality_lut_sequence") or m.get("float_pixel_data") or (len(it) >= 3 and it[2] == "LOCALIZER")):
        out.append("M2_encoding_not_supported")
    if not _finite(m.get("slope")) or not _finite(m.get("intercept")) or float(m["slope"]) == 0:
        out.append("S2_scaling_invalid")
    elif any((float(s), float(i)) != (float(m["slope"]), float(m["intercept"])) for s, i in m.get("other_records", ())):
        out.append("S3_records_disagree")
    u = unit_state(m)
    out += ["U2_unit_not_hu"] if u == "not_hu" else ["U1_unit_uncertain"] if u == "uncertain" else []
    if m.get("source") != "dicom_header":
        out.append("E1_not_from_source_header")
    return out


def _usable(m: dict) -> None:
    bad = [c for c in encoding_codes(m) if CODES[c] == REFUSED]
    if bad:
        raise EncodingProblem(bad[0], "metadata cannot be used")


def samples_from_cells(cells: np.ndarray, m: dict) -> np.ndarray:
    """Raw 16-bit containers -> samples. Whatever is in the unused bits is dropped, as the standard requires of a receiver."""
    _usable(m)
    a = np.asarray(cells)
    if a.dtype.kind != "u" or a.dtype.itemsize * 8 != m["bits_allocated"]:
        raise ContractError("cells must be unsigned containers of Bits Allocated bits")
    v = a.astype(np.int64) & ((1 << m["bits_stored"]) - 1)             # High Bit = Bits Stored - 1 was checked, so no shift
    return np.where(v >= 1 << (m["bits_stored"] - 1), v - (1 << m["bits_stored"]), v) if m["pixel_representation"] == 1 else v


def samples_from_decoder(values: np.ndarray, m: dict) -> np.ndarray:
    """Values that a library already extracted. They are numbers: no masking, no sign conversion; only the allowed range is checked."""
    _usable(m)
    a = np.asarray(values)
    if a.dtype.kind not in "iu":
        raise ContractError("decoded samples must be integers")
    if m["pixel_representation"] == 1 and a.dtype.kind == "u":
        raise ContractError("signed samples in an unsigned array: these are cells, not decoded samples")
    lo, hi = sample_range(m)
    if a.size and (int(a.min()) < lo or int(a.max()) > hi):
        raise EncodingProblem("D1_decoded_sample_out_of_range", f"allowed {lo} to {hi}")
    return a.astype(np.int64)


def samples_to_hu(samples: np.ndarray, m: dict) -> np.ndarray:
    """The project's exact linear conversion, unchanged. Overflow of the result is refused before it is calculated."""
    _usable(m)
    s, i = float(m["slope"]), float(m["intercept"])
    ends = [float(v) * s + i for v in ((int(samples.min()), int(samples.max())) if samples.size else (0,))]
    whole = s.is_integer() and i.is_integer()
    if not all(map(math.isfinite, ends)) or (whole and not all(-2 ** 31 <= e <= 2 ** 31 - 1 for e in ends)):
        raise EncodingProblem("D2_hu_overflow", "HU does not fit")
    try:
        return stored_to_hu(samples, s, i)
    except InvalidHU as e:
        raise EncodingProblem("D2_hu_overflow", str(e)) from e


def triage(samples: np.ndarray, m: dict, affine, lung, image_check, padding_mask=None) -> dict:
    """Encoding rules of version 2 plus the unchanged image rules of version 1 (image_check = its assess function).
    Outcomes as in version 1: not_triggered, refused, indeterminate, eligible_for_human_qc. Never 'accepted'."""
    codes = encoding_codes(m)
    if any(CODES[c] == REFUSED for c in codes):
        return {"outcome": REFUSED, "codes": codes, "location": None}
    try:
        hu = samples_to_hu(samples, m)
    except EncodingProblem as e:
        return {"outcome": REFUSED, "codes": [*codes, e.code], "location": None}
    rec = {"source": "dicom_header", "modality": "CT", "rescale_type": "HU", "slope": m["slope"], "intercept": m["intercept"], "bits_stored": m["bits_stored"], "pixel_representation": m["pixel_representation"]}
    r = image_check(hu, affine, lung, rec, padding_mask)
    if r["outcome"] == "not_triggered":
        return {**r, "encoding_notes": codes}                          # the existing production rules decide such scans, not this design
    r["codes"] = codes + r["codes"]
    if codes and r["outcome"] != REFUSED:
        r["outcome"] = INDETERMINATE
    return r
