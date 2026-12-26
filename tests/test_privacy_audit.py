"""The privacy audit must find dataset identifiers however they are written. Identifiers are assembled at run time, so this
file itself contains none; the numbers used are arbitrary and stand for no particular patient."""
import base64
import gzip
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import privacy_audit as P  # noqa: E402
import _case_ids as C  # noqa: E402

V, T, N = "val" + "id", "tr" + "ain", str(120 + 3)
SCAN = f"{V}_{N}_a_1"
SUF = "_b" + "_2"


@pytest.mark.parametrize("text", [
    SCAN, f"{V}_{N}", f"{T}_{N}{45}{SUF}", SCAN.upper(), f"{V}{N}a1", f"{V}{N}", f"{V}-{N}-a-1", f"{V}.{N}.a.1", f"{V}%5F{N}%5Fa%5F1", f"{V}\\_{N}\\_a\\_1",
    f"runs/EM15_{V}{N}a3_check/x", f"QD2_segcheck_cand_{SCAN}_20261224", f"viewer_{V}_{N}_v4", f"min_gap_{V}_{N}", f"orientation_check_{V}_{N}.json",
    f"header\\n{SCAN},x", f"{N}_a_2 and others", f"| {N}_a | native |", f"{V} {N} a 1", f"{V}/{N}/a/1", f"({V}_{N})", f"x={V}_{N};", f"{SCAN}.nii.gz"])
def test_identifiers_are_found_in_every_spelling(text):
    assert P.find_ids(text), "missed"


@pytest.mark.parametrize("text", [
    f"{V}_90001_a_1", f"{T}_90002", f"{T} 20,000 / {V} 1,304 patients", "is_valid = 1", "no_valid_output", "invalid_json", f"dataset/{V}_fixed", "case012_a_2",
    "f'{cid}_valid1_laa950_2.nii.gz'", "constraint_12", "PQ-05", "v1_15", "20261225_203656", "sha256 5f6237cafe7a", "retrain 3 times"])
def test_ordinary_text_and_synthetic_ids_pass(text):
    assert P.find_ids(text) == []


def test_bare_numbers_of_known_scans_need_the_local_map():
    rx = P.known_regex({N, "456"})
    for text in (f"Exceptions: case {N} and", f"Report-positive pairs: {N}, 456, 7.", f"P1_qc_verified_em{N}sharp", f"on scan {N} it describes"):
        assert P.find_ids(text, rx) and not P.find_ids(text)
    for text in (f"{N} mL", f"window {N}.5", f"n = {N} scans", f"line {N}"):
        assert P.find_ids(text, rx) == []


@pytest.mark.parametrize("name", ["a.csv", "a.json", "a.yaml", "a.yml", "a.toml", "a.py", "a.md", "a.html", "a.txt"])
def test_every_text_type_is_scanned_and_output_is_redacted(tmp_path, name):
    (tmp_path / name).write_text(f"first line\nkey: prefix{'_'}{SCAN}_suffix\n", encoding="utf-8")
    hit = [x for x in P.audit([name], tmp_path) if "scan identifiers" in x["check"]]
    assert hit and hit[0]["level"] == "ERROR" and hit[0]["lines"] == [2]
    assert N not in json.dumps(hit)


def test_file_and_folder_names_are_scanned_and_withheld(tmp_path):
    for rel in (f"15_case_{V}_{N}.md", f"runs_{V}{N}a3_check/notes.md"):
        p = tmp_path / rel
        p.parent.mkdir(exist_ok=True)
        p.write_text("nothing here", encoding="utf-8")
        got = P.audit([rel], tmp_path)
        assert any(x["check"] == "scan identifier in file or folder name" for x in got)
        assert N not in json.dumps(got)


def test_encoded_payloads_and_encoded_identifiers(tmp_path):
    (tmp_path / "img.json").write_text(json.dumps({"d": base64.b64encode(gzip.compress(bytes(range(256)))).decode()}), encoding="utf-8")
    (tmp_path / "id.json").write_text(json.dumps({"d": base64.b64encode(f"the scan is {SCAN} and nothing else".encode()).decode()}), encoding="utf-8")
    (tmp_path / "hex.txt").write_text(f"the scan is {SCAN}".encode().hex(), encoding="utf-8")
    checks = {f: {x["check"] for x in P.audit([f], tmp_path)} for f in ("img.json", "id.json", "hex.txt")}
    assert "encoded image / archive payload" in checks["img.json"]
    assert "scan identifiers in encoded text" in checks["id.json"] and "scan identifiers in encoded text" in checks["hex.txt"]


def test_utf16_and_unknown_types(tmp_path):
    (tmp_path / "a.csv").write_text(f"id\n{SCAN}\n", encoding="utf-16")
    (tmp_path / "a.xyz").write_bytes(b"\x00\x01")
    assert any("scan identifiers" in x["check"] for x in P.audit(["a.csv"], tmp_path))
    assert any("not scanned" in x["check"] and x["level"] == "ERROR" for x in P.audit(["a.xyz"], tmp_path))


def test_case_labels_resolve_only_with_the_map(tmp_path, monkeypatch):
    monkeypatch.setenv("THORAXCHECK_CASE_IDS", str(tmp_path / "none.json"))
    assert C.real({"a": ["no label", 3]}) == {"a": ["no label", 3]}
    with pytest.raises(C.CaseIdsMissing, match="project lead"):
        C.real("case001_a_1")
    f = tmp_path / "map.json"
    f.write_text(json.dumps({"cases": {"case001": f"{V}_90001"}}), encoding="utf-8")
    monkeypatch.setenv("THORAXCHECK_CASE_IDS", str(f))
    assert C.real("x/case001_a_1.nii.gz") == f"x/{V}_90001_a_1.nii.gz" and C.real("EM15_case001a3_check") == f"EM15_{V}90001a3_check"
    assert C.real("emcaseN001sharp") == "em90001sharp" and C.real({"case001": Path("case001_a_2")}) == {f"{V}_90001": Path(f"{V}_90001_a_2")}
    with pytest.raises(C.CaseIdsMissing):
        C.real("case777")
