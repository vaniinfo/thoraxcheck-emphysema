"""Synthetic known-answer tests of the proposed high-HU quality check (configs/high_hu_qc_design_v1.json). No patient data. The check is a design:
the tests also show that no production code uses it and that the existing guards still refuse such scans."""
import json
import re
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np
import pytest

from lung_ct.parenchyma import hu as H
from lung_ct.prospective import high_hu_qc as Q
from lung_ct.qct import engine as E0

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
CFG = E0.load_config(ROOT / "configs/qct_engine_v1.json")
AFF = np.diag([1.0, 1.0, 1.0, 1.0])
ENC16 = {"source": "dicom_header", "modality": "CT", "rescale_type": "HU", "slope": 1, "intercept": -8192, "bits_stored": 16, "pixel_representation": 0}
ENC12X = {**ENC16, "slope": 10, "intercept": -10240, "bits_stored": 12}


def phantom():
    """40^3 body, lung 20 x 20 x 20 = 8000 voxels: 300 at -951, 100 at -950, 50 at -949, rest -850. Known: strict 300, inclusive 400."""
    hu, lung = np.full((40, 40, 40), 40, np.int32), np.zeros((40, 40, 40), bool)
    lung[10:30, 10:30, 10:30] = True
    v = np.full(8000, -850)
    v[:300], v[300:400], v[400:450] = -951, -950, -949
    hu[lung] = v
    hu[:3] = -1000
    return hu, lung


def lobes(lung):
    out = {k: np.zeros(lung.shape, bool) for k in E0.LOBES}
    for i, k in enumerate(E0.LOBES):
        out[k][:, :, 10 + 4 * i:14 + 4 * i] = lung[:, :, 10 + 4 * i:14 + 4 * i]
    return out


def engine(hu, lung):
    return E0.measure(hu, AFF, lobes(lung), {k: np.zeros(lung.shape, bool) for k in E0.STRUCTURES}, CFG)


def exact(hu, lung):
    v = hu[lung]
    return {"n": int(v.size), "lt": int((v < -950).sum()), "le": int((v <= -950).sum()), "laa_le": Fraction(100 * int((v <= -950).sum()), int(v.size)), "ml": v.size / 1000, "lav_le_ml": int((v <= -950).sum()) / 1000}


KNOWN = {"n": 8000, "lt": 300, "le": 400, "laa_le": Fraction(5), "ml": 8.0, "lav_le_ml": 0.4}


def test_normal_scan_is_not_triggered():
    hu, lung = phantom()
    assert Q.assess(hu, AFF, lung, ENC16)["outcome"] == Q.NOT_TRIGGERED and exact(hu, lung) == KNOWN
    hu[35, 35, 35] = 4095
    assert Q.assess(hu, AFF, lung, None)["outcome"] == Q.NOT_TRIGGERED


@pytest.mark.parametrize("value", [4096, 12000, 57342])
def test_documented_high_value_outside_changes_no_count_and_needs_a_person(value):
    hu, lung = phantom()
    base = engine(hu, lung)["methods"]["A"]["regions"]["lung"]
    stored = (hu + 8192).astype(np.uint16)
    stored[36, 36, 36] = value + 8192
    keep = stored.copy()
    got = Q.decode(stored, ENC16)
    r = Q.assess(got, AFF, lung, ENC16)
    assert r["outcome"] == Q.HUMAN_QC and not r["codes"] and r["needs"] and r["location"]["high"] == 1
    assert np.array_equal(stored, keep) and got[36, 36, 36] == value                       # nothing clipped, source unchanged
    assert exact(got, lung) == KNOWN and (base["voxels"], base["n_below"]["-950"], base["n_at_or_below_primary"]) == (8000, 300, 400)
    assert engine(got, lung)["status"] == "failed"                                         # the production limit still refuses it
    with pytest.raises(H.InvalidHU):
        H.check_hu(got)


def test_outside_high_value_does_not_exclude_an_artifact():
    """A dark streak through the lung changes LAA from 5 % to 28.625 % (110 of its 2000 voxels were not -850), but the sorting result is the same. Human review stays necessary."""
    hu, lung = phantom()
    hu[36, 36, 36] = 12000
    streak = hu.copy()
    z = streak[10:30, 10:30, 25:30]
    z[z == -850] = -960
    a, b = Q.assess(hu, AFF, lung, ENC16), Q.assess(streak, AFF, lung, ENC16)
    assert a["outcome"] == b["outcome"] == Q.HUMAN_QC and exact(hu, lung)["laa_le"] == 5 and exact(streak, lung)["laa_le"] == Fraction(100 * (400 + 2000 - 110), 8000)


@pytest.mark.parametrize("pos,code,inside,band", [((20, 20, 20), "L1_high_in_lung", 1, 0), ((30, 20, 20), "L2_high_at_lung_boundary", 0, 1), ((34, 20, 20), "L2_high_at_lung_boundary", 0, 1), ((35, 20, 20), None, 0, 0)])
def test_position_inside_boundary_outside(pos, code, inside, band):
    hu, lung = phantom()
    hu[pos] = 9000                                                                        # last lung voxel x = 29; 34 is 5 mm away, 35 is 6 mm
    r = Q.assess(hu, AFF, lung, ENC16)
    assert (r["location"]["inside"], r["location"]["within_mm"]["5"]) == (inside, band)
    assert r["codes"] == ([code] if code else []) and r["outcome"] == (Q.INDETERMINATE if code else Q.HUMAN_QC)


def test_band_uses_mm_not_voxels():
    hu, lung = phantom()
    hu[20, 20, 32] = 9000                                                                 # 3 voxels beyond the lung
    assert Q.assess(hu, np.diag([1, 1, 1.0, 1]), lung, ENC16)["codes"] == ["L2_high_at_lung_boundary"]
    assert Q.assess(hu, np.diag([1, 1, 2.5, 1]), lung, ENC16)["codes"] == []


def test_high_values_spread_through_the_lung():
    hu, lung = phantom()
    p = np.argwhere(lung)[::40]
    hu[tuple(p.T)] = 5000
    r = Q.assess(hu, AFF, lung, ENC16)
    assert r["location"]["inside"] == 200 and r["outcome"] == Q.INDETERMINATE and "L1_high_in_lung" in r["codes"]


@pytest.mark.parametrize("enc,dtype", [(ENC16, np.uint16), ({**ENC16, "intercept": 0, "pixel_representation": 1}, np.int16), ({**ENC16, "intercept": 0, "pixel_representation": 1}, np.uint16)])
def test_signed_and_unsigned_storage_decode_exactly(enc, dtype):
    want = np.array([-951, -950, -949, 0, 4095, 4096, 30000], np.int64)
    s = want - enc["intercept"]
    s = (s & 0xFFFF).astype(np.uint16) if dtype == np.uint16 else s.astype(np.int16)
    got = Q.decode(s, enc)
    assert got.tolist() == want.tolist() and ((got < -950).sum(), (got <= -950).sum()) == (1, 2)


def test_fractional_scaling_around_the_line():
    e = {**ENC16, "slope": 0.5, "intercept": -1024.25}
    got = Q.decode(np.array([148, 149, 150], np.uint16), e)
    assert got.tolist() == [-950.25, -949.75, -949.25] and (got <= -950).sum() == 1
    e = {**ENC16, "slope": 0.5, "intercept": -1024}
    got = Q.decode(np.array([147, 148, 149], np.uint16), e)
    assert got.tolist() == [-950.5, -950.0, -949.5] and ((got < -950).sum(), (got <= -950).sum()) == (1, 2)


def test_coarse_wide_scale_cannot_hold_minus_951():
    """Slope 10 (documented older wide scale): only every tenth HU exists, so counts at the line depend on rounding by the scanner."""
    got = Q.decode(np.array([928, 929, 930], np.uint16), ENC12X)
    assert got.tolist() == [-960, -950, -940] and Q.documented_range(ENC12X) == (-10240, 30710) and Q.documented_range(ENC16) == (-8192, 57343)


@pytest.mark.parametrize("change,code", [({"slope": 0}, "S2"), ({"slope": None}, "S2"), ({"slope": np.nan}, "S2"), ({"intercept": np.inf}, "S2"), ({"rescale_type": "US"}, "S2"), ({"modality_lut_sequence": True}, "S2"),
                                         ({"other_records": [(1, -1024)]}, "S3"), ({"bits_stored": None}, "S3"), ({"pixel_representation": None}, "S3"), ({"bits_stored": 12}, "S4"), ({"slope": 1e6}, "S4")])
def test_invalid_or_ambiguous_scaling_is_refused(change, code):
    with pytest.raises(Q.ScalingProblem) as e:
        Q.decode(np.array([0, 60000], np.uint16), {**ENC16, **change})
    assert e.value.code.startswith(code) and Q.CODES[e.value.code] == Q.REFUSED


def test_existing_conversion_masks_extra_bits_and_the_design_refuses_them():
    s = np.array([4096 + 74], np.uint16)                                                   # 13 bits used, 12 documented
    assert H.stored_to_hu(s, 1, -1024, 12, 0).tolist() == [-950]                           # current behaviour, documented in 81
    with pytest.raises(Q.ScalingProblem):
        Q.decode(s, {**ENC16, "intercept": -1024, "bits_stored": 12})


def test_16_bit_file_cannot_hold_the_newer_wide_range():
    """Values above 32767 wrap to at most -8193 when written as int16; the lower bound still refuses them. Never relax it."""
    w = np.arange(32768, 57344).astype(np.int64).astype(np.int16)
    assert w.max() == -8193
    hu, lung = phantom()
    hu[36, 36, 36] = w[0]
    assert Q.assess(hu, AFF, lung, ENC16)["codes"][0] == "P1_below_lower_bound"
    with pytest.raises(H.InvalidHU):
        H.check_hu(hu)


def case(**k):
    hu, lung = phantom()
    hu[36, 36, 36] = 12000
    a = {"hu": hu, "affine": AFF, "lung": lung, "enc": ENC16, "padding_mask": None}
    a.update({x: (f(hu, lung) if callable(f) else f) for x, f in k.items()})
    return Q.assess(**a)


def put(sel, v, dtype=None):
    def f(hu, lung):
        h = hu.astype(dtype) if dtype else hu.copy()
        h[sel] = v
        return h
    return f


@pytest.mark.parametrize("k,code,outcome", [
    ({"hu": put((0, 0, 0), np.nan, float)}, "S1_non_finite", Q.REFUSED), ({"hu": put((0, 0, 0), np.inf, float)}, "S1_non_finite", Q.REFUSED),
    ({"hu": put((36, 36, 35), 60000)}, "S5_outside_documented_range", Q.REFUSED), ({"hu": put((36, 36, 35), 57343)}, "E2_at_storage_limit", Q.INDETERMINATE),
    ({"hu": put((0, 0, 0), -3000)}, "P1_below_lower_bound", Q.REFUSED), ({"hu": put(np.s_[:3], -2000)}, "P2_suspected_unnamed_padding", Q.REFUSED),
    ({"padding_mask": lambda h, lung: lung & (h == -850)}, "P3_named_padding_in_lung", Q.REFUSED),
    ({"affine": np.array([[1, .2, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1.0]])}, "G1_geometry_or_mask_invalid", Q.REFUSED), ({"affine": np.diag([1, 1, 0, 1.0])}, "G1_geometry_or_mask_invalid", Q.REFUSED),
    ({"lung": np.ones((5, 5, 5), bool)}, "G1_geometry_or_mask_invalid", Q.REFUSED),
    ({"enc": None}, "E1_encoding_not_source_confirmed", Q.INDETERMINATE), ({"enc": {**ENC16, "source": "metadata_table"}}, "E1_encoding_not_source_confirmed", Q.INDETERMINATE),
    ({"enc": {**ENC16, "bits_stored": None}}, "E1_encoding_not_source_confirmed", Q.INDETERMINATE), ({"lung": None}, "L3_no_lung_mask", Q.INDETERMINATE)])
def test_each_defect_has_its_code(k, code, outcome):
    r = case(**k)
    assert r["codes"] == [code] and r["outcome"] == outcome


def test_named_padding_is_kept_apart_and_combinations_take_the_worst():
    hu, lung = phantom()
    hu[36, 36, 36], hu[:3] = 12000, -8192
    pad = np.zeros(hu.shape, bool)
    pad[:3] = True
    assert Q.assess(hu, AFF, lung, ENC16, pad)["outcome"] == Q.HUMAN_QC and (hu[:3] == -8192).all()
    r = Q.assess(hu, AFF, lung, None)                                                      # same voxels, not named
    assert r["outcome"] == Q.REFUSED and set(r["codes"]) == {"P1_below_lower_bound", "P2_suspected_unnamed_padding", "E1_encoding_not_source_confirmed"}
    hu[20, 20, 20] = 7000
    assert Q.assess(hu, AFF, lung, None, pad)["codes"] == ["E1_encoding_not_source_confirmed", "L1_high_in_lung"]


def test_config_matches_code_and_is_never_used_in_production():
    c = json.loads((ROOT / "configs/high_hu_qc_design_v1.json").read_text(encoding="utf-8"))
    assert c["limits"] == Q.LIMITS and {r[0]: r[1] for r in c["decision_table"][:-1]} == Q.CODES
    allowed = {"src/lung_ct/prospective/high_hu_qc.py", "scripts/high_hu_audit.py"}
    users = {p.relative_to(ROOT).as_posix() for d in ("src", "scripts") for p in (ROOT / d).rglob("*.py") if re.search(r"high_hu_qc|lung_ct\.prospective", p.read_text(encoding="utf-8", errors="ignore"))}
    assert users == allowed
    assert (H.HU_MIN_PLAUSIBLE, H.HU_MAX_PLAUSIBLE) == (-2048, 4095) and (CFG["hu_range"]["min"], CFG["hu_range"]["max"]) == (-2048, 4095)


def test_audit_classes():
    import high_hu_audit as A
    assert A.concentration_class([90, 10]) == "one main cluster" and A.concentration_class([50, 50]) == "few clusters" and A.concentration_class([1] * 11) == "many clusters"
    assert [A.position_class({"inside": i, "within_mm": {"5": b}}) for i, b in ((1, 1), (0, 2), (0, 0))] == ["inside", "boundary", "outside"]
    assert (A.number("[-8192.0]"), A.number(""), A.number(None), A.provenance(1.0, -1024.0, "HU"), A.provenance(None, 0.0, "")) == (-8192.0, None, None, "partial", "unknown")
