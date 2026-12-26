"""Known-answer test: synthetic DICOM files -> loader -> QCT engine, against counts fixed by construction and an independent reader.

The masks are synthetic blocks without anatomical meaning. This checks numbers, not segmentation and not clinical validity.
"""
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]
import dicom_reference_reader as R  # noqa: E402
import test_dicom_series as T  # noqa: E402
from lung_ct.ingest import dicom_series as S  # noqa: E402
from lung_ct.qct import engine as E  # noqa: E402

COUNTS = {-2000: 10, -1000: 40, -951: 5, -950: 8, -949: 7, -800: 50}          # stored values in the 120 voxels (30 per slice, 4 slices)
CFG = E.load_config(ROOT / "configs/qct_engine_v1.json")


@pytest.fixture
def scan(tmp_path):
    v = np.repeat(list(COUNTS), list(COUNTS.values())).reshape(T.N, T.R, T.C)
    folder = T.series(tmp_path, list(v), extra={"PixelPaddingValue": -2000})
    return folder, S.load(folder)


def measured(d, mask):
    lobes = {x: np.zeros(mask.shape, bool) for x in E.LOBES}
    lobes["RUL"] = mask
    return E.measure(d["hu"], d["affine_ras"], lobes, {}, CFG)["methods"]["A"]["regions"]["lung"]


def test_known_counts_strict_inclusive_and_padding(scan):
    _, d = scan
    vml = float(np.prod(d["report"]["spacing_mm"])) / 1000
    m = measured(d, ~d["padding_mask"])
    assert (m["voxels"], m["n_below"]["-950"], m["n_at_or_below_primary"]) == (110, 45, 53)
    assert m["laa_pct"]["-950"] == round(100 * 45 / 110, 3) and m["laa_le_primary_pct"] == round(100 * 53 / 110, 3)
    assert m["volume_ml"] == round(110 * vml, 2) and m["lav_ml"]["-950"] == round(45 * vml, 2) and m["perc15_hu"] == -1000
    wrong = measured(d, np.ones(d["hu"].shape, bool))                         # leaving padding in adds 10 false low voxels
    assert (wrong["voxels"], wrong["n_below"]["-950"]) == (120, 55)


def test_independent_reader_agrees(scan):
    folder, d = scan
    H = sorted((R.parse(f) for f in Path(folder).glob("*")), key=lambda h: R.ds(h["ImagePositionPatient"])[2])
    st = np.stack([R.stored(h) for h in H]).transpose(2, 1, 0)
    pad = np.stack([R.padding_of(h, R.stored(h)) for h in H]).transpose(2, 1, 0)
    assert np.array_equal(pad, d["padding_mask"]) and np.array_equal(st[~pad], d["hu"][~pad])
    g, m = R.densitometry(st[~pad], float(np.prod(d["report"]["spacing_mm"]))), measured(d, ~pad)
    assert (g["n"], g["lt"], g["le"], g["perc15"]) == (m["voxels"], m["n_below"]["-950"], m["n_at_or_below_primary"], m["perc15_hu"])


def test_reference_percentile_equals_numpy():
    v = np.random.default_rng(1).integers(-1000, -700, 1001)
    assert R.densitometry(v, 1.0)["perc15"] == pytest.approx(np.percentile(v, 15), abs=1e-9)
