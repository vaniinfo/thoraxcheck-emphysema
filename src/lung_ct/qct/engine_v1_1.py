"""lung_ct QCT engine 1.1.0 = engine 1.0.0 (frozen, called unchanged) + a new criterion block. Methods A-D, masks, volumes, LAA,
Perc15 and histograms are the 1.0.0 results, field for field. New:
  * both counting rules side by side for every region: strict (< -950) and inclusive (<= -950), counts, percentage and volume;
  * the versioned research criterion (lung_ct.qct.criterion), whole lung only, exact counts, hidden for unsuitable scans.
The 15 % text of engine 1.0.0 is not carried into 1.1.0 results."""
from __future__ import annotations

from lung_ct.qct import criterion as K
from lung_ct.qct import engine as E0

ENGINE_VERSION = "1.1.0"


def both_rules(s: dict, vml: float) -> dict:
    n = s["voxels"]
    return {r: {"n": k, "pct": (100.0 * k / n if n else None), "ml": k * vml}
            for r, k in (("<", s["n_below"]["-950"]), ("<=", s["n_at_or_below_primary"]))}


def measure(hu, affine, lobes: dict, structures: dict, cfg_1_0: dict, criterion: dict, acquisition: dict, provenance: dict | None = None) -> dict:
    """acquisition: kernel_group, slice_spacing_mm (None = from the affine is NOT assumed), contrast, slice_thickness_mm."""
    if cfg_1_0["primary_threshold_hu"] != criterion["voxel_hu"]:
        raise ValueError("criterion and engine use different HU limits")
    cfg = {k: v for k, v in cfg_1_0.items() if k != "research_criterion"}
    res = E0.measure(hu, affine, lobes, structures, cfg, provenance)
    res["engine"] = {**res["engine"], "version": ENGINE_VERSION, "base_engine_version": E0.ENGINE_VERSION,
                     "criterion_id": criterion["id"], "criterion_sha256": K.criterion_sha256(criterion)}
    if res["status"] == "measured":
        suit = K.suitability(criterion, **acquisition)
        res["acquisition_suitability"] = suit
        vml = res["geometry"]["voxel_ml"]
        for md in res["methods"].values():
            if md["status"] != "measured":
                continue
            for r, s in md["regions"].items():
                if "voxels" in s:
                    s["low_attenuation_950"] = both_rules(s, vml)
            w = md["regions"]["lung"]
            if w["status"] == "measured":
                w["research_criterion"] = K.evaluate({"n": w["voxels"], "lt": w["n_below"]["-950"], "le": w["n_at_or_below_primary"]}, criterion, suit)
    res["result_sha256"] = E0.result_sha256(res)
    return res
