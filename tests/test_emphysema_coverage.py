"""Model input lung coverage (src/lung_ct/emphysema/coverage.py): synthetic geometry with known answers."""
import sys
from pathlib import Path
import numpy as np
import pytest

from lung_ct.emphysema import coverage as C


def _lobes(shape=(40, 40, 100), z=(10, 60), sp=(2.0, 2.0, 2.0), swap=False):
    """Two blobs per side, RAS affine: patient left = smaller x = low array index 0 (affine x scale -sp means flip)."""
    m = {k: np.zeros(shape, bool) for k in C.LOBES}
    zmid = (z[0] + z[1]) // 2
    lx, rx = (slice(25, 35), slice(5, 15)) if not swap else (slice(5, 15), slice(25, 35))
    # affine has +x scale, so larger index = larger RAS x = patient right; put left lobes at low index unless swapped
    lx, rx = rx, lx
    m["LUL"][lx, 10:30, zmid:z[1]] = True
    m["LLL"][lx, 10:30, z[0]:zmid] = True
    m["RUL"][rx, 10:30, zmid + 5:z[1]] = True
    m["RML"][rx, 10:30, zmid:zmid + 5] = True
    m["RLL"][rx, 10:30, z[0]:zmid] = True
    A = np.diag([sp[0], sp[1], sp[2], 1.0])
    return m, A, sp


def test_identity_window_covers_everything():
    m, A, sp = _lobes()
    cov = C.coverage(m, A, sp, A, (40, 40, 100))
    assert cov["whole"] == 100.0 and all(v == 100.0 for v in cov["lobes"].values())
    assert cov["excluded_ml"] == 0.0


def test_window_cutting_inferior_half():
    m, A, sp = _lobes()
    # window = slices 35..99 of the source (lung z 10..59; inferior lung 10..34 excluded)
    W = A.copy()
    W[2, 3] = 35 * sp[2]
    cov = C.coverage(m, A, sp, W, (40, 40, 65))
    assert cov["inferior_half"] == 0.0 and cov["superior_half"] == 100.0
    assert cov["lobes"]["LUL"] == 100.0 and cov["lobes"]["LLL"] < 50
    assert 40 < cov["whole"] < 60
    f = C.coverage_flag(cov, {"reliable": True}, {"cut_head_foot": False, "cut_in_plane": False})
    assert f["status"] == "partial" and f["band"] == "partial_major" and "part of the lung" in f["limitation"]


def test_flag_adequate_unknown_invalid_and_acquisition():
    m, A, sp = _lobes()
    cov = C.coverage(m, A, sp, A, (40, 40, 100))
    rel = C.mask_reliability(m, A, sp, volume_ml=None)
    acq = C.acquisition_cut(np.any(list(m.values()), axis=0), A)
    assert rel["reliable"], rel
    assert C.coverage_flag(cov, rel, acq)["status"] == "adequate"
    assert C.coverage_flag(None, None, None)["status"] == "unknown"
    assert C.coverage_flag(cov, {"reliable": False, "reasons": ["x"]}, acq)["status"] == "invalid_mask"
    # lung touching the last slice -> incomplete acquisition, not adequate
    m2, A2, sp2 = _lobes(z=(10, 100))
    acq2 = C.acquisition_cut(np.any(list(m2.values()), axis=0), A2)
    assert acq2["cut_head_foot"]
    cov2 = C.coverage(m2, A2, sp2, A2, (40, 40, 100))
    assert C.coverage_flag(cov2, C.mask_reliability(m2, A2, sp2, volume_ml=None), acq2)["status"] == "incomplete_acquisition"


def test_two_stacked_lung_sets_flagged_invalid():
    """case068_a_3 pattern: two chest acquisitions in one volume -> two separate lung sets, implausible extent."""
    shape = (40, 40, 400)
    m = {k: np.zeros(shape, bool) for k in C.LOBES}
    for z0 in (10, 250):
        m["LUL"][5:15, 10:30, z0 + 60:z0 + 130] = True
        m["LLL"][5:15, 10:30, z0:z0 + 60] = True
        m["RUL"][25:35, 10:30, z0 + 70:z0 + 130] = True
        m["RML"][25:35, 10:30, z0 + 60:z0 + 70] = True
        m["RLL"][25:35, 10:30, z0:z0 + 60] = True
    A = np.diag([1.0, 1.0, 1.5, 1.0])
    rel = C.mask_reliability(m, A, (1.0, 1.0, 1.5), volume_ml=None)
    assert not rel["reliable"]
    assert any("separate lung sets" in r for r in rel["reasons"])
    assert any("exceeds" in r for r in rel["reasons"])


def test_swapped_lobes_flagged():
    m, A, sp = _lobes(swap=True)
    rel = C.mask_reliability(m, A, sp, volume_ml=None)
    assert not rel["reliable"] and any("patient's left" in r for r in rel["reasons"])


def test_missing_masks():
    m, A, sp = _lobes()
    empty = {k: None for k in m}
    assert C.mask_reliability(empty, A, sp, volume_ml=None)["reasons"] == ["no lung mask"]
    m["RML"] = None
    rel = C.mask_reliability(m, A, sp, volume_ml=None)
    assert not rel["reliable"] and "RML" in rel["missing_lobes"]


@pytest.mark.parametrize("nz,sz", [(300, 1.0), (100, 5.0), (950, 0.751)])
def test_ctclip_window_matches_index_arithmetic(nz, sz):
    """The CT-CLIP window must reproduce run_ctclip.py's crop: size 240 slices of 1.5 mm centred on the resized array."""
    shape, sp = (512, 512, nz), (0.7, 0.7, sz)
    A = np.diag([sp[0], sp[1], sp[2], 1.0])
    W, wsh = C.ctclip_window(shape, sp, A)
    assert wsh == [480, 480, 240]
    n_new = int(nz * sz / 1.5)
    M = C.index_map(A, W)
    z = np.arange(nz, dtype=float)
    out = M[2, 2] * z + M[2, 3]
    inside = (out >= -0.5) & (out < 239.5)
    if n_new >= 240:
        crop = (n_new - 240) // 2
        o = (z + 0.5) * n_new / nz - 0.5            # resized index of each source slice centre
        expect = (o >= crop - 0.5) & (o < crop + 240 - 0.5)
        assert np.array_equal(inside, expect)
    else:
        assert inside.all()                            # padded: every slice inside


def test_bands_are_descriptive():
    assert C.band(100) == "complete" and C.band(99.5) == "near_complete" and C.band(95) == "partial_minor"
    assert C.band(50) == "partial_major" and C.band(None) == "unknown"


def _real_masks() -> Path:
    """Masks of one development scan (local data; its id comes from the restricted local case-id map)."""
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root / "scripts"))
    from _case_ids import CaseIdsMissing, real
    try:
        return root / "data" / "derived" / real("case068_a_3") / "segmentation" / "total"
    except CaseIdsMissing:
        return root / "local" / "UNSET"


REAL = _real_masks()


@pytest.mark.skipif(not (REAL / "lung_upper_lobe_left.nii.gz").exists(), reason="local data not present")
def test_case068_a_3_regression_two_acquisitions_in_one_volume():
    """EM15: case068_a_3 holds two chest acquisitions (one in reversed slice order). Its lung mask must be screened
    out as unreliable (two lung sets, implausible extent); coverage and densitometry of this scan are not reported as valid."""
    import nibabel as nib
    lob, A = {}, None
    for k, fn in C.LOBES.items():
        img = nib.load(str(REAL / f"{fn}.nii.gz"))
        lob[k] = np.asanyarray(img.dataobj) > 0
        A = img.affine
    rel = C.mask_reliability(lob, A, [float(s) for s in img.header.get_zooms()[:3]])
    assert not rel["reliable"]
    assert len(rel["lung_sets"]) == 2
    assert any("separate lung sets" in r for r in rel["reasons"])


@pytest.mark.parametrize("flip", [(1, 1, 1), (-1, -1, 1), (-1, 1, -1)])
def test_fast_box_path_equals_per_voxel_path(flip):
    rng = np.random.default_rng(0)
    shape = (30, 28, 60)
    m = {k: rng.random(shape) < 0.05 for k in C.LOBES}
    A = np.diag([0.8 * flip[0], 0.8 * flip[1], 1.25 * flip[2], 1.0])
    A[:3, 3] = [10.0, -5.0, 100.0]
    W = np.diag([2.0, 2.0, 2.0, 1.0])
    W[:3, 3] = A[:3, 3] + np.array([-6.0, 3.0, 20.0]) * np.array(flip)
    fast = C.coverage(m, A, (0.8, 0.8, 1.25), W, (9, 8, 15))
    slow = C._coverage_per_voxel(m, A, (0.8, 0.8, 1.25), W, (9, 8, 15))
    for k in ("whole", "left", "right", "superior_half", "inferior_half", "excluded_ml"):
        assert fast[k] == pytest.approx(slow[k], abs=0.02), k
    assert fast["lobes"] == slow["lobes"]


def test_active_pipeline_declares_the_coverage_flag():
    from lung_ct.emphysema import active
    p = active.pipeline()
    f = p["model_input_coverage_flag"]
    assert set(f["statuses"]) == {"adequate", "partial", "unknown", "invalid_mask", "incomplete_acquisition"}
    assert any("not confidence scores" in r for r in f["rules"])
