"""Phantom size check on synthetic objects of known volume: blurred spheres in air, with and without an attached vessel."""
from pathlib import Path

import numpy as np
import pytest
from scipy import ndimage

SP = (0.703125, 0.703125, 1.25)


@pytest.fixture
def S(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parent.parent / "scripts"))
    import phantom_size_check
    return phantom_size_check


def scene(r, hu_in, vessel):
    n = (90, 90, 50)
    c = (44.3, 45.1, 25.2)
    f = 3                                                    # finer grid, then averaged: partial volume as in a scanner
    g = np.meshgrid(*[((np.arange(k * f) + 0.5) / f - 0.5 - q) * s for k, q, s in zip(n, c, SP)], indexing="ij")
    m = sum(x ** 2 for x in g) <= r * r
    if vessel:
        m |= (g[1] ** 2 + g[2] ** 2 <= 1.2 ** 2) & (g[0] > 0)
    v = np.where(m, float(hu_in), -1000.0).reshape(n[0], f, n[1], f, n[2], f).mean(axis=(1, 3, 5))
    return ndimage.gaussian_filter(v, [0.5 / s for s in SP]), c


@pytest.mark.parametrize("r,hu_in,tol", [(10.0, 100, 5), (10.0, -630, 5), (5.2, 100, 12), (5.2, -630, 12)])
@pytest.mark.parametrize("vessel", [False, True])
def test_known_sphere(S, r, hu_in, tol, vessel):
    v, c = scene(r, hu_in, vessel)
    m = S.lesion(v, c, SP, 10.0 if r > 8 else 5.0)
    err = 100 * (m["voxels"] * np.prod(SP) / (4 / 3 * np.pi * r ** 3) - 1)
    assert m["found"] and abs(err) < tol, err


def test_missing_object_is_reported(S):
    assert S.lesion(np.full((60, 60, 40), -1000.0), (30, 30, 20), SP, 10.0)["found"] is False


def test_wrong_slice_spacing_is_visible(S):
    v, c = scene(10.0, 100, False)
    m = S.lesion(v, c, SP, 10.0)
    assert m["voxels"] * SP[0] * SP[1] * 1.0 / (4 / 3 * np.pi * 1000) < 0.85      # 1.0 mm instead of 1.25 mm


def test_direction_rule(S):
    v = np.full((60, 60, 40), -1000.0)
    v[25:36, 25:36, 5:12] = 50
    assert S.choose_direction(v, [[1, "l", 30, 30, 9, 1]], SP)["used"] == "from_first"
    assert S.choose_direction(v, [[1, "l", 30, 30, 32, 1]], SP)["used"] == "from_last"
