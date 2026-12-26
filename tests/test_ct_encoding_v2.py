"""Synthetic tests of the encoding rules, version 2 (configs/ct_encoding_design_v2.json). No patient data; not a production rule."""
import ast
import io
import json
from pathlib import Path

import numpy as np
import pytest

from lung_ct.parenchyma import hu as H
from lung_ct.prospective import ct_encoding_v2 as V
from lung_ct.prospective import high_hu_qc as V1

ROOT = Path(__file__).resolve().parent.parent
AFF = np.eye(4)
META = {"source": "dicom_header", "sop_class": V.CT_IMAGE, "samples_per_pixel": 1, "photometric": "MONOCHROME2", "bits_allocated": 16, "bits_stored": 12, "high_bit": 11, "pixel_representation": 0,
        "slope": 1, "intercept": -1024, "rescale_type": "HU", "image_type": ["ORIGINAL", "PRIMARY", "AXIAL"], "multi_energy": None}
SIGNED = {**META, "pixel_representation": 1, "intercept": 0}
WIDE = {**META, "bits_stored": 16, "high_bit": 15, "intercept": -8192}
UNUSED = {"zero": 0x0000, "ones": 0xF000, "mixed": 0x5000, "one bit": 0x1000}


def cells(samples, unused):
    return ((np.asarray(samples, np.int64) & 0xFFF) | unused).astype(np.uint16)


@pytest.mark.parametrize("unused", UNUSED.values(), ids=UNUSED)
@pytest.mark.parametrize("m,samples,want", [(META, [73, 74, 75, 0, 4095], [-951, -950, -949, -1024, 3071]), (SIGNED, [-951, -950, -949, -2048, 2047, -1, 0], [-951, -950, -949, -2048, 2047, -1, 0])])
def test_unused_bits_never_change_or_block_a_sample(m, samples, want, unused):
    c = cells(samples, unused)
    keep = c.copy()
    s = V.samples_from_cells(c, m)
    hu = V.samples_to_hu(s, m)
    assert s.tolist() == samples and hu.tolist() == want and np.array_equal(c, keep) and V.encoding_codes(m) == []
    assert H.stored_to_hu(c, m["slope"], m["intercept"], 12, m["pixel_representation"]).tolist() == want          # the existing decoder was right
    assert ((hu[:3] < -950).sum(), (hu[:3] <= -950).sum()) == (1, 2)                           # -951, -950, -949


def test_sign_extension_is_only_one_possible_pattern():
    c = np.array([-951, -950, 5], np.int16).view(np.uint16)                                   # upper four bits repeat the sign
    assert V.samples_from_cells(c, SIGNED).tolist() == V.samples_from_cells(c & 0x0FFF, SIGNED).tolist() == [-951, -950, 5]


def test_version_1_refused_these_valid_samples():
    """Records the corrected error; version 1 itself is unchanged."""
    c = cells([74], 0x1000)
    with pytest.raises(V1.ScalingProblem) as e:
        V1.decode(c, {"slope": 1, "intercept": -1024, "bits_stored": 12, "pixel_representation": 0, "rescale_type": "HU"})
    assert e.value.code == "S4_bits_overflow" and V.samples_to_hu(V.samples_from_cells(c, META), META).tolist() == [-950]


def test_cells_and_decoded_samples_are_different_inputs():
    with pytest.raises(V.ContractError):
        V.samples_from_cells(np.array([-1], np.int16), SIGNED)
    with pytest.raises(V.ContractError):
        V.samples_from_decoder(np.array([0xFFFF], np.uint16), SIGNED)
    with pytest.raises(V.ContractError):
        V.samples_from_decoder(np.array([1.0]), META)
    assert V.samples_from_decoder(np.array([-2048, 2047], np.int16), SIGNED).tolist() == [-2048, 2047]
    assert V.samples_from_decoder(np.array([0, 4095], np.uint16), META).tolist() == [0, 4095]


@pytest.mark.parametrize("m,values", [(META, [4096]), (META, [-1]), (SIGNED, [2048]), (SIGNED, [-2049])])
def test_decoded_sample_outside_bits_stored_is_refused_not_masked(m, values):
    with pytest.raises(V.EncodingProblem) as e:
        V.samples_from_decoder(np.array(values, np.int32), m)
    assert e.value.code == "D1_decoded_sample_out_of_range"


@pytest.mark.parametrize("pr", [0, 1])
@pytest.mark.parametrize("unused", UNUSED.values(), ids=UNUSED)
def test_pydicom_output_is_already_decoded(pr, unused):
    from pydicom import dcmread, dcmwrite
    from pydicom.dataset import Dataset, FileMetaDataset
    from pydicom.uid import ExplicitVRLittleEndian
    want = [73, 74, 4095, 0] if pr == 0 else [-951, -950, 2047, -2048]
    d = Dataset()
    d.file_meta = FileMetaDataset()
    d.file_meta.TransferSyntaxUID = ExplicitVRLittleEndian
    d.SOPClassUID = d.file_meta.MediaStorageSOPClassUID = V.CT_IMAGE
    d.SOPInstanceUID = d.file_meta.MediaStorageSOPInstanceUID = "1.2.3"
    d.Rows = d.Columns = 2
    d.SamplesPerPixel, d.PhotometricInterpretation, d.BitsAllocated, d.BitsStored, d.HighBit, d.PixelRepresentation = 1, "MONOCHROME2", 16, 12, 11, pr
    d.PixelData = cells(want, unused).astype("<u2").tobytes()
    b = io.BytesIO()
    dcmwrite(b, d, enforce_file_format=True)
    b.seek(0)
    r = dcmread(b)
    m = META if pr == 0 else SIGNED
    assert V.samples_from_decoder(r.pixel_array, m).ravel().tolist() == want
    assert V.samples_from_cells(np.frombuffer(r.PixelData, "<u2"), m).tolist() == want


@pytest.mark.parametrize("change,code", [
    ({"bits_stored": None}, "M1"), ({"high_bit": None}, "M1"), ({"pixel_representation": 2}, "M1"), ({"pixel_representation": True}, "M1"), ({"bits_stored": 17, "high_bit": 16}, "M1"), ({"high_bit": 15}, "M1"), ({"high_bit": 10}, "M1"), ({"bits_stored": 0, "high_bit": -1}, "M1"),
    ({"bits_stored": "12"}, "M1"), ({"bits_allocated": 32}, "M2"), ({"bits_allocated": 8, "bits_stored": 8, "high_bit": 7}, "M2"), ({"bits_stored": 10, "high_bit": 9}, "M2"), ({"sop_class": "1.2.840.10008.5.1.4.1.1.2.1"}, "M2"), ({"samples_per_pixel": 3}, "M2"),
    ({"photometric": "RGB"}, "M2"), ({"modality_lut_sequence": True}, "M2"), ({"float_pixel_data": True}, "M2"), ({"image_type": ["ORIGINAL", "PRIMARY", "LOCALIZER"]}, "M2"),
    ({"slope": 0}, "S2"), ({"slope": None}, "S2"), ({"slope": np.nan}, "S2"), ({"slope": "x"}, "S2"), ({"intercept": np.inf}, "S2"), ({"other_records": [(1, 0)]}, "S3"), ({"rescale_type": "US"}, "U2"), ({"rescale_type": "HU_MOD"}, "U2")])
def test_malformed_unsupported_and_other_units_are_refused(change, code):
    m = {**META, **change}
    c = V.encoding_codes(m)
    assert len(c) == 1 and c[0].startswith(code) and V.CODES[c[0]] == V.REFUSED
    with pytest.raises(V.EncodingProblem):
        V.samples_from_cells(np.zeros(2, np.uint16), m)


@pytest.mark.parametrize("change,state", [
    ({}, "recorded"), ({"rescale_type": None}, "implied"), ({"rescale_type": None, "multi_energy": "NO"}, "implied"), ({"rescale_type": None, "image_type": ["DERIVED", "PRIMARY", "AXIAL"]}, "uncertain"),
    ({"image_type": ["DERIVED", "SECONDARY", "MPR"]}, "recorded"), ({"rescale_type": None, "image_type": None}, "uncertain"), ({"rescale_type": None, "image_type": ["ORIGINAL", "PRIMARY"]}, "uncertain"),
    ({"rescale_type": None, "multi_energy": "YES"}, "uncertain"), ({"multi_energy": "YES"}, "uncertain"), ({"rescale_type": "ED"}, "not_hu")])
def test_unit_is_inferred_only_where_the_standard_says_so(change, state):
    m = {**META, **change}
    assert V.unit_state(m) == state and ("U1_unit_uncertain" in V.encoding_codes(m)) == (state == "uncertain")


def test_rescale_known_answers_and_overflow():
    s = np.array([147, 148, 149], np.int64)
    hu = V.samples_to_hu(s, {**META, "slope": 0.5})
    assert hu.tolist() == [-950.5, -950.0, -949.5] and ((hu < -950).sum(), (hu <= -950).sum()) == (1, 2)
    assert V.samples_to_hu(s, {**META, "slope": 0.5, "intercept": -1024.25}).tolist() == [-950.75, -950.25, -949.75]
    assert V.samples_to_hu(s, {**META, "slope": 2, "intercept": -1246}).tolist() == [-952, -950, -948]
    for sl in (1e8, 1e300, 1.5e308):
        with pytest.raises(V.EncodingProblem) as e:
            V.samples_to_hu(np.array([4095], np.int64), {**META, "slope": sl})
        assert e.value.code == "D2_hu_overflow"


def phantom(high=None, at=(36, 36, 36)):
    """8000 lung voxels: 300 at -951, 100 at -950, 50 at -949, rest -850."""
    hu, lung = np.full((40, 40, 40), 40, np.int64), np.zeros((40, 40, 40), bool)
    lung[10:30, 10:30, 10:30] = True
    v = np.full(8000, -850)
    v[:300], v[300:400], v[400:450] = -951, -950, -949
    hu[lung] = v
    if high is not None:
        hu[at] = high
    return hu, lung


def run(hu, lung, m=WIDE, pad=None):
    return V.triage(hu - int(m["intercept"]), m, AFF, lung, V1.assess, pad)


def test_triage_keeps_counts_and_never_accepts():
    hu, lung = phantom(12000)
    got = V.samples_to_hu(V.samples_from_cells((hu + 8192).astype(np.uint16), WIDE), WIDE)
    assert np.array_equal(got, hu) and ((got[lung] < -950).sum(), (got[lung] <= -950).sum(), lung.sum()) == (300, 400, 8000)
    assert run(hu, lung)["outcome"] == V1.HUMAN_QC and run(phantom()[0], lung)["outcome"] == V1.NOT_TRIGGERED
    with pytest.raises(H.InvalidHU):
        H.check_hu(got)                                                                       # the production limit still refuses it


@pytest.mark.parametrize("m,code,outcome", [({**WIDE, "source": "metadata_table"}, "E1_not_from_source_header", "indeterminate"), ({**WIDE, "rescale_type": None, "image_type": None}, "U1_unit_uncertain", "indeterminate"),
                                            ({**WIDE, "high_bit": 11}, "M1_metadata_malformed", "refused"), ({**WIDE, "rescale_type": None}, None, "eligible_for_human_qc")])
def test_triage_uses_the_encoding_rules(m, code, outcome):
    r = run(*phantom(12000), m)
    assert r["outcome"] == outcome and r["codes"] == ([code] if code else [])


def test_existing_image_rules_still_apply():
    hu, lung = phantom(12000)
    low = hu.copy()
    low[:3] = -8192
    pad = np.zeros(hu.shape, bool)
    pad[:3] = True
    assert set(run(low, lung)["codes"]) == {"P1_below_lower_bound", "P2_suspected_unnamed_padding"} and run(low, lung, pad=pad)["outcome"] == V1.HUMAN_QC
    assert run(phantom(12000, (20, 20, 20))[0], lung)["codes"] == ["L1_high_in_lung"] and run(phantom(57343)[0], lung)["codes"] == ["E2_at_storage_limit"]
    f = hu.astype(float)
    f[0, 0, 0] = np.nan
    assert V1.assess(f, AFF, lung, None)["codes"] == ["S1_non_finite"]
    assert V.triage(np.full((4, 4, 4), 65535, np.int64), {**WIDE, "slope": 1e6}, AFF, np.ones((4, 4, 4), bool), V1.assess)["codes"] == ["D2_hu_overflow"]


def test_config_matches_and_no_production_code_imports_a_design():
    c = json.loads((ROOT / "configs/ct_encoding_design_v2.json").read_text(encoding="utf-8"))
    assert {r[0]: r[1] for r in c["codes"]} == V.CODES
    users = set()
    for p in [*(ROOT / "src").rglob("*.py"), *(ROOT / "scripts").rglob("*.py")]:
        for n in ast.walk(ast.parse(p.read_text(encoding="utf-8-sig"))):
            names = [x.name for x in n.names] + [getattr(n, "module", None) or ""] if isinstance(n, (ast.Import, ast.ImportFrom)) else []
            if any("prospective" in x or "ct_encoding_v2" in x for x in names):
                users.add(p.relative_to(ROOT).as_posix())
    assert users == {"scripts/high_hu_audit.py"}                                               # the closed audit of version 1
