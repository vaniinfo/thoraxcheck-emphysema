"""Average HU per lobe: known values, airway exclusion, agreement with the existing LAA-950 by lobe (E32)."""
import numpy as np
import pytest

from lung_ct.agent.conditions import low_attenuation
from lung_ct.agent.lobe_density import lobe_hu_stats


def _phantom():
    hu = np.full((40, 30, 20), 50.0, np.float32)           # body
    a = np.zeros(hu.shape, bool); a[2:18, 2:28, 2:18] = True  # lobe A
    b = np.zeros(hu.shape, bool); b[20:38, 2:28, 2:18] = True  # lobe B
    hu[a] = -850.0
    hu[b] = -700.0
    hu[25:30, 10:15, 8:12] = -980.0                          # low-density patch in B
    aw = np.zeros(hu.shape, bool); aw[8:11, 12:15, 2:18] = True
    hu[aw] = -1000.0                                         # air inside a bronchus in A
    return hu, {"A": a, "B": b}, aw


def test_whole_lobe_mean_and_median_are_exact():
    hu, lobes, aw = _phantom()
    s = lobe_hu_stats(hu, lobes, aw, 0.001)
    assert s["A"]["whole"]["mean_hu"] == pytest.approx(float(hu[lobes["A"]].mean()), abs=0.05)
    assert s["B"]["whole"]["median_hu"] == -700.0
    assert s["A"]["whole"]["volume_ml"] == pytest.approx(lobes["A"].sum() * 0.001, abs=0.05)


def test_core_excludes_airway_air():
    hu, lobes, aw = _phantom()
    s = lobe_hu_stats(hu, lobes, aw, 0.001)
    assert s["A"]["whole"]["mean_hu"] < -850.0                # bronchial air pulls the whole-lobe mean down
    assert s["A"]["core"]["mean_hu"] == pytest.approx(-850.0) # core: no airway voxels left
    assert s["A"]["core"]["laa950_pct"] == 0.0


def test_core_laa_matches_existing_e32_measure():
    hu, lobes, aw = _phantom()
    s = lobe_hu_stats(hu, lobes, aw, 0.001)
    idx = np.zeros(hu.shape, np.uint8); idx[lobes["A"]] = 1; idx[lobes["B"]] = 2
    ref = low_attenuation(hu, idx > 0, aw, idx, ["A", "B"], 0.001, -950, 10)["per_lobe"]
    assert s["A"]["core"]["laa950_pct"] == ref["A"] and s["B"]["core"]["laa950_pct"] == ref["B"]
    assert s["B"]["core"]["laa950_pct"] > 0


def test_missing_lobe_is_reported_not_dropped():
    hu, lobes, aw = _phantom()
    s = lobe_hu_stats(hu, {**lobes, "C": np.zeros(hu.shape, bool)}, aw, 0.001)
    assert s["C"]["whole"]["voxels"] == 0 and s["C"]["whole"]["mean_hu"] is None
