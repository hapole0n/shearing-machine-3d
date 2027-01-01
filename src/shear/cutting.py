"""Force of the cut and force on the handle. A calculation, nothing here was measured on a machine.

Model: where the upper edge has gone the depth u into a sheet of the thickness t, one millimetre of its length needs
q(u) = k t (1 - u / t), with the shear strength k = 0.8 Rm. Over a straight edge that leans by the angle a this adds up to
the textbook formula F = k t^2 / (2 tan a). Here the sum is taken along the real, curved edge, so the ends of the sheet
are right as well. Friction, bending of the sheet and blunt edges are not in the model.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .linkage import BLADE_PIVOT, LEVER_PIVOT, LOWER_BLADE_X, RANGE, Linkage

GRIP = 270.0                                   # mm from the inner end of the handle: middle of a hand at its end
HAND = 250.0                                   # N, what one arm is taken to press for a moment


@dataclass(frozen=True)
class Material:
    name: str
    rm: float                                  # tensile strength in MPa, upper end of the usual range

    @property
    def shear(self) -> float:
        return 0.8 * self.rm


MATERIALS = {
    "aluminium": Material("Aluminium EN AW-1050A, half hard", 145.0),
    "steel": Material("Steel DC01", 410.0),
    "stainless": Material("Stainless steel 1.4301", 750.0),
}


@dataclass(frozen=True)
class Sheet:
    material: Material
    t: float
    x0: float = -75.5                          # inner end, close to the step of the upper blade
    x1: float = LOWER_BLADE_X[1]

    @property
    def width(self) -> float:
        return self.x1 - self.x0


def rake_force(k: float, t: float, angle: float) -> float:
    """The textbook formula for a leaning edge, angle in radians."""
    return k * t * t / (2 * math.tan(angle))


@dataclass(frozen=True)
class Load:
    lever: float                               # radians
    force: float                               # N on the sheet
    moment: float                              # N mm around the blade pivot
    hand: float                                # N on the handle, across the line to the lever pivot
    link: float                                # N along the link
    cut: float                                 # part of the width that is parted, 0 to 1
    length: float = 0.0                        # mm of the edge that are cutting at this moment


def load(m: Linkage, lever: float, sheet: Sheet, n: int = 3000) -> Load:
    p = m.pose(lever)
    x = np.linspace(sheet.x0, sheet.x1, n)
    u = np.where(x >= m.inner_end(p.blade), sheet.t - m.height_over(p.blade, x), 0.0)
    q = np.where((u > 0) & (u < sheet.t), sheet.material.shear * (sheet.t - u), 0.0)
    force = float(np.trapezoid(q, x))
    moment = float(np.trapezoid(q * (x - BLADE_PIVOT[0]), x))
    arm = float(np.hypot(*(m.handle_point(GRIP, 0.0) - LEVER_PIVOT)))
    rod = (p.low - p.top) / m.link
    low = p.low - BLADE_PIVOT
    reach = abs(low[0] * rod[1] - low[1] * rod[0])
    return Load(lever, force, moment, moment * abs(p.ratio) / arm, moment / reach, float(np.mean(u >= sheet.t)), float(np.mean(q > 0)) * sheet.width)


def stroke(m: Linkage, sheet: Sheet, n: int = 881) -> list[Load]:
    """From the open position down to the end of the range, 16 steps for every degree."""
    return [load(m, a, sheet) for a in np.radians(np.linspace(RANGE[1], RANGE[0], n))]


def work(loads: list[Load], m: Linkage) -> tuple[float, float]:
    """Energy in joules, once counted at the blade and once at the hand. Both have to be the same."""
    arm = float(np.hypot(*(m.handle_point(GRIP, 0.0) - LEVER_PIVOT)))
    blade = np.array([m.pose(q.lever).blade for q in loads])
    hand = np.trapezoid([q.hand * arm for q in loads], [q.lever for q in loads])
    return float(abs(np.trapezoid([q.moment for q in loads], blade)) / 1000), float(abs(hand) / 1000)


def thickest(m: Linkage, material: Material, hand: float = HAND, width: float | None = None, inner: bool = False) -> float:
    """Thickest sheet, in steps of 0.1 mm, that one arm parts. A narrow strip lies at the outer or at the inner end of the edge."""
    def enough(tenths: int) -> bool:
        s = Sheet(material, tenths / 10)
        if width is not None:
            s = Sheet(material, s.t, s.x0, s.x0 + width) if inner else Sheet(material, s.t, s.x1 - width, s.x1)
        loads = stroke(m, s, 441)
        return max(q.hand for q in loads) <= hand and loads[-1].cut == 1

    low, high = 0, 60                                      # the force grows with the thickness, so halving finds the limit
    while high - low > 1:
        middle = (low + high) // 2
        low, high = (middle, high) if enough(middle) else (low, middle)
    return low / 10
