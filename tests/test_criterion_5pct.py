"""Synthetic tests of scripts/criterion_5pct_analysis.py (no patient data)."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import criterion_5pct_analysis as K  # noqa: E402
from lung_ct.parenchyma import components as C  # noqa: E402

CFG = json.loads(K.CONFIG.read_text(encoding="utf-8"))


def table(rows):
    """rows: (code, lobe index, n, n below, n equal)"""
    t = {f: np.zeros((128, 5), np.int64) for f in ("n", "below950", "below910", "le950")} | {"sum_hu": np.zeros((128, 5))}
    for c, l, n, lt, eq in rows:
        t["n"][c, l] += n
        t["below950"][c, l] += lt
        t["le950"][c, l] += lt + eq
    return t


def test_exactly_on_the_line():
    assert K.meets(5, 100, ">=", 5) and not K.meets(5, 100, ">", 5)
    assert not K.meets(4_999_999, 100_000_000, ">=", 5)            # 4.999999 % would round to 5.000
    assert K.meets(5_000_001, 100_000_000, ">", 5)                 # 5.000001 % would round to 5.000
    with pytest.raises(ValueError):
        K.meets(0, 0, ">", 5)


def test_regions_and_equal_voxels():
    t = table([(0, i, 100 * (i + 1), i, 1) for i in range(5)])
    assert K.region_counts(t, "A", "whole") == {"n": 1500, "lt": 10, "le": 15, "eq": 5}
    assert K.region_counts(t, "A", "upper")["n"] == 100 + 400       # RUL + LUL
    assert K.region_counts(t, "A", "lower")["n"] == 300 + 500       # RLL + LLL, never RML


def test_causes_add_up_and_have_the_right_sign():
    t = table([(0, 0, 1000, 45, 5), (C.BITS["Ar"], 0, 100, 0, 0), (C.BITS["L"], 0, 10, 10, 0), (C.BITS["E"], 0, 50, 1, 0)])
    for f, k in (("below950", "lt"), ("le950", "le")):
        s = K.shapley_groups(t, f)
        a, d = K.region_counts(t, "A", "whole"), K.region_counts(t, "D", "whole")
        assert sum(s.values()) == pytest.approx(100 * d[k] / d["n"] - 100 * a[k] / a["n"], abs=1e-12)
        assert s["vessels"] > 0 > s["airway_lumen"] and s["mediastinal"] == 0


def scan(tab, code="S1"):
    m = {x: {r: {**(c := K.region_counts(tab, x, r)), "laa_lt": 100 * c["lt"] / max(c["n"], 1), "laa_le": 100 * c["le"] / max(c["n"], 1), "lav_lt_ml": c["lt"] * .001,
                 "lav_le_ml": c["le"] * .001, "volume_ml": c["n"] * .001, "perc15": None} for r in K.REGIONS} for x in K.METHODS}
    return {"code": code, "kernel": "soft", "m": m, "shapley": {f: K.shapley_groups(tab, f) for f in ("below950", "le950")}}


def test_crossings_between_methods_and_definitions():
    base = [(0, i, 1000, 0, 0) for i in range(1, 5)]
    # S1: 4.71 % (A), 4.90 % (D). S2: exactly 5 %, reached only when the voxel at -950 is counted
    s1 = scan(table(base + [(0, 0, 1000, 245, 0), (C.BITS["V"], 0, 200, 0, 0)]))
    s2 = scan(table(base + [(0, 0, 1000, 249, 1)]), "S2")
    agg, local = K.analyse([s1, s2], CFG)
    assert agg["criterion"]["K1_source"] == {m: {"meets": 1, "of": 2} for m in "ABCD"}          # only S2 (250 / 5000)
    assert local["S2"]["whole"]["A"]["K1_source"] and not local["S2"]["whole"]["A"]["K2_strict_strict"] and not local["S2"]["whole"]["A"]["K4_inclusive_strict"]
    assert agg["crossing_between_definitions"]["K4_inclusive_strict vs K1_source"]["A"] == 1
    assert agg["near_band"]["A"]["le"] == 2


def test_vessel_removal_can_cross_up():
    t = table([(0, i, 1000, 49, 0) for i in range(5)] + [(C.BITS["Ar"], i, 60, 0, 0) for i in range(5)] )
    t["below950"][0] += 1; t["le950"][0] += 1                         # 50 / 1060 = 4.72 % with A, 50 / 1000 = 5 % with D
    agg, _ = K.analyse([scan(t)], CFG)
    assert agg["crossing_between_methods"]["K1_source"]["D-A"] == {"up": 1, "down": 0}
    assert agg["crossing_between_methods"]["K2_strict_strict"]["D-A"] == {"up": 0, "down": 0}


def test_summary_reports_missing_and_frozen_config_unchanged():
    s = K.summary([1.0, None, 3.0])
    assert (s["n"], s["missing"], s["median"]) == (2, 1, 2.0)
    import hashlib
    assert hashlib.sha256(K.CONFIG.read_bytes()).hexdigest() == K.CONFIG_SHA256
