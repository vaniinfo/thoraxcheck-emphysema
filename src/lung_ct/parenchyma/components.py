"""Separate the effect of each mask operation on LAA-950 (configs/parenchyma_phase2_v1.json component_operations).

Every lung voxel gets a 7-bit code (E erosion edge, L airway lumen, R frozen dilation ring, W airway wall, Ar arteries,
V veins, M trachea | aorta | heart). A set S of operations keeps the lung voxels whose code shares no bit with S, so
methods A-D and every intermediate comparison are exact sums over ONE table per scan:
    table[code, lobe] = voxels, voxels < -950, voxels < -910, voxels <= -950, sum of HU
No HU value is changed or used to choose voxels; HU only decides which counter a voxel adds to.
"""
from __future__ import annotations

from itertools import combinations, permutations
from math import factorial

import numpy as np
from scipy import ndimage

from lung_ct.parenchyma.methods import LOBES

BITS = {"E": 1, "L": 2, "R": 4, "W": 8, "Ar": 16, "V": 32, "M": 64}
NCODE = 128
FIELDS = ("n", "below950", "below910", "le950", "sum_hu")
METHOD_SETS = {"A": (), "B": ("E", "L", "R"), "C": ("L", "W", "Ar", "V", "M"), "D": ("E", "L", "R", "W", "Ar", "V", "M")}
STRUCT_OF_BIT = {"L": ("airway_lumen",), "W": ("airway_wall",), "Ar": ("pulmonary_arteries",), "V": ("pulmonary_veins",),
                 "M": ("trachea", "aorta", "heart")}


def mask_of(ops) -> int:
    m = 0
    for o in ops:
        m |= BITS[o]
    return m


def voxel_codes(idx: np.ndarray, structs: dict) -> tuple[np.ndarray, np.ndarray]:
    """uint8 code volume (bits above, set ANYWHERE the structure is, E only inside the lung) and the eroded lung."""
    lung = idx > 0
    eroded = ndimage.binary_erosion(lung, iterations=1)
    code = np.zeros(idx.shape, np.uint8)
    code[lung & ~eroded] |= BITS["E"]
    lumen = structs.get("airway_lumen")
    if lumen is not None and lumen.any():
        code[lumen] |= BITS["L"]
        code[ndimage.binary_dilation(lumen, iterations=1) & ~lumen] |= BITS["R"]
    for b, keys in STRUCT_OF_BIT.items():
        if b == "L":
            continue
        for k in keys:
            m = structs.get(k)
            if m is not None:
                code[m] |= BITS[b]
    return code, eroded


def code_table(hu: np.ndarray, idx: np.ndarray, code: np.ndarray) -> dict:
    """{field: array (128 codes, 5 lobes)} over lung voxels; exact integer counts, sum of HU in float64."""
    lung = idx > 0
    key = code[lung].astype(np.int64) * 5 + (idx[lung].astype(np.int64) - 1)
    v = hu[lung]
    size = NCODE * 5
    out = {"n": np.bincount(key, minlength=size), "below950": np.bincount(key[v < -950], minlength=size),
           "below910": np.bincount(key[v < -910], minlength=size), "le950": np.bincount(key[v <= -950], minlength=size),
           "sum_hu": np.bincount(key, weights=v.astype(np.float64), minlength=size)}
    return {k: a.reshape(NCODE, 5) for k, a in out.items()}


def keep_codes(ops) -> np.ndarray:
    m = mask_of(ops)
    return np.array([(c & m) == 0 for c in range(NCODE)])


def totals(table: dict, ops, lobe: int | None = None) -> dict:
    """Kept voxels of operation set `ops`: counts for one lobe (0..4) or the whole lung (None)."""
    k = keep_codes(ops)
    sel = (lambda a: a[k].sum()) if lobe is None else (lambda a: a[k, lobe].sum())
    return {f: (float(sel(table[f])) if f == "sum_hu" else int(sel(table[f]))) for f in FIELDS}


def removed(table: dict, ops, lobe: int | None = None) -> dict:
    k = ~keep_codes(ops)
    sel = (lambda a: a[k].sum()) if lobe is None else (lambda a: a[k, lobe].sum())
    return {f: (float(sel(table[f])) if f == "sum_hu" else int(sel(table[f]))) for f in FIELDS}


def laa(t: dict, field: str = "below950") -> float | None:
    return 100.0 * t[field] / t["n"] if t["n"] else None


def laa_of(table: dict, ops, lobe: int | None = None) -> float | None:
    return laa(totals(table, ops, lobe))


def shapley(table: dict, players: dict, base=(), lobe: int | None = None) -> dict:
    """Exact Shapley value of each player (a named group of operation bits) for the change in LAA-950 from `base` to
    base + all players. Values add up to the total change (checked)."""
    names = list(players)
    p = len(names)
    cache = {}

    def v(sub: frozenset):
        if sub not in cache:
            ops = tuple(base) + tuple(o for n in sub for o in players[n])
            cache[sub] = laa_of(table, ops, lobe)
        return cache[sub]
    out = {}
    for n in names:
        others = [x for x in names if x != n]
        phi = 0.0
        for r in range(p):
            w = factorial(r) * factorial(p - r - 1) / factorial(p)
            for s in combinations(others, r):
                s = frozenset(s)
                phi += w * (v(s | {n}) - v(s))
        out[n] = phi
    total = v(frozenset(names)) - v(frozenset())
    if abs(sum(out.values()) - total) > 1e-9:
        raise AssertionError("Shapley values do not add up")
    return {"values": out, "total": total, "base_laa950": v(frozenset()), "final_laa950": v(frozenset(names))}


def sequential(table: dict, steps: list[tuple[str, tuple]], lobe: int | None = None) -> list[dict]:
    """Add operation groups one after another; the change of LAA-950 at each step (order-dependent by construction)."""
    ops: tuple = ()
    prev = laa_of(table, ops, lobe)
    out = []
    for name, add in steps:
        ops = ops + tuple(add)
        cur = laa_of(table, ops, lobe)
        out.append({"step": name, "laa950": cur, "change": cur - prev})
        prev = cur
    return out


def shapley_by_permutation(table: dict, players: dict, base=(), lobe: int | None = None) -> dict:
    """Same quantity by explicit enumeration of orderings (used only by the tests to check `shapley`)."""
    names = list(players)
    acc = {n: 0.0 for n in names}
    perms = list(permutations(names))
    for order in perms:
        ops = tuple(base)
        prev = laa_of(table, ops, lobe)
        for n in order:
            ops = ops + tuple(players[n])
            cur = laa_of(table, ops, lobe)
            acc[n] += cur - prev
            prev = cur
    return {n: a / len(perms) for n, a in acc.items()}
