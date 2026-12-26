"""Tests of the physician pilot response intake (scripts/pilot_response_intake.py) on synthetic manifests and CSVs."""
import csv
import io
import json
import os
import stat
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import pilot_response_intake as I  # noqa: E402

FORM = "emphysema_fleischner_v1_1"


def make_pack(tmp_path: Path) -> Path:
    pack = tmp_path / "pack"
    pack.mkdir()
    pages = [{"reading_id": f"EMR0{i}", "stage": "A", "form_id": FORM, "page_sha256_before_stamp": f"sha{i}"} for i in (1, 2)]
    pages.append({"reading_id": "EMC01", "stage": "C", "form_id": FORM, "page_sha256_before_stamp": "shaC"})
    (pack / "run_manifest.json").write_text(json.dumps({"pages": pages}), encoding="utf-8")
    return pack


def export(tmp_path: Path, rid="EMR01", stage="A", sha="sha1", form=FORM, save_no=1, name=None, extra=None) -> Path:
    buf = io.StringIO()
    w = csv.writer(buf, quoting=csv.QUOTE_ALL, lineterminator="\r\n")
    w.writerow(I.EXPECTED_HEADER)
    rows = [("emphysema_presence", "present"), ("__save_no", str(save_no)), ("__changed_after_save_utc", ""),
            ("__consistency_warnings", "none"), ("__missing_required", "none")] + (extra or [])
    for f, v in rows:
        w.writerow([rid, "R", form, stage, f, v, "2026-12-22T10:00:00.000Z", sha, "build"])
    p = tmp_path / "in" / (name or f"{rid}_{FORM}_R_save{save_no}.csv")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(buf.getvalue().encode("utf-8"))
    return p


def run(*args):
    return I.main([str(a) for a in args])


def test_accepts_valid_export_and_makes_readonly_copy(tmp_path):
    pack, arch = make_pack(tmp_path), tmp_path / "arch"
    f = export(tmp_path)
    assert run("intake", "--pack", pack, "--archive", arch, "--reader", "R1", "--batch", "B0", f) == 0
    led = I.read_ledger(arch)
    assert len(led) == 1 and led[0]["status"] == "accepted" and led[0]["save_no"] == "1"
    stored = arch / led[0]["archived_path"]
    assert stored.read_bytes() == f.read_bytes()
    assert not os.access(stored, os.W_OK)
    assert led[0]["file_sha256"] == I.sha256_bytes(f.read_bytes())


def test_duplicate_not_stored_twice(tmp_path):
    pack, arch = make_pack(tmp_path), tmp_path / "arch"
    f = export(tmp_path)
    run("intake", "--pack", pack, "--archive", arch, "--reader", "R1", "--batch", "B0", f)
    run("intake", "--pack", pack, "--archive", arch, "--reader", "R1", "--batch", "B0", f)
    assert len(I.read_ledger(arch)) == 1


@pytest.mark.parametrize("kw,reason", [
    ({"sha": "other"}, "page hash"),
    ({"form": "emphysema_fleischner_v1_2"}, "form id"),
    ({"stage": "C"}, "stage"),
    ({"rid": "EMR99", "sha": "x"}, "not in the pilot manifest"),
])
def test_rejected_files_are_preserved_with_reason(tmp_path, kw, reason):
    pack, arch = make_pack(tmp_path), tmp_path / "arch"
    f = export(tmp_path, **kw)
    assert run("intake", "--pack", pack, "--archive", arch, "--reader", "R1", "--batch", "B0", f) == 1
    led = I.read_ledger(arch)
    assert led[0]["status"] == "rejected" and reason in led[0]["reason"]
    assert (arch / led[0]["archived_path"]).read_bytes() == f.read_bytes()
    assert led[0]["archived_path"].startswith("rejected/")


def test_second_save_kept_beside_first_and_never_overwrites(tmp_path):
    pack, arch = make_pack(tmp_path), tmp_path / "arch"
    f1 = export(tmp_path, save_no=1)
    f2 = export(tmp_path, save_no=2, extra=[("comment", "changed after review")])
    run("intake", "--pack", pack, "--archive", arch, "--reader", "R1", "--batch", "B0", f1, f2)
    led = I.read_ledger(arch)
    assert [r["save_no"] for r in led] == ["1", "2"]
    assert all((arch / r["archived_path"]).exists() for r in led)
    st = I.reader_status(led, I.load_manifest(pack))
    assert st["R1"]["readings_with_more_than_one_save"] == ["EMR01"]
    with pytest.raises(FileExistsError):
        I.store_readonly(b"x", arch / led[0]["archived_path"])


def test_same_name_different_content_gets_suffix(tmp_path):
    pack, arch = make_pack(tmp_path), tmp_path / "arch"
    f1 = export(tmp_path, name="same.csv")
    run("intake", "--pack", pack, "--archive", arch, "--reader", "R1", "--batch", "B0", f1)
    f2 = export(tmp_path, name="same.csv", extra=[("comment", "x")])
    run("intake", "--pack", pack, "--archive", arch, "--reader", "R1", "--batch", "B0", f2)
    paths = [r["archived_path"] for r in I.read_ledger(arch)]
    assert len(set(paths)) == 2


def test_stage_c_gate_condition(tmp_path):
    pack, arch = make_pack(tmp_path), tmp_path / "arch"
    run("intake", "--pack", pack, "--archive", arch, "--reader", "R1", "--batch", "B0", export(tmp_path, "EMR01", sha="sha1"))
    st = I.reader_status(I.read_ledger(arch), I.load_manifest(pack))
    assert st["R1"]["stage_A_missing"] == ["EMR02"] and not st["R1"]["stage_C_gate_condition_met"]
    run("intake", "--pack", pack, "--archive", arch, "--reader", "R1", "--batch", "B1", export(tmp_path, "EMR02", sha="sha2"))
    st = I.reader_status(I.read_ledger(arch), I.load_manifest(pack))
    assert st["R1"]["stage_C_gate_condition_met"]


def test_reader_code_must_not_be_a_name(tmp_path):
    pack, arch = make_pack(tmp_path), tmp_path / "arch"
    with pytest.raises(SystemExit):
        run("intake", "--pack", pack, "--archive", arch, "--reader", "Smith", "--batch", "B0", export(tmp_path))


def test_verify_detects_modification(tmp_path):
    pack, arch = make_pack(tmp_path), tmp_path / "arch"
    run("intake", "--pack", pack, "--archive", arch, "--reader", "R1", "--batch", "B0", export(tmp_path))
    assert run("verify", "--archive", arch) == 0
    p = arch / I.read_ledger(arch)[0]["archived_path"]
    os.chmod(p, stat.S_IREAD | stat.S_IWRITE)
    p.write_bytes(b"tampered")
    assert run("verify", "--archive", arch) == 1
