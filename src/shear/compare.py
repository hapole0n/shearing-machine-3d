"""Compares the parametric parts with the geometry read out of the Inventor files, and looks at the original design."""
from __future__ import annotations

import json
import math
from importlib import resources
from pathlib import Path

import cadquery as cq
import numpy as np

from . import inventor, parts
from . import linkage as lk
from .assembly import clashes, gap, machine
from .parts import ORIGINAL, Design

ROOT = Path(__file__).resolve().parents[2]
BREP = ROOT / "coursework" / "brep"


def saved() -> dict:
    """Volume, area and mass as Inventor wrote them into the properties of the files, and the places of all pieces."""
    return json.loads(resources.files("shear").joinpath("data/inventor.json").read_text(encoding="utf-8"))


def corners(name: str) -> np.ndarray:
    """Distance of every corner of the original part to the nearest edge of the new model, in millimetres."""
    edges = cq.Compound.makeCompound(parts.PARTS[name](ORIGINAL).val().Edges())
    g = inventor.read(BREP / f"{name}.sab")
    return np.array([edges.distance(cq.Vertex.makeVertex(*p)) for p in g.corners])


def table() -> dict[str, dict]:
    out = {}
    for name, make in parts.PARTS.items():
        d = corners(name)
        row = {"corners": len(d), "worst_corner_mm": round(float(d.max()), 4), "volume_cm3": round(make(ORIGINAL).val().Volume() / 1000, 4)}
        if name in saved()["volume_cm3"]:
            row["inventor_volume_cm3"] = round(saved()["volume_cm3"][name], 4)
        out[name] = row
    return out


def contact(d: Design, low: float | None = None, high: float = 20.0) -> float | None:
    """Angle in degrees at which the lever touches the blade on the way down, None when it never does."""
    def touch(angle: float) -> bool:
        s = {i.name: i.shape for i in machine(d, math.radians(angle)) if i.name in ("lever", "blade")}
        return s["lever"].intersect(s["blade"]).Volume() > .05

    a = low if low is not None else math.degrees(lk.Linkage(d).dead_centre())
    if not touch(a):
        return None
    b = high
    while b - a > .01:
        m = (a + b) / 2
        a, b = (m, b) if touch(m) else (a, m)
    return round(b, 2)


def look(d: Design) -> dict:
    """What happens in one design between the open position and the lowest point it can reach."""
    m = lk.Linkage(d)
    stop = contact(d)
    dead = math.degrees(m.dead_centre())
    lowest = max(stop if stop is not None else dead, lk.RANGE[0] if d is not ORIGINAL else -90)
    blade = m.pose(math.radians(lowest)).blade
    x = np.linspace(m.inner_end(blade), lk.LOWER_BLADE_X[1], 2000)
    h = m.height_over(blade, x)
    return {
        "gap_between_blades_mm": round(gap(d), 3), "link_mm": round(m.link, 2), "lever_touches_blade_deg": stop, "dead_centre_deg": round(dead, 2),
        "lowest_position_deg": round(lowest, 2), "lowest_edge_over_lower_blade_mm": round(float(h.min()), 2), "edge_at_the_end_of_the_lower_blade_mm": round(float(h[-1]), 2),
        "clashes_at_rest_mm3": {f"{a}, {b}": round(v, 1) for a, b, v in clashes(machine(d, 0.0))},
    }


def stroke_is_free(d: Design, step: float = 5.0) -> list[tuple[float, list]]:
    """All pairs of pieces that share space, every `step` degrees over the working range."""
    a, b = lk.RANGE
    return [(round(float(q), 2), clashes(machine(d, math.radians(q)))) for q in np.arange(a, b + 1e-6, step)]
