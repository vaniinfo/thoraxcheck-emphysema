"""Verify lung label laterality from world coordinates (never from array index)."""
import nibabel as nib
import numpy as np


def label_centroids_ras(mask_img: nib.Nifti1Image, labels=(1, 2)) -> dict:
    """World-space (RAS+, mm) centroid of each label; None if the label is empty."""
    data = np.asanyarray(mask_img.dataobj)
    out = {}
    for lab in labels:
        idx = np.argwhere(data == lab)
        if idx.size == 0:
            out[lab] = None
            continue
        out[lab] = (mask_img.affine @ np.append(idx.mean(axis=0), 1.0))[:3].tolist()
    return out


def check_lung_laterality(mask_img: nib.Nifti1Image, left_label: int = 1,
                          right_label: int = 2) -> dict:
    """Check that `left_label` lies on the patient's left of `right_label`.

    NIfTI world space is RAS+: +x points to the patient's Right, so the left lung
    must have the smaller x centroid.
    """
    c = label_centroids_ras(mask_img, (left_label, right_label))
    cl, cr = c[left_label], c[right_label]
    if cl is None or cr is None:
        missing = [lab for lab, v in c.items() if v is None]
        return {"verified": False, "reason": f"empty label(s): {missing}",
                "centroids_ras_mm": c}
    dx = cr[0] - cl[0]
    ok = dx > 0
    return {
        "verified": bool(ok),
        "reason": (f"right-label centroid is {dx:.1f} mm toward patient right"
                   if ok else
                   f"label {left_label} is NOT on patient left (dx={dx:.1f} mm)"),
        "centroids_ras_mm": c,
    }


def display_laterality(samples: list, edges: list, width: int, file_check: dict | None = None) -> dict:
    """Classify left/right display of lung labels on several axial slices (Phase 4 interim brief §8).

    samples: one dict per sampled slice {"slice": k, "nl": left pixels, "nr": right pixels,
             "left_mean_col": .., "right_mean_col": ..}; columns run from the image's left edge.
    edges:   orientation markers of the axial view, [left edge, right edge, top, bottom]; radiological display
             has 'R' on the image left and 'L' on the image right.
    file_check: optional world-coordinate check of the label FILES (check_lung_laterality-like {"verified": bool, ...}).

    The rule on each slice that shows both lungs is unchanged from the original single-slice test and is not relaxed:
    left mean column > width / 2 > right mean column.
    status, in order of precedence:
      orientation_markers_wrong       markers are not R (image left) / L (image right)
      label_files_swapped             the label files themselves put 'left' lobes on the patient's right (world coordinates)
      display_swapped                 a slice with both lungs shows left-lung labels on the image left
      no_usable_slice                 no sampled slice shows both lungs (invalid or incomplete segmentation)
      pass                            every sampled slice with both lungs passes, and at least one such slice exists
    Slices with no lung or only one lung are reported but neither pass nor fail.
    """
    per = []
    for s in samples:
        if s["nl"] == 0 and s["nr"] == 0:
            per.append({**s, "result": "no_lung_on_slice"})
        elif s["nl"] == 0 or s["nr"] == 0:
            per.append({**s, "result": "one_lung_only"})
        else:
            ok = s["left_mean_col"] > width / 2 > s["right_mean_col"]
            per.append({**s, "result": "pass" if ok else "swapped"})
    both = [p for p in per if p["result"] in ("pass", "swapped")]
    if list(edges[:2]) != ["R", "L"]:
        status = "orientation_markers_wrong"
    elif file_check is not None and not file_check.get("verified", False):
        status = "label_files_swapped" if "NOT on patient left" in str(file_check.get("reason", "")) else "label_files_unusable"
    elif any(p["result"] == "swapped" for p in both):
        status = "display_swapped"
    elif not both:
        status = "no_usable_slice"
    else:
        status = "pass"
    return {"status": status, "passed": status == "pass", "slices_with_both_lungs": len(both), "samples": per,
            "file_check": file_check}
