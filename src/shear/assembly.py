"""Puts the parts together, with the positions of the original assembly, and moves them.

The frame is the one of the base: x thickness (towards the front with the hold-down), y up, z along the machine.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from functools import cache

import cadquery as cq

from . import linkage as lk
from . import parts
from .parts import CORRECTED, PLATE, Design

# density in g/cm3 as set in the files; the link had only "general" with 1.0, here it is steel
MATERIAL = {
    "base": ("steel", 7.85), "lower_blade": ("steel", 7.85), "blade": ("steel", 7.85), "link": ("steel", 7.85),
    "lever": ("stainless steel", 8.0), "handle": ("carbon steel", 7.85), "hold_down": ("stainless steel", 8.0),
    "bolt": ("steel", 7.85), "nut": ("steel", 7.85), "washer": ("steel", 7.85),
}


@dataclass
class Item:
    name: str
    kind: str                                  # key of MATERIAL
    label: str                                 # line in the bill of materials
    shape: cq.Shape
    moves_with: str                            # base, lever, blade, link, hold_down


@cache
def _part(name: str, d: Design) -> cq.Shape:
    """Every part is built once for a design, afterwards it is only moved."""
    return parts.PARTS[name](d).val()


@cache
def _small(kind: str, length: float = 0.0) -> cq.Shape:
    return parts.bolt(length).val() if kind == "bolt" else getattr(parts, kind)().val()


def _loc(x_axis, y_axis, origin) -> cq.Location:
    """Position from the directions of the local x and y axes."""
    x, y = cq.Vector(*x_axis), cq.Vector(*y_axis)
    return cq.Location(cq.Plane(origin=origin, xDir=x, normal=x.cross(y)))


def _flat(c, s, x, y, z) -> cq.Location:
    """A part that lies in the plane of the machine: its z axis is the x axis of the base. c, s: direction of its x axis."""
    return _loc((0, s, -c), (0, c, s), (x, y, z))


def gap(d: Design) -> float:
    """Distance between the two cutting planes. Negative: the blades run into each other."""
    return 121.8297 + d.pocket_extra - (116.7656 + PLATE)


def machine(d: Design = CORRECTED, lever: float = 0.0, sheet: float = 0.0) -> list[Item]:
    """All 31 pieces with the lever at an angle in radians, the hold-down on a sheet of the given thickness."""
    p = lk.Linkage(d).pose(lever)
    e = d.pocket_extra
    lift = 5.0 + sheet if sheet else 0.0

    def turned(shape, angle, centre):
        """Turns in the plane of the machine, centre in world coordinates (X = -z, Z = y)."""
        return shape.rotate(cq.Vector(0, centre[1], -centre[0]), cq.Vector(1, centre[1], -centre[0]), math.degrees(angle))

    where = {
        "base": cq.Location(),
        "lower_blade": _flat(1, 0, 121.8297 + e, 30.4109, 137.3689),
        "hold_down": _flat(1, 0, 129.7697 + e, 43.0751 + lift, 120.0 + d.slot_offset),
        "blade": _flat(0.998559094, 0.053663162, 116.7656, 25.69295, 186.06532),
        "lever": _flat(0.871611205, 0.490197825, 116.7656, -13.85104, 104.27382),
        "handle": _loc((0, 0.490197825, -0.871611205), (0, -0.871611205, -0.490197825), (116.7656, 158.51430, -27.29753)),
    }
    out = []
    names = {"base": "Base", "lower_blade": "Lower blade", "blade": "Upper blade", "lever": "Lever with channel", "handle": "Handle", "hold_down": "Hold-down"}
    for n, loc in where.items():
        s = _part(n, d).located(loc)
        m = n
        if n == "blade":
            s = turned(s, p.blade, lk.BLADE_PIVOT)
        elif n in ("lever", "handle"):
            m = "lever"
            s = turned(s, lever, lk.LEVER_PIVOT)
        out.append(Item(n, n, names[n], s, m))
    # the link: first hole on the bolt of the lever, second one on the bolt of the blade
    a = math.radians(90 - d.link_angle)
    u, v = 65 * math.cos(a), 65 * math.sin(a) - 65
    rod = p.low - p.top
    t = math.atan2(rod[1], rod[0]) - math.atan2(v, u)
    c, s_ = math.cos(t), math.sin(t)
    hx, hy = 14.4384, 68.2603
    ox, oy = p.top[0] - (c * hx - s_ * hy), p.top[1] - (s_ * hx + c * hy)
    out.append(Item("link", "link", "Link", _part("link", d).located(_flat(c, s_, 124.7656, oy, -ox)), "link"))

    pivot, lp = lk.BLADE_PIVOT, lk.LEVER_PIVOT
    grip = lk.turn(lk.HANDLE_BOLT, lk.LEVER_PIVOT, lever)
    # every bolt goes in from the front: name, place, plane under the head, length, front of the washer, plane of the nut, moves with
    bolts = [
        ("blade pivot", pivot, 126.7056, 35, 126.7056, 100.8906, "base"),
        ("lever pivot", lp, 126.7656, 35, 126.7656, 100.8906, "base"),
        ("link, upper", p.top, 134.7056, d.link_bolt, 134.7056, 116.7656, "lever"),
        ("link, lower", p.low, 134.7056, 35, 134.7056, 116.7656, "blade"),
        ("handle", grip, 126.7656, 35, 126.7656, 107.2406, "lever"),
        ("lower blade 1", (-100.2619, 13.0751), 142.8906, 35, 142.8906, 121.8297 + e, "base"),
        ("lower blade 2", (-50.2619, 13.0751), 142.8906, 35, 142.8906, 121.8297 + e, "base"),
        ("hold-down", (-100.0, 123.0751), 141.7697 + e, d.long_bolt, 118.7656, 100.8906, "base"),
    ]
    for label, (x, z), head, length, xw, xn, m in bolts:
        at = lambda px, x=x, z=z: _loc((0, 0, 1), (0, 1, 0), (px, z, -x))  # noqa: E731, the axis of the bolt points to the back
        axis = at(head, *d.hold_bolt) if label == "hold-down" else at(head)
        out.append(Item(f"bolt {label}", "bolt", f"Bolt ISO 4762 M10 x {length}", _small("bolt", length).located(axis), m))
        out.append(Item(f"washer {label}", "washer", "Washer ISO 7090, 10", _small("washer").located(at(xw)), m))
        out.append(Item(f"nut {label}", "nut", "Nut ISO 4034 M10", _small("nut").located(at(xn)), m))
    return out


def clashes(items: list[Item], limit: float = 0.5) -> list[tuple[str, str, float]]:
    """Pairs of pieces that share more than `limit` cubic millimetres. A nut on the shank of its own bolt does not touch it."""
    boxes = [i.shape.BoundingBox() for i in items]
    out = []
    for a in range(len(items)):
        for b in range(a + 1, len(items)):
            p, q = boxes[a], boxes[b]
            if p.xmax <= q.xmin or q.xmax <= p.xmin or p.ymax <= q.ymin or q.ymax <= p.ymin or p.zmax <= q.zmin or q.zmax <= p.zmin:
                continue
            v = items[a].shape.intersect(items[b].shape).Volume()
            if v > limit:
                out.append((items[a].name, items[b].name, float(v)))
    return sorted(out, key=lambda t: -t[2])


def mass(item: Item) -> float:
    """Kilograms."""
    return item.shape.Volume() * MATERIAL[item.kind][1] * 1e-6


def bill(items: list[Item]) -> list[dict]:
    rows: dict[str, dict] = {}
    for i in items:
        r = rows.setdefault(i.label, {"part": i.label, "count": 0, "material": MATERIAL[i.kind][0], "mass_each_kg": mass(i)})
        r["count"] += 1
    return [r | {"mass_kg": r["count"] * r["mass_each_kg"]} for r in rows.values()]
