"""Synthetic-response tests of the physician pilot analysis (scripts/emphysema_pilot_analysis.py).

All responses here are invented. No real reader response is read by these tests (Phase 7 brief section 2)."""
import csv
import io
import json
import os
import stat
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import emphysema_pilot_analysis as A  # noqa: E402
import pilot_response_intake as I  # noqa: E402

FORM = "emphysema_fleischner_v1_1"
STAGE_A = [f"EMR{i:02d}" for i in range(1, 15)]
CFG_PATH = Path(__file__).resolve().parents[1] / "configs" / "emphysema_pilot_analysis_v1.json"


def cfg(**over):
    c = json.loads(CFG_PATH.read_text(encoding="utf-8"))
    c["bootstrap"]["resamples"] = 300  # fast tests
    c.update(over)
    return c


def pack(tmp_path):
    p = tmp_path / "pack"
    p.mkdir()
    pages = [{"reading_id": r, "stage": "A", "form_id": FORM, "page_sha256_before_stamp": "sha" + r} for r in STAGE_A]
    pages += [{"reading_id": r, "stage": "C", "form_id": FORM, "page_sha256_before_stamp": "sha" + r} for r in ("EMC01", "EMC02")]
    (p / "run_manifest.json").write_text(json.dumps({"pages": pages}), encoding="utf-8")
    return p


def present(lobes="RUL|LUL", cle="mild"):
    return {"emphysema_presence": "present", "visibility": "clearly_visible", "cle_grade": cle, "pse_grade": "absent",
            "ple": "absent", "subtype_mix": "one_subtype_only", "dominant_subtype": "centrilobular",
            "distribution_lobes": lobes, "predominance": "upper_lobe_predominant", "extent_pattern": "multifocal",
            "bullae": "absent", "reconstruction_limits": "no", "image_quality": "none", "confidence": "high"}


def absent():
    return {"emphysema_presence": "absent", "cle_grade": "absent", "pse_grade": "absent", "ple": "absent", "bullae": "absent",
            "reconstruction_limits": "no", "image_quality": "none", "confidence": "high"}


def write_csv(tmp_path, reader, rid, fields, form=FORM, save_no=1, minute=0):
    buf = io.StringIO()
    w = csv.writer(buf, quoting=csv.QUOTE_ALL, lineterminator="\r\n")
    w.writerow(I.EXPECTED_HEADER)
    rows = list(fields.items()) + [("__save_no", str(save_no)), ("__changed_after_save_utc", ""),
                                   ("__consistency_warnings", "none"), ("__missing_required", "none")]
    for f, v in rows:
        w.writerow([rid, reader, form, "A", f, v, f"2027-01-05T10:{minute:02d}:00.000Z", "sha" + rid, "build"])
    p = tmp_path / "in" / reader / f"{rid}_save{save_no}_{form}.csv"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(buf.getvalue().encode("utf-8"))
    return p


def archive(tmp_path, answers, form_of=None):
    """answers: {(reader, rid): fields}; archived through the real intake tool."""
    pk, arch = pack(tmp_path), tmp_path / "arch"
    for (reader, rid), fields in answers.items():
        f = write_csv(tmp_path, reader, rid, fields, form=(form_of or {}).get((reader, rid), FORM), minute=STAGE_A.index(rid) * 3)
        I.main(["intake", "--pack", str(pk), "--archive", str(arch), "--reader", reader, "--batch", "B0", str(f)])
    return pk, arch


def analyse(tmp_path, answers, c=None, form_of=None):
    pk, arch = archive(tmp_path, answers, form_of)
    cp = tmp_path / "cfg.json"
    cp.write_text(json.dumps(c or cfg()), encoding="utf-8")
    return A.run(arch, pk, tmp_path / "out", cp)


def both(fn_r1, fn_r2=None):
    fn_r2 = fn_r2 or fn_r1
    ans = {}
    for i, rid in enumerate(STAGE_A):
        ans[("R1", rid)] = fn_r1(i)
        ans[("R2", rid)] = fn_r2(i)
    return ans


def test_perfect_agreement(tmp_path):
    res = analyse(tmp_path, both(lambda i: present() if i % 2 else absent()))["primary"]
    pb = res["presence_binary"]
    assert pb["raw_agreement"] == {"agree": 14, "n": 14, "pct": 100.0}
    assert pb["cohen_kappa"]["estimate"] == pytest.approx(1.0)
    assert res["cle_severity"]["weighted_kappa_quadratic"]["estimate"] == pytest.approx(1.0)


def test_complete_disagreement(tmp_path):
    res = analyse(tmp_path, both(lambda i: present() if i % 2 else absent(), lambda i: absent() if i % 2 else present()))["primary"]
    pb = res["presence_binary"]
    assert pb["raw_agreement"]["agree"] == 0 and pb["raw_agreement"]["pct"] == 0.0
    assert pb["cohen_kappa"]["estimate"] == pytest.approx(-1.0)
    assert pb["crosstab"] == {"present|absent": 7, "absent|present": 7}


def test_single_category_gives_undefined_kappa_not_dropped(tmp_path):
    res = analyse(tmp_path, both(lambda i: absent()))["primary"]
    k = res["presence_binary"]["cohen_kappa"]
    assert k["estimate"] == "undefined"
    assert k["ci95"].startswith("not reported")
    assert k["undefined_replicates"] == k["replicates"] == 300 and k["valid_replicates"] == 0
    assert res["presence_binary"]["raw_agreement"]["pct"] == 100.0
    assert res["presence_binary"]["gwet_ac1"]["estimate"] == pytest.approx(1.0)


def test_undefined_bootstrap_replicates_are_counted(tmp_path):
    res = analyse(tmp_path, both(lambda i: present() if i == 0 else absent()))["primary"]
    k = res["presence_binary"]["cohen_kappa"]
    assert k["estimate"] == pytest.approx(1.0)
    assert k["undefined_replicates"] > 0
    assert k["valid_replicates"] + k["undefined_replicates"] == k["replicates"]
    # most replicates omit the single 'present' cluster -> instability rule withholds the CI
    assert k["ci95"] == "not reported (unstable)"


def test_missing_responses(tmp_path):
    ans = both(lambda i: absent())
    del ans[("R2", "EMR05")]
    out = analyse(tmp_path, ans)
    pb = out["primary"]["presence_binary"]
    assert pb["eligible_readings"] == 13 and pb["excluded"] == {"missing": 1}
    assert {"type": "reading_not_returned", "reader": "R2", "reading_id": "EMR05"} in out["deviations"]
    counts = out["primary"]["indeterminate_and_state_counts"]["R2"]["emphysema_presence"]
    assert counts["missing"] == 1 and counts["value"] == 13


def test_indeterminate_kept_as_category_and_excluded_from_binary(tmp_path):
    def r2(i):
        a = absent()
        if i < 3:
            a["emphysema_presence"] = "indeterminate"
        return a
    res = analyse(tmp_path, both(lambda i: absent(), r2))["primary"]
    assert res["presence_3cat"]["eligible_readings"] == 14
    assert res["presence_3cat"]["crosstab"]["absent|indeterminate"] == 3
    assert res["presence_binary"]["eligible_readings"] == 11 and res["presence_binary"]["excluded"] == {"indeterminate": 3}
    assert res["indeterminate_and_state_counts"]["R2"]["emphysema_presence"]["indeterminate"] == 3


def test_conditional_fields_are_not_applicable_not_absent(tmp_path):
    def r1(i):
        a = absent()
        a["subtype_mix"] = "one_subtype_only"   # stale hidden answer in the file must still count as not applicable
        return a
    res = analyse(tmp_path, both(r1, lambda i: present()))["primary"]
    sm = res["subtype_mix"]
    assert sm["eligible_readings"] == 0 and sm["excluded"] == {"not_applicable": 14}
    assert res["predominance"]["excluded"] == {"not_applicable": 14}
    # subtype presence is always shown on the form, so it is compared on every reading
    assert res["subtype_presence"]["cle_grade"]["eligible_readings"] == 14
    assert res["indeterminate_and_state_counts"]["R1"]["subtype_mix"]["not_applicable"] == 14


def test_condition_parser():
    assert A.condition_true("emphysema_presence=present", {"emphysema_presence": "present"})
    assert A.condition_true("emphysema_presence in (present, indeterminate)", {"emphysema_presence": "indeterminate"})
    assert not A.condition_true("alternatives contains other", {"alternatives": "lung_cysts|none"})
    assert A.condition_true("alternatives contains other", {"alternatives": "lung_cysts|other"})


def test_empty_lobe_sets(tmp_path):
    res = analyse(tmp_path, both(lambda i: present(lobes="uncertain") if i == 0 else present()))["primary"]
    j = res["regional_primary"]["jaccard"]
    assert j["both_no_lobe_readings_undefined"] == 1 and j["defined_readings"] == 13 and j["median"] == 1.0
    assert A.jaccard(set(), {"RUL"}) == 0.0 and A.jaccard(set(), set()) is None


def test_regional_secondary_derives_absent_as_no_lobe(tmp_path):
    res = analyse(tmp_path, both(lambda i: present() if i < 4 else absent()))["primary"]
    assert res["regional_primary"]["eligible_readings"] == 4
    sec = res["regional_secondary_all_readings"]
    assert sec["eligible_readings"] == 14 and sec["jaccard"]["both_no_lobe_readings_undefined"] == 10


def test_clustered_reconstruction_pairs_stay_together():
    c = cfg()
    items = [(c["clusters"].get(r, r), ("P", "P") if r in ("EMR02", "EMR08") else ("X", "X")) for r in STAGE_A]
    seen = []
    def stat(sample):
        seen.append(sum(p == ("P", "P") for p in sample))
        return 0.5
    out = A.cluster_bootstrap(items, stat, c)
    assert out["clusters"] == 13
    assert all(n % 2 == 0 for n in seen) and any(n > 0 for n in seen)


def test_sensitivity_population_has_13_readings(tmp_path):
    out = analyse(tmp_path, both(lambda i: absent()))
    assert out["populations"] == {"primary_readings": 14, "primary_patient_clusters": 13, "sensitivity_readings": 13}
    assert out["sensitivity_one_reconstruction_per_patient"]["presence_binary"]["eligible_readings"] == 13


def test_incompatible_form_version_rejected_and_reported(tmp_path):
    out = analyse(tmp_path, both(lambda i: absent()), form_of={("R1", "EMR03"): "emphysema_fleischner_v1_2"})
    types = [d["type"] for d in out["deviations"]]
    assert "rejected_file" in types
    assert {"type": "reading_not_returned", "reader": "R1", "reading_id": "EMR03"} in out["deviations"]
    assert out["primary"]["presence_binary"]["eligible_readings"] == 13


def test_config_form_mismatch_excludes_all(tmp_path):
    out = analyse(tmp_path, both(lambda i: absent()), c=cfg(form_id="emphysema_fleischner_v1_2"))
    assert sum(d["type"] == "incompatible_form_version" for d in out["deviations"]) == 28
    assert out["primary"]["presence_binary"]["eligible_readings"] == 0


def test_tampered_archive_stops_analysis(tmp_path):
    pk, arch = archive(tmp_path, both(lambda i: absent()))
    p = arch / I.read_ledger(arch)[0]["archived_path"]
    os.chmod(p, stat.S_IREAD | stat.S_IWRITE)
    p.write_bytes(b"x")
    with pytest.raises(RuntimeError):
        A.run(arch, pk, tmp_path / "out", CFG_PATH)


def test_weighted_kappa_partial_credit():
    order = ["absent", "trace", "mild", "moderate", "confluent", "advanced_destructive"]
    pairs = [("mild", "moderate"), ("absent", "absent"), ("confluent", "confluent"), ("trace", "mild")]
    q, l = A.weighted_kappa(pairs, order, "quadratic"), A.weighted_kappa(pairs, order, "linear")
    assert 0 < l < 1 and 0 < q < 1 and q > l
    assert A.weighted_kappa([("mild", "mild")] * 3, order) is None  # single category -> undefined


def test_reading_time_proxy_labelled(tmp_path):
    out = analyse(tmp_path, both(lambda i: absent()))
    rt = out["reading_time_proxy"]
    assert rt["R1"]["intervals"] == 13 and rt["R1"]["median_min"] == pytest.approx(3.0)
    assert "proxy" in rt["note"]
