"""Runs INSIDE 3D Slicer (started by scripts/software_comparison.py). Imports no project code and no nibabel.
Reads CT and masks with Slicer, then measures with Segment Statistics, a VTK histogram (1 HU bins) and the unmodified CIP Python source."""
import json
import os
import sys
import traceback
import types
from pathlib import Path

import numpy as np
import slicer
import vtk

RUN, TOOLS = Path(os.environ["SC_RUN"]), Path(os.environ["SC_TOOLS"])
CIP = TOOLS / "src/ChestImagingPlatform"


def load_cip():
    """CIP's own files, without its package-wide imports (they need unrelated libraries)."""
    import xml.etree.ElementTree as et
    sys.path.append(str(TOOLS / "cip_deps"))
    import pandas as pd
    if not hasattr(pd.DataFrame, "append"):                                          # removed from pandas; CIP adds one row at a time with it
        pd.DataFrame.append = lambda self, row, ignore_index=True: pd.DataFrame([*self.to_dict("records"), row], columns=self.columns)
    for name in ("cip_python", "cip_python.common", "cip_python.utils", "cip_python.phenotypes", "cip_python.input_output"):
        m = types.ModuleType(name)
        m.__path__ = [str(CIP / name.replace(".", "/"))]
        sys.modules[name] = m
    # the enumerations CIP normally generates at build time from the same XML file
    root, st = et.parse(CIP / "Resources/ChestConventions.xml").getroot(), types.ModuleType("cip_python.common.chest_conventions_static")
    base = (CIP / "cip_python/common/chest_conventions_static.py.template").read_text(encoding="utf-8")
    exec(base[:base.index("class ", base.index("class Enum") + 5)], st.__dict__)
    for cls, path in (("ChestRegion", "ChestRegions/ChestRegion"), ("ChestType", "ChestTypes/ChestType"), ("ImageFeature", "ImageFeatures/ImageFeature"), ("Plane", "Planes/Plane")):
        setattr(st, cls, type(cls, (st.Enum,), {(e.find("Code").text): int(e.find("Id").text) for e in root.findall(path)}))
    sys.modules[st.__name__] = st
    import csv
    plain = csv.reader                                                                # CIP opens its colour table as bytes (Python 2); display colours only, no measurement uses them
    csv.reader = lambda f, *a, **k: plain((x.decode("utf-8") if isinstance(x, bytes) else x for x in f), *a, **k)
    try:
        from cip_python.common import chest_conventions as cc
    finally:
        csv.reader = plain
    sys.modules["cip_python.common"].ChestConventions = cc.ChestConventions
    from cip_python.utils import region_type_parser as rp
    sys.modules["cip_python.utils"].RegionTypeParser = rp.RegionTypeParser
    from cip_python.phenotypes import phenotypes as ph
    sys.modules["cip_python.phenotypes"].Phenotypes = ph.Phenotypes
    sys.modules["cip_python.input_output"].ImageReaderWriter = None                   # only its command line uses it
    from cip_python.phenotypes import parenchyma_phenotypes as pp
    return pp.ParenchymaPhenotypes, int(st.ChestRegion.elems_as_dictionary(False)["WHOLELUNG"])


def vtk_histogram(ct, lab):
    a = vtk.vtkImageToImageStencil()
    a.SetInputData(lab.GetImageData())
    a.ThresholdByUpper(1)
    h = vtk.vtkImageAccumulate()
    h.SetInputData(ct.GetImageData())
    a.Update()
    h.SetStencilData(a.GetOutput())
    h.SetComponentOrigin(-3100, 0, 0)
    h.SetComponentSpacing(1, 1, 1)
    h.SetComponentExtent(0, 7200, 0, 0, 0, 0)
    h.Update()
    from vtk.util.numpy_support import vtk_to_numpy
    c = vtk_to_numpy(h.GetOutput().GetPointData().GetScalars()).astype(np.int64)
    at = lambda hu: int(hu) + 3100  # noqa: E731
    return {"n": int(h.GetVoxelCount()), "binned": int(c.sum()), "lt": int(c[:at(-950)].sum()), "le": int(c[:at(-950) + 1].sum()), "hist": [int(c[at(x):at(x + 10)].sum()) for x in range(-1100, 200, 10)]}


def case(c, Pheno, region):
    from SegmentStatistics import SegmentStatisticsLogic
    slicer.mrmlScene.Clear(0)
    ct = slicer.util.loadVolume(c["ct"], {"name": "ct", "show": False})
    m4 = vtk.vtkMatrix4x4()
    ct.GetIJKToRASMatrix(m4)
    A = slicer.util.arrayFromVTKMatrix(m4)
    dims, sp, hu = ct.GetImageData().GetDimensions(), ct.GetSpacing(), slicer.util.arrayFromVolume(ct)
    out = {"dtype": str(hu.dtype), "dims": dims, "spacing": sp, "corners": [(A @ [i, j, k, 1])[:3].tolist() for i in (0, dims[0] - 1) for j in (0, dims[1] - 1) for k in (0, dims[2] - 1)], "methods": {}}
    if not np.array_equal(hu, np.rint(hu)):
        raise RuntimeError("HU are not whole numbers in Slicer")
    whole = hu.astype(np.int16)
    for m, p in c["masks"].items():
        lab = slicer.util.loadLabelVolume(p, {"name": m, "show": False})
        b = vtk.vtkMatrix4x4()
        lab.GetIJKToRASMatrix(b)
        if np.abs(slicer.util.arrayFromVTKMatrix(b) - A).max() > 1e-3 or lab.GetImageData().GetDimensions() != dims:
            raise RuntimeError("mask is not on the CT grid in Slicer")
        lm = slicer.util.arrayFromVolume(lab)
        k = np.argwhere(lm > 0).mean(0)[::-1]
        seg = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLSegmentationNode")
        seg.SetReferenceImageGeometryParameterFromVolumeNode(ct)
        slicer.modules.segmentations.logic().ImportLabelmapToSegmentationNode(lab, seg)
        L = SegmentStatisticsLogic()
        q = L.getParameterNode()
        q.SetParameter("Segmentation", seg.GetID())
        q.SetParameter("ScalarVolume", ct.GetID())
        q.SetParameter("ClosedSurfaceSegmentStatisticsPlugin.enabled", "False")
        L.computeStatistics()
        S = L.getStatistics()
        sid = S["SegmentIDs"][0]
        g = lambda pl, key: float(S[sid, f"{pl}SegmentStatisticsPlugin.{key}"])  # noqa: E731
        ph = Pheno(chest_regions=["WholeLung"], pheno_names=["LAA950", "Volume", "Perc15", "HUMean", "HUStd", "HUMedian"])
        df = ph.execute(lm.astype(np.uint16) * region, c["code"], np.array(sp), ct=whole)
        row = df.iloc[0]
        out["methods"][m] = {"voxel_mm3": float(np.prod(sp)), "centroid": (A @ np.append(k, 1))[:3].tolist(), "vtk": vtk_histogram(ct, lab), "cip": {n: float(row[n]) for n in ph.requested_pheno_names},
                             "segment_statistics": {"voxel_count": int(g("LabelmapSegmentStatisticsPlugin".replace("SegmentStatisticsPlugin", ""), "voxel_count")), "volume_mm3": g("Labelmap", "volume_mm3"),
                                                    "mean": g("ScalarVolume", "mean"), "median": g("ScalarVolume", "median"), "stdev": g("ScalarVolume", "stdev")}}
        slicer.mrmlScene.RemoveNode(seg)
        slicer.mrmlScene.RemoveNode(lab)
    (RUN / "local/slicer").mkdir(exist_ok=True)
    (RUN / "local/slicer" / f"{c['code']}.json").write_text(json.dumps(out))


bad = 0
try:
    P_, R_ = load_cip()
    jobs = json.loads((RUN / "local/jobs.json").read_text(encoding="utf-8"))
    for i in os.environ["SC_PART"].split(","):
        try:
            case(jobs[int(i)], P_, R_)
            print("DONE", jobs[int(i)]["code"], flush=True)
        except Exception:
            bad += 1
            print("FAILED", jobs[int(i)]["code"], traceback.format_exc(), flush=True)
except Exception:
    bad += 1
    traceback.print_exc()
slicer.util.exit(1 if bad else 0)
