import nibabel as nib
import numpy as np
import pytest

from lung_ct.qc.laterality import check_lung_laterality


def _mask(x_flip: bool, swap: bool = False):
    """Two blobs; label 1 at patient-left in world space unless swap=True."""
    data = np.zeros((20, 10, 10), dtype=np.uint8)
    lo, hi = (slice(2, 6), slice(14, 18))
    affine = np.diag([-1.0 if x_flip else 1.0, 1.0, 1.0, 1.0])  # LAS vs RAS
    # world x = +index (RAS) or -index (LAS); patient-left = smaller world x
    left_idx, right_idx = (hi, lo) if x_flip else (lo, hi)
    if swap:
        left_idx, right_idx = right_idx, left_idx
    data[left_idx] = 1
    data[right_idx] = 2
    return nib.Nifti1Image(data, affine)


@pytest.mark.parametrize("x_flip", [False, True])
def test_correct_laterality_verified_for_either_storage_order(x_flip):
    assert check_lung_laterality(_mask(x_flip))["verified"]


@pytest.mark.parametrize("x_flip", [False, True])
def test_swapped_labels_detected(x_flip):
    res = check_lung_laterality(_mask(x_flip, swap=True))
    assert not res["verified"]
    assert "NOT on patient left" in res["reason"]


def test_empty_label_reported():
    data = np.zeros((10, 10, 10), dtype=np.uint8)
    data[2:4] = 1
    res = check_lung_laterality(nib.Nifti1Image(data, np.eye(4)))
    assert not res["verified"]
    assert "empty" in res["reason"]


# ---- display laterality over several slices (Phase 4 interim brief §8) ----
from lung_ct.qc.laterality import display_laterality  # noqa: E402

W = 512
GOOD = {"nl": 900, "nr": 1000, "left_mean_col": 380.0, "right_mean_col": 130.0}


def test_standard_chest_all_slices_pass():
    r = display_laterality([{"slice": k, **GOOD} for k in (40, 80, 120)], ["R", "L", "A", "P"], W, {"verified": True})
    assert r["status"] == "pass" and r["slices_with_both_lungs"] == 3


def test_chest_abdomen_middle_slice_below_lungs_is_not_a_failure_when_other_slices_show_lungs():
    s = [{"slice": 442, "nl": 0, "nr": 0, "left_mean_col": 0, "right_mean_col": 0}, {"slice": 700, **GOOD}]
    r = display_laterality(s, ["R", "L", "A", "P"], W, {"verified": True})
    assert r["status"] == "pass" and r["samples"][0]["result"] == "no_lung_on_slice"


def test_only_slices_without_lung_fails_as_no_usable_slice():
    s = [{"slice": 442, "nl": 0, "nr": 0, "left_mean_col": 0, "right_mean_col": 0},
         {"slice": 443, "nl": 126, "nr": 0, "left_mean_col": 389.0, "right_mean_col": 0}]
    r = display_laterality(s, ["R", "L", "A", "P"], W, {"verified": True})
    assert r["status"] == "no_usable_slice" and not r["passed"]


def test_swapped_display_detected_even_if_other_slices_pass():
    bad = {"nl": 900, "nr": 1000, "left_mean_col": 130.0, "right_mean_col": 380.0}
    r = display_laterality([{"slice": 1, **GOOD}, {"slice": 2, **bad}], ["R", "L", "A", "P"], W, {"verified": True})
    assert r["status"] == "display_swapped" and not r["passed"]


def test_rule_not_relaxed_both_lungs_on_one_side_of_centre_fails():
    near = {"nl": 900, "nr": 1000, "left_mean_col": 300.0, "right_mean_col": 270.0}
    assert display_laterality([{"slice": 1, **near}], ["R", "L", "A", "P"], W, {"verified": True})["status"] == "display_swapped"


def test_wrong_orientation_markers():
    r = display_laterality([{"slice": 1, **GOOD}], ["L", "R", "A", "P"], W, {"verified": True})
    assert r["status"] == "orientation_markers_wrong"


@pytest.mark.parametrize("x_flip", [False, True])
def test_swapped_label_files_detected_by_world_coordinates(x_flip):
    fc = check_lung_laterality(_mask(x_flip, swap=True))
    r = display_laterality([{"slice": 1, **GOOD}], ["R", "L", "A", "P"], W, fc)
    assert r["status"] == "label_files_swapped"


def test_missing_lung_masks():
    fc = check_lung_laterality(nib.Nifti1Image(np.zeros((10, 10, 10), np.uint8), np.eye(4)))
    r = display_laterality([], ["R", "L", "A", "P"], W, fc)
    assert r["status"] == "label_files_unusable" and not r["passed"]
    assert display_laterality([], ["R", "L", "A", "P"], W, None)["status"] == "no_usable_slice"
