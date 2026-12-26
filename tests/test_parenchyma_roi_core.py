"""ROI statistics of viewer v1.13 (roiCore in scripts/parenchyma_viewer_assets.py) against numpy, run with Node.js.

The browser-level tests (geometry in 3 views, padding, mouse interaction, integrity of the page numbers) are in
scripts/test_parenchyma_roi.py; this pytest covers the statistic itself, including fractional HU values.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js not installed")


def core_src() -> str:
    import parenchyma_viewer_assets as A
    a = A.JS.index("function roiCore(vals){")
    b = A.JS.index("pv.roiCore = roiCore;")
    return A.JS[a:b]


def run_core(cases):
    js = core_src() + "\nconst cases = JSON.parse(require('fs').readFileSync(0, 'utf8'));\nprocess.stdout.write(JSON.stringify(cases.map(roiCore)));\n"
    out = subprocess.run([NODE, "-e", js], input=json.dumps(cases), capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def ref(v):
    v = np.asarray(v, dtype=float)
    return {"n": v.size, "mean": v.mean(), "median": np.median(v), "min": v.min(), "max": v.max(), "sd": v.std(ddof=1) if v.size > 1 else None,
            "perc15": np.percentile(v, 15), "n_below950": int((v < -950).sum()), "pct_below950": 100 * (v < -950).mean()}


def test_matches_numpy_on_integer_and_fractional_values():
    rng = np.random.default_rng(7)
    cases = [[-950.0], [-951, -949], [-1000.5, -950.0, -949.75], list(range(-1024, -900, 3)),
             np.round(rng.normal(-880, 70, 999), 4).tolist(), (rng.integers(-1024, 200, 5000) * 0.5).tolist(), [12.25] * 9]
    for got, v in zip(run_core(cases), cases):
        exp = ref(v)
        assert got["n"] == exp["n"] and got["n_below950"] == exp["n_below950"]
        for k in ("mean", "median", "min", "max", "perc15", "pct_below950"):
            assert got[k] == pytest.approx(exp[k], rel=1e-12, abs=1e-9), k
        assert (got["sd"] is None) == (exp["sd"] is None)
        if exp["sd"] is not None:
            assert got["sd"] == pytest.approx(exp["sd"], rel=1e-12, abs=1e-9)


def test_strictly_below_minus_950_and_empty():
    got = run_core([[-950, -950, -950.0001, -2000], []])
    assert got[0]["n_below950"] == 2 and got[0]["pct_below950"] == 50
    assert got[1] == {"n": 0}


def test_order_independent():
    v = [5.5, -1000, 3, -960.25, 0, 7]
    a, b = run_core([v, v[::-1]])
    assert a == b
