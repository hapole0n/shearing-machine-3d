"""Motion of the lever, the link and the blade: a four-bar linkage in one plane.

World coordinates of the machine: X to the right (towards the handle), Z up, both in millimetres and measured from the
corner of the base file, X = -z and Z = y of the base. Angles are positive when the handle goes up, 0 is the position in
the assembly of December 2025.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .parts import CORRECTED, ORIGINAL, Design

BLADE_PIVOT = np.array([-128.0, 68.0751])
LEVER_PIVOT = np.array([-65.0, 123.0751])
# hole of the lever for the link, hole of the blade for the link, bolt of the handle, end of the handle, at angle 0
LINK_TOP = np.array([-21.66752, 110.93859])
LINK_LOW = np.array([11.87304, 74.19650])
HANDLE_BOLT = np.array([50.67623, 151.62500])
HANDLE_DIRECTION = np.array([0.871611205, 0.490197825])
LOWER_EDGE = 43.0750                                      # height of the lower cutting edge
LOWER_BLADE_X = (-135.2619, -15.2619)
EDGE_CENTRE, EDGE_RADIUS = (134.7562, 311.8095), 300.0    # arc of the upper cutting edge in the file of the blade
EDGE_FROM_TO = (110.256, 215.256)
ZERO_BLADE = math.asin(0.053663162)                       # the blade in the assembly leans by 3.08 degrees


def turn(p, centre, angle):
    c, s = math.cos(angle), math.sin(angle)
    d = np.asarray(p, float) - centre
    return np.stack([c * d[..., 0] - s * d[..., 1], s * d[..., 0] + c * d[..., 1]], -1) + centre


@dataclass(frozen=True)
class Pose:
    lever: float                                          # radians against the assembly of 2025
    blade: float
    link: float
    top: np.ndarray                                       # both bolts of the link
    low: np.ndarray
    ratio: float                                          # d(blade angle) / d(lever angle)


class Linkage:
    """Closed solution of the four-bar linkage for one design."""

    def __init__(self, design: Design = CORRECTED):
        self.design = design
        self.crank = float(np.hypot(*(LINK_TOP - LEVER_PIVOT)))
        self.link = 2 * 65.0 * math.sin(math.radians(design.link_angle) / 2)
        self.arm = float(np.hypot(*(LINK_LOW - BLADE_PIVOT)))
        self.frame = float(np.hypot(*(LEVER_PIVOT - BLADE_PIVOT)))
        self._low0 = math.atan2(*(LINK_LOW - BLADE_PIVOT)[::-1])
        d = LINK_LOW - LINK_TOP
        self._link0 = math.atan2(d[1], d[0])

    def pose(self, lever: float) -> Pose:
        top = turn(LINK_TOP, LEVER_PIVOT, lever)
        d = top - BLADE_PIVOT
        dist = float(np.hypot(*d))
        k = (dist**2 + self.arm**2 - self.link**2) / (2 * dist * self.arm)
        if abs(k) > 1:
            raise ValueError(f"the linkage cannot reach {math.degrees(lever):.1f} degrees")
        blade = math.atan2(d[1], d[0]) - math.acos(k) - self._low0
        low = turn(LINK_LOW, BLADE_PIVOT, blade)
        rod = low - top
        # both ends of the link have the same speed along the link
        cross = lambda r: rod[1] * r[0] - rod[0] * r[1]  # noqa: E731
        ratio = cross(top - LEVER_PIVOT) / cross(low - BLADE_PIVOT)
        return Pose(lever, blade, math.atan2(rod[1], rod[0]) - self._link0, top, low, float(ratio))

    def dead_centre(self) -> float:
        """Angle at which lever and link stand in one line: the blade is at its lowest point and turns back."""
        r1, r2 = self.crank + self.link, self.arm
        k = (self.frame**2 + r1**2 - r2**2) / (2 * self.frame * r1)
        to_blade = math.atan2(*(BLADE_PIVOT - LEVER_PIVOT)[::-1])
        crank0 = math.atan2(*(LINK_TOP - LEVER_PIVOT)[::-1])
        a = to_blade + math.acos(k) - crank0
        return (a + math.pi) % (2 * math.pi) - math.pi

    def edge(self, blade: float, n: int = 400) -> np.ndarray:
        """Points of the upper cutting edge in the world, from the inner to the outer end."""
        x = np.linspace(*EDGE_FROM_TO, n)
        y = EDGE_CENTRE[1] - np.sqrt(EDGE_RADIUS**2 - (x - EDGE_CENTRE[0]) ** 2)
        return turn(blade_to_world(x, y), BLADE_PIVOT, blade)

    def height_over(self, blade: float, x) -> np.ndarray:
        """Height of the upper edge over the lower edge at the places x."""
        e = self.edge(blade)
        return np.interp(x, e[:, 0], e[:, 1]) - LOWER_EDGE

    def inner_end(self, blade: float) -> float:
        return float(self.edge(blade, 2)[0, 0])

    def cut_range(self) -> tuple[float, float]:
        """The part of the lower blade that the upper edge passes at the dead centre."""
        blade = self.pose(self.dead_centre()).blade
        x = np.linspace(self.inner_end(blade), LOWER_BLADE_X[1], 3000)
        ok = x[self.height_over(blade, x) <= 0]
        return (float(ok.min()), float(ok.max())) if len(ok) else (0.0, 0.0)

    def handle_point(self, distance: float, lever: float) -> np.ndarray:
        """A point on the handle, distance counted from its inner end (300 is the outer end)."""
        return turn(HANDLE_BOLT + HANDLE_DIRECTION * (distance - 17), LEVER_PIVOT, lever)

    def handle_angle(self, lever: float) -> float:
        """Degrees over the horizontal line."""
        return math.degrees(lever + math.atan2(HANDLE_DIRECTION[1], HANDLE_DIRECTION[0]))


def blade_to_world(x, y):
    """From the file of the upper blade to the world, position of the assembly of 2025."""
    c, s = math.cos(ZERO_BLADE), math.sin(ZERO_BLADE)
    return np.stack([c * np.asarray(x) - s * np.asarray(y) - 186.06532, s * np.asarray(x) + c * np.asarray(y) + 25.69295], -1)


# Range of the calculation in degrees. No piece stops the lever there: the cut is over at -1.6, the lever would hit the blade at -15.2.
RANGE = (-10.0, 45.0)

__all__ = ["CORRECTED", "ORIGINAL", "RANGE", "Linkage", "Pose", "turn"]
