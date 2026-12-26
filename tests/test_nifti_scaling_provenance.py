"""Synthetic tests: what a NIfTI file records about scaling (docs/parenchyma/86). No patient data."""
import gzip
import sys
from pathlib import Path

import nibabel as nib
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import nifti_scaling_provenance as N  # noqa: E402

from lung_ct.parenchyma.hu import nifti_native_hu  # noqa: E402

RAW = np.array([73, 74, 75, 0, 147, 148, 149, 4095], np.int16).reshape(2, 2, 2)


def write(path, slope, inter):
    h = nib.Nifti1Header()
    h.set_data_shape(RAW.shape)
    h.set_data_dtype(np.int16)
    h["scl_slope"], h["scl_inter"], h["vox_offset"], h["magic"] = slope, inter, 352, b"n+1"
    b = h.binaryblock + b"\0" * 4 + RAW.tobytes("F")
    path.write_bytes(gzip.compress(b) if path.suffix == ".gz" else b)
    return path


@pytest.mark.parametrize("ext", ["nii", "nii.gz"])
@pytest.mark.parametrize("slope,inter,cls,applied", [(1, 0, N.IDENTITY, (1, 0)), (1, -1024, N.NONIDENTITY, (1, -1024)), (2, -1098, N.NONIDENTITY, (2, -1098)), (.5, -1024, N.NONIDENTITY, (.5, -1024)), (.5, -1024.25, N.NONIDENTITY, (.5, -1024.25)),
                                                     (np.nan, np.nan, N.UNKNOWN, (1, 0)), (0, 0, N.UNKNOWN, (1, 0))])
def test_class_and_old_check(tmp_path, ext, slope, inter, cls, applied):
    p = write(tmp_path / f"a.{ext}", slope, inter)
    before = p.read_bytes()
    img = nib.load(p)
    r = N.provenance(img, p)
    assert (r["class"], r["applied"], r["dtype"]) == (cls, applied, "int16") and not img.in_memory
    assert r["old_check"] == (None, None)                                   # always empty after loading: the first audit's check could not fail
    hu = nifti_native_hu(img)                                               # existing conversion, unchanged and correct in every case
    assert np.array_equal(hu, RAW.astype(float) * applied[0] + applied[1]) and np.array_equal(np.asarray(img.dataobj.get_unscaled()), RAW) and p.read_bytes() == before


def test_counts_at_the_line_follow_the_applied_scaling(tmp_path):
    for s, i, lt, le in ((1, -1024, 2, 3), (2, -1246, 5, 6), (.5, -1024, 5, 6), (1, 0, 0, 0)):
        hu = nifti_native_hu(nib.load(write(tmp_path / "c.nii", s, i)))
        assert (int((hu < -950).sum()), int((hu <= -950).sum())) == (lt, le)


def test_image_in_memory_and_disagreement_are_unknown():
    assert N.provenance(nib.Nifti1Image(RAW, np.eye(4)))["class"] == N.UNKNOWN
    assert N.classify((2.0, 0.0), (1.0, 0.0)) == N.classify(None, (1.0, 0.0)) == N.classify((1.0, np.inf), (1.0, 0.0)) == N.UNKNOWN


def test_file_saved_by_nibabel_records_identity(tmp_path):
    nib.save(nib.Nifti1Image(RAW, np.eye(4)), tmp_path / "s.nii.gz")
    assert N.provenance(nib.load(tmp_path / "s.nii.gz"), tmp_path / "s.nii.gz")["class"] == N.IDENTITY
