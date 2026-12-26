"""Synthetic DICOM tests for src/lung_ct/ingest/dicom_series.py (no real or institutional data)."""
from pathlib import Path

import numpy as np
import pytest

pydicom = pytest.importorskip("pydicom")
from pydicom.dataset import Dataset, FileMetaDataset  # noqa: E402
from pydicom.uid import ExplicitVRLittleEndian, generate_uid  # noqa: E402

from lung_ct.ingest import dicom_series as S  # noqa: E402
from lung_ct.parenchyma.hu import UnsupportedGeometry  # noqa: E402

R, C, N = 6, 5, 4
SERIES = generate_uid()
FOR = generate_uid()


def slice_ds(k, z, pix, series=SERIES, signed=True, slope=1.0, inter=0.0, bits=16, iop=(1, 0, 0, 0, 1, 0), ps=(0.8, 0.7),
             inst=None, extra=None, ts=ExplicitVRLittleEndian, sop=None, pos=None):
    ds = Dataset()
    ds.file_meta = FileMetaDataset()
    ds.file_meta.TransferSyntaxUID = ts
    ds.file_meta.MediaStorageSOPClassUID = S.CT_IMAGE_STORAGE
    ds.file_meta.MediaStorageSOPInstanceUID = sop or generate_uid()
    ds.SOPClassUID = S.CT_IMAGE_STORAGE
    ds.SOPInstanceUID = ds.file_meta.MediaStorageSOPInstanceUID
    ds.Modality = "CT"
    ds.SeriesInstanceUID = series
    ds.FrameOfReferenceUID = FOR
    ds.InstanceNumber = k + 1 if inst is None else inst
    ds.ImageType = ["ORIGINAL", "PRIMARY", "AXIAL"]
    ds.ImagePositionPatient = list(pos) if pos is not None else [-100.0, -120.0, float(z)]
    ds.ImageOrientationPatient = list(iop)
    ds.PixelSpacing = list(ps)
    ds.SliceThickness = 1.0
    ds.ConvolutionKernel = "B30f"
    ds.Manufacturer = "SYNTHETIC"
    ds.Rows, ds.Columns = R, C
    ds.SamplesPerPixel = 1
    ds.PhotometricInterpretation = "MONOCHROME2"
    ds.BitsAllocated, ds.BitsStored, ds.HighBit = 16, bits, bits - 1
    ds.PixelRepresentation = 1 if signed else 0
    ds.RescaleSlope, ds.RescaleIntercept = slope, inter
    a = np.asarray(pix, np.int16 if signed else np.uint16)
    ds.PixelData = a.tobytes()
    for k2, v in (extra or {}).items():
        setattr(ds, k2, v)
    return ds


def write(dir_, dss):
    dir_.mkdir(parents=True, exist_ok=True)
    for i, d in enumerate(dss):
        d.save_as(str(dir_ / f"f{i:03d}.dcm"), enforce_file_format=True)
    return dir_


def series(tmp, values=None, zs=(0.0, 1.5, 3.0, 4.5), **kw):
    v = values if values is not None else [np.full((R, C), -1000 + 10 * k) for k in range(len(zs))]
    return write(tmp, [slice_ds(k, z, v[k], **kw) for k, z in enumerate(zs)])


def test_signed_int16_exact(tmp_path):
    v = [np.arange(R * C).reshape(R, C) - 1000 + k for k in range(N)]
    out = S.load(series(tmp_path, v))
    assert out["hu"].dtype == np.int32 and out["hu"].shape == (C, R, N)
    assert np.array_equal(out["hu"][:, :, 2], v[2].T)
    assert out["report"]["pixel_representation"] == "signed"


def test_unsigned_with_intercept(tmp_path):
    v = [np.full((R, C), 24 + k) for k in range(N)]
    out = S.load(series(tmp_path, v, signed=False, inter=-1024.0))
    assert out["hu"][0, 0, 0] == -1000 and out["hu"][0, 0, 3] == -997


def test_fractional_slope_intercept_float(tmp_path):
    v = [np.full((R, C), 100) for _ in range(N)]
    out = S.load(series(tmp_path, v, slope=0.5, inter=-1000.25))
    assert out["hu"].dtype == np.float64 and out["hu"][0, 0, 0] == pytest.approx(-950.25)


def test_bits_stored_12_signed(tmp_path):
    raw = np.full((R, C), 0x0F00, np.int16)      # 12-bit two's complement 0xF00 = -256
    out = S.load(series(tmp_path, [raw] * N, bits=12))
    assert out["hu"][0, 0, 0] == -256


def test_pixel_padding_air_and_keep(tmp_path):
    v = [np.full((R, C), -900) for _ in range(N)]
    for a in v:
        a[0, :] = -2000
    out = S.load(series(tmp_path, v, extra={"PixelPaddingValue": -2000}))
    assert out["report"]["padding"]["voxels"] == N * C and out["hu"].min() == -1024
    keep = S.load(tmp_path, padding="keep")
    assert keep["hu"].min() == -2000 and keep["padding_mask"].sum() == N * C


def test_untagged_padding_reported_not_changed(tmp_path):
    v = [np.full((R, C), -900) for _ in range(N)]
    for a in v:
        a[:2, :] = -3024
    out = S.load(series(tmp_path, v))
    assert out["report"]["padding"]["suspected_untagged_padding"] is True and out["hu"].min() == -3024


def test_order_by_position_not_instance_or_filename(tmp_path):
    zs = (4.5, 0.0, 3.0, 1.5)
    v = [np.full((R, C), int(z * 10)) for z in zs]
    write(tmp_path, [slice_ds(k, z, v[k], inst=10 - k) for k, z in enumerate(zs)])
    out = S.load(tmp_path)
    assert [int(out["hu"][0, 0, k]) for k in range(N)] == [0, 15, 30, 45]
    assert "not monotonic" in out["report"]["instance_number_order"]


def test_ras_affine_from_lps(tmp_path):
    out = S.load(series(tmp_path))
    A = out["affine_ras"]
    assert np.allclose(np.diag(A)[:3], [-0.7, -0.8, 1.5]) and np.allclose(A[:3, 3], [100.0, 120.0, 0.0])


def test_identical_duplicate_dropped(tmp_path):
    uid = generate_uid()
    d = [slice_ds(k, z, np.full((R, C), -900)) for k, z in enumerate((0.0, 1.5, 3.0))]
    d.append(slice_ds(1, 1.5, np.full((R, C), -900), sop=d[1].SOPInstanceUID))
    out = S.load(write(tmp_path, d))
    assert out["report"]["duplicates_dropped"] == 1 and out["hu"].shape[2] == 3
    assert uid


def test_conflicting_duplicate_refused(tmp_path):
    d = [slice_ds(k, z, np.full((R, C), -900)) for k, z in enumerate((0.0, 1.5, 3.0))]
    d.append(slice_ds(1, 1.5, np.full((R, C), -500)))
    with pytest.raises(UnsupportedGeometry, match="same slice position"):
        S.load(write(tmp_path, d))


def test_missing_slice_refused(tmp_path):
    with pytest.raises(UnsupportedGeometry, match="missing slice"):
        S.load(series(tmp_path, zs=(0.0, 1.5, 3.0, 6.0, 7.5)))


def test_irregular_spacing_refused(tmp_path):
    with pytest.raises(UnsupportedGeometry, match="irregular"):
        S.load(series(tmp_path, zs=(0.0, 1.5, 3.2, 4.5, 6.0)))


def test_inconsistent_geometry_refused(tmp_path):
    d = [slice_ds(k, z, np.full((R, C), -900)) for k, z in enumerate((0.0, 1.5, 3.0))]
    d[2] = slice_ds(2, 3.0, np.full((R, C), -900), ps=(0.9, 0.7))
    with pytest.raises(UnsupportedGeometry, match="Pixel Spacing"):
        S.load(write(tmp_path, d))


def test_oblique_and_gantry_tilt_refused(tmp_path):
    c, s = np.cos(0.3), np.sin(0.3)
    with pytest.raises(UnsupportedGeometry, match="oblique"):
        S.load(series(tmp_path / "a", iop=(c, s, 0, -s, c, 0)))
    d = [slice_ds(k, 0, np.full((R, C), -900), pos=(-100.0, -120.0 + 0.6 * k, 1.5 * k)) for k in range(4)]
    with pytest.raises(UnsupportedGeometry):
        S.load(write(tmp_path / "b", d))


def test_multiple_reconstructions_ambiguous_then_select(tmp_path):
    s2 = generate_uid()
    d = [slice_ds(k, z, np.full((R, C), -900)) for k, z in enumerate((0.0, 1.5, 3.0))]
    d += [slice_ds(k, z, np.full((R, C), -880), series=s2, extra={"ConvolutionKernel": "B70f"}) for k, z in enumerate((0.0, 1.5, 3.0))]
    write(tmp_path, d)
    with pytest.raises(S.AmbiguousSeries, match="2 CT image series"):
        S.load(tmp_path)
    out = S.load(tmp_path, series_uid=s2)
    assert out["hu"][0, 0, 0] == -880 and out["report"]["acquisition"]["ConvolutionKernel"] == "B70f"


@pytest.mark.parametrize("change,match", [
    ({"PhotometricInterpretation": "MONOCHROME1"}, "MONOCHROME2"),
    ({"RescaleType": "US"}, "not HU"),
    ({"LossyImageCompression": "01"}, "lossy"),
    ({"NumberOfFrames": 3}, "multi-frame"),
])
def test_unsupported_formats(tmp_path, change, match):
    with pytest.raises(S.UnsupportedSeries, match=match):
        S.load(series(tmp_path, extra=change))


def test_non_ct_localizer_and_non_dicom_skipped(tmp_path):
    d = [slice_ds(k, z, np.full((R, C), -900)) for k, z in enumerate((0.0, 1.5, 3.0))]
    loc = slice_ds(9, 0.0, np.full((R, C), 0), series=generate_uid(), extra={"ImageType": ["ORIGINAL", "PRIMARY", "LOCALIZER"]})
    mr = slice_ds(8, 0.0, np.full((R, C), 0), series=generate_uid(), extra={"Modality": "MR"})
    write(tmp_path, d + [loc, mr])
    (tmp_path / "notes.txt").write_text("not dicom", encoding="utf-8")
    out = S.load(tmp_path)
    reasons = " ".join(x["reason"] for x in out["skipped_files"])
    assert "localizer" in reasons and "modality MR" in reasons and "not readable" in reasons


def test_undecodable_compressed_refused(tmp_path):
    from pydicom.uid import JPEG2000Lossless
    d = [slice_ds(k, z, np.full((R, C), -900)) for k, z in enumerate((0.0, 1.5, 3.0))]
    for x in d:
        x.file_meta.TransferSyntaxUID = JPEG2000Lossless
        x.PixelData = pydicom.encaps.encapsulate([b"\x00\x01garbage"])
    with pytest.raises(S.UnsupportedSeries, match="could not be decoded"):
        S.load(write(tmp_path, d))


def test_extended_hu_kept_and_reported(tmp_path):
    v = [np.full((R, C), -900) for _ in range(N)]
    v[1][2, 2] = 12000
    out = S.load(series(tmp_path, v))
    assert out["hu"].max() == 12000 and out["report"]["voxels_above_3071"] == 1


def test_padding_range_limit(tmp_path):
    v = [np.full((R, C), -900) for _ in range(N)]
    for a in v:
        a[0, :] = -3000
        a[1, :] = -2500
        a[2, :] = -1100           # below -1024 but outside the padding range: kept as measured
    out = S.load(series(tmp_path, v, extra={"PixelPaddingValue": -3000, "PixelPaddingRangeLimit": -2000}))
    assert out["report"]["padding"]["voxels"] == 2 * C * N
    assert out["hu"].min() == -1100 and out["report"]["hu_min_non_padding"] == -1100


def test_no_identifiers_in_report(tmp_path):
    out = S.load(series(tmp_path, extra={"PatientName": "Test^Person", "PatientID": "X123", "InstitutionName": "Somewhere"}))
    txt = str(out["report"])
    assert "Test^Person" not in txt and "X123" not in txt and "Somewhere" not in txt and SERIES not in txt


def test_lung_coverage():
    m = np.zeros((5, 5, 6), bool)
    m[1:4, 1:4, 1:5] = True
    assert S.lung_coverage(m)["complete"] is True
    m[2, 2, 5] = True
    r = S.lung_coverage(m)
    assert r["complete"] is False and r["lung_on_last_slice"] is True
    assert S.lung_coverage(np.zeros((3, 3, 3)))["complete"] is False


@pytest.mark.parametrize("itype", [
    ["DERIVED", "SECONDARY", "AXIAL", "CT_SOM5 MIP"], ["DERIVED", "SECONDARY", "AXIAL", "CT_SOM5 MIN IP"],
    ["DERIVED", "SECONDARY", "REFORMATTED", "AVERAGE"], ["DERIVED", "SECONDARY", "REFORMATTED", "MIP"],
    ["DERIVED", "PRIMARY", "MPR"], ["DERIVED", "SECONDARY", "MINIP"], ["DERIVED", "SECONDARY", "PROJECTION IMAGE"],
])
def test_projection_series_refused_with_reason(tmp_path, itype):
    series(tmp_path, extra={"ImageType": itype})
    assert S.candidates(tmp_path)["series"][0]["problems"]            # listed with the reason, not hidden
    with pytest.raises(S.UnsupportedSeries, match="projection or reformatted"):
        S.load(tmp_path)


def test_one_projection_file_in_a_series_is_enough_to_refuse(tmp_path):
    dss = [slice_ds(k, z, np.full((R, C), -900)) for k, z in enumerate((0.0, 1.5, 3.0, 4.5))]
    dss[2].ImageType = ["DERIVED", "SECONDARY", "AXIAL", "MIP"]
    with pytest.raises(S.UnsupportedSeries, match="projection"):
        S.load(write(tmp_path, dss))


def test_original_next_to_mip_is_not_auto_selected(tmp_path):
    mip = generate_uid()
    dss = [slice_ds(k, z, np.full((R, C), -900)) for k, z in enumerate((0.0, 1.5, 3.0))]
    dss += [slice_ds(k, z, np.full((R, C), -500), series=mip, extra={"ImageType": ["DERIVED", "SECONDARY", "MIP"]}) for k, z in enumerate((0.0, 1.5, 3.0))]
    write(tmp_path, dss)
    with pytest.raises(S.AmbiguousSeries, match="projection"):
        S.load(tmp_path)
    assert S.load(tmp_path, series_uid=SERIES)["hu"].max() == -900


def test_ordinary_image_types_still_load_and_derived_is_reported(tmp_path):
    out = S.load(series(tmp_path / "a", extra={"ImageType": ["ORIGINAL", "PRIMARY", "AXIAL", "CT_SOM5 SPI"]}))
    assert out["report"]["warnings"] == []
    out = S.load(series(tmp_path / "b", extra={"ImageType": ["DERIVED", "PRIMARY", "AXIAL"], "SeriesDescription": "Lung MIP 10mm"}))
    assert len(out["report"]["warnings"]) == 2                        # reported, not refused
    assert S.projection_words("MIPSET SPIRAL") == []


def padded(tags):
    """Four slices with row 0 = -2000 (stored); tags = Pixel Padding Value per file, None = tag absent."""
    out = []
    for k, t in enumerate(tags):
        a = np.full((R, C), -900)
        a[0, :] = -2000
        out.append(slice_ds(k, 1.5 * k, a, extra={} if t is None else {"PixelPaddingValue": t}))
    return out


@pytest.mark.parametrize("tags", [[None, -2000, -2000, -2000], [-2000, None, None, -2000], [None, None, None, -2000]])
def test_padding_tag_missing_in_some_files(tmp_path, tags):
    out = S.load(write(tmp_path, padded(tags)))
    p = out["report"]["padding"]
    assert p["voxels"] == N * C and out["hu"].min() == -1024 and p["files_without_tag"] == tags.count(None)
    assert any("lack the Pixel Padding tag" in w for w in out["report"]["warnings"])


def test_padding_values_that_differ(tmp_path):
    dss = padded([-2000, -2000, -3000, -3000])
    for d in dss[2:]:
        a = np.full((R, C), -900, np.int16)
        a[0, :] = -3000
        a[1, :] = -2000                                               # not padding in this file: kept as stored
        d.PixelData = a.tobytes()
    out = S.load(write(tmp_path / "own", dss))
    assert out["report"]["padding"]["voxels"] == N * C and out["hu"].min() == -2000
    with pytest.raises(S.InvalidHU, match="cannot be identified safely"):
        S.load(write(tmp_path / "mixed", padded([-2000, -3000, None, -2000])))


def test_padding_tag_that_names_the_wrong_value(tmp_path):
    """As in public GE series: the tag says 32767, the corners are stored as -2000 (-3024 HU). Reported, never changed."""
    v = [np.full((R, C), 100) for _ in range(N)]
    for a in v:
        a[:2, :] = -2000
    rep = S.load(series(tmp_path, v, inter=-1024.0, extra={"PixelPaddingValue": 32767}))["report"]
    assert rep["padding"]["voxels"] == 0 and rep["padding"]["suspected_untagged_padding"] is True and rep["hu_min_non_padding"] == -3024
    assert any("suspected untagged padding" in w for w in rep["warnings"])


def test_padding_value_that_real_air_can_have(tmp_path):
    """Unsigned files padded with 0 = -1024 HU: real air at -1024 HU is flagged too, so the report must say so."""
    v = [np.full((R, C), 1000) for _ in range(N)]
    for a in v:
        a[0, :] = 0
    rep = S.load(series(tmp_path, v, signed=False, inter=-1024.0, extra={"PixelPaddingValue": 0}))["report"]
    assert rep["padding"]["voxels"] == N * C and any("real air" in w for w in rep["warnings"])
