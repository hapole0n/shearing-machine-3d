"""All numbers of the README in one place: `shear results` writes them to results.json."""
from __future__ import annotations

import json
import math
from pathlib import Path

from . import compare, cutting, strength
from .assembly import bill, machine
from .linkage import LOWER_BLADE_X, RANGE, Linkage
from .parts import CORRECTED, ORIGINAL

THICKNESS = (0.5, 1.0, 1.5, 2.0)


def force_table() -> dict[str, dict]:
    m = Linkage(CORRECTED)
    out: dict[str, dict] = {}
    for key, mat in cutting.MATERIALS.items():
        rows = {}
        for t in THICKNESS:
            loads = cutting.stroke(m, cutting.Sheet(mat, t))
            top = max(loads, key=lambda q: q.hand)
            blade, hand = cutting.work(loads, m)
            rows[f"{t:g}"] = {
                "force_on_sheet_N": round(max(q.force for q in loads)), "force_on_handle_N": round(top.hand), "at_deg": round(math.degrees(top.lever), 1),
                "link_N": round(top.link), "work_J": round(blade, 2), "work_at_the_hand_J": round(hand, 2), "parted": round(loads[-1].cut, 3),
            }
        out[key] = {"name": mat.name, "Rm_MPa": mat.rm, "by_thickness": rows, "thickest_mm": cutting.thickest(m, mat), "thickest_20_mm_wide": cutting.thickest(m, mat, width=20.0)}
    return out


def strongest() -> dict:
    """Stress in the parts while the sheet for which one arm is just enough is cut, here with the full 250 N."""
    m = Linkage(CORRECTED)
    steel = cutting.MATERIALS["steel"]
    loads = cutting.stroke(m, cutting.Sheet(steel, cutting.thickest(m, steel)))
    top = max(loads, key=lambda q: q.hand)
    f = cutting.HAND / top.hand
    full = cutting.Load(top.lever, top.force * f, top.moment * f, cutting.HAND, top.link * f, top.cut)
    rows = strength.check(m, full)
    return {"hand_N": cutting.HAND, "at_deg": round(math.degrees(top.lever), 1), "force_on_sheet_N": round(full.force), "link_N": round(full.link),
            "parts": {k: {a: round(float(b), 2) for a, b in v.items()} for k, v in rows.items()}}


def collect(step: float = 5.0) -> dict:
    items = machine(CORRECTED)
    m = Linkage(CORRECTED)
    free = compare.stroke_is_free(CORRECTED, step)
    a, b = m.cut_range()
    shapes = {i.name: i.shape for i in machine(CORRECTED, math.radians(RANGE[0]))}
    return {
        "parts": compare.table(),
        "design_2025": compare.look(ORIGINAL),
        "design_2026": compare.look(CORRECTED),
        "stroke_2026": {"positions": len(free), "from_deg": RANGE[1], "to_deg": RANGE[0], "clashes": sum(len(c) for _, c in free),
                        "lever_to_blade_at_the_stop_mm": round(shapes["lever"].distance(shapes["blade"]), 2),
                        "cut_from_X_mm": round(a, 1), "cut_to_X_mm": round(b, 1), "strip_mm": round(LOWER_BLADE_X[1] - cutting.Sheet(cutting.MATERIALS["steel"], 1).x0, 1)},
        "machine": {"pieces": len(items), "mass_kg": round(sum(r["mass_kg"] for r in bill(items)), 3),
                    "bill": [{**r, "mass_each_kg": round(r["mass_each_kg"], 4), "mass_kg": round(r["mass_kg"], 4)} for r in bill(items)]},
        "force": force_table(),
        "strength_at_full_hand": strongest(),
    }


def save(path: Path, step: float = 5.0) -> dict:
    r = collect(step)
    path.write_text(json.dumps(r, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return r
