"""lung_ct QCT engine 1.2.0 = engine 1.0.0 (frozen, called unchanged) + both counting rules (as 1.1.0) + the acquisition check and
criterion of lung_ct.qct.criterion_v2. Methods A-D, masks, volumes, LAA, Perc15 and histograms are the 1.0.0 results, field for field."""
from __future__ import annotations

from lung_ct.qct import criterion_v2 as K
from lung_ct.qct import engine as E0
from lung_ct.qct.engine_v1_1 import both_rules

ENGINE_VERSION = "1.2.0"


def measure(hu, affine, lobes: dict, structures: dict, cfg_1_0: dict, criterion: dict, acquisition: dict, known_failures=(), provenance: dict | None = None,
            anatomical_review: str = "not reviewed by a person") -> dict:
    """acquisition: {item: [criterion_v2.entry, ...]}. Grid spacing along the head-foot axis and valid geometry are added from the image."""
    if cfg_1_0["primary_threshold_hu"] != criterion["voxel_hu"]:
        raise ValueError("criterion and engine use different HU limits")
    res = E0.measure(hu, affine, lobes, structures, {k: v for k, v in cfg_1_0.items() if k != "research_criterion"}, provenance)
    res["engine"] = {**res["engine"], "version": ENGINE_VERSION, "base_engine_version": E0.ENGINE_VERSION, "criterion_id": criterion["id"],
                     "criterion_sha256": K.criterion_sha256(criterion)}
    if res["status"] == "measured":
        g = res["geometry"]
        ax = next(i for i, x in enumerate(g["orientation"]) if x in "SI")
        acq = {k: list(v) for k, v in acquisition.items()}
        acq.setdefault("slice_spacing_mm", []).append(K.entry(g["spacing_mm"][ax], "stored image grid"))
        acq.setdefault("geometry_valid", []).append(K.entry(True, "engine geometry check"))
        res["acquisition_check"] = check = K.assess(criterion, acq, known_failures, anatomical_review)
        for md in res["methods"].values():
            if md["status"] != "measured":
                continue
            for s in md["regions"].values():
                if "voxels" in s:
                    s["low_attenuation_950"] = both_rules(s, g["voxel_ml"])
            w = md["regions"]["lung"]
            if "voxels" in w:
                w["research_criterion"] = K.evaluate({"n": w["voxels"], "lt": w["n_below"]["-950"], "le": w["n_at_or_below_primary"]}, criterion, check)
    res["result_sha256"] = E0.result_sha256(res)
    return res
