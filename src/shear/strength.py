"""Stress and deflection of the loaded parts, with beam formulas. Loads come from `cutting`."""
from __future__ import annotations

import math

from .cutting import GRIP, Load
from .linkage import BLADE_PIVOT, LEVER_PIVOT, Linkage
from .parts import PLATE

E_STEEL = 210_000.0
YIELD = {"handle": 235.0, "link": 235.0, "lever": 190.0, "bolt": 640.0}      # MPa: S235, S235, 1.4301, class 8.8
SHANK = 58.0                                                                  # mm2, stress area of M10
CHANNEL_END = 34.0                                                            # mm of the handle inside the channel


def cantilever(force: float, length: float, b: float, h: float, e: float = E_STEEL) -> tuple[float, float]:
    """Stress at the root in MPa and deflection of the end in mm for a bar fixed at one end."""
    return 6 * force * length / (b * h * h), force * length**3 / (3 * e * b * h**3 / 12)


def check(m: Linkage, q: Load) -> dict:
    """Stress and safety against yield at one moment of the stroke."""
    p = m.pose(q.lever)
    s, bend = cantilever(q.hand, GRIP - CHANNEL_END, 9.525, 34.93)
    out = {"handle": {"stress": s, "deflection": bend}}
    # the link is curved: its middle is off the line between the bolts, so it is bent as well as pressed
    off = 65 * (1 - math.cos(math.radians(m.design.link_angle) / 2))
    out["link"] = {"stress": q.link / (30 * PLATE) + 6 * q.link * off / (PLATE * 30**2)}
    # the lever at the bolt of the link: hole of 10 mm in a plate that is 50 mm wide there
    arm = math.dist(m.handle_point(GRIP, 0.0), p.top) if q.lever == 0 else math.dist(m.handle_point(GRIP, q.lever), p.top)
    out["lever"] = {"stress": q.hand * arm * 25 / (8 * (50**3 - 10**3) / 12)}
    # bolts carry the force in one plane, the pivots get the sum of link and cut
    rod = (p.low - p.top) / m.link
    fx, fz = q.link * rod[0], q.link * rod[1] + q.force
    out["bolt at the link"] = {"stress": q.link / SHANK}
    out["blade pivot"] = {"stress": math.hypot(fx, fz) / SHANK}
    for name, r in out.items():
        limit = YIELD.get(name, YIELD["bolt"] / math.sqrt(3))
        r["safety"] = limit / r["stress"] if r["stress"] > 0 else math.inf
    return out


__all__ = ["BLADE_PIVOT", "LEVER_PIVOT", "cantilever", "check"]
