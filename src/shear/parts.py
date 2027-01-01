"""The seven parts as parametric CadQuery models, in millimetres.

Every part is built in the coordinate system of its own Inventor file, so each number below can be compared with the
original directly (tests/test_parts.py does that for every corner). The axes differ from part to part, the assembly puts
them together.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import cadquery as cq

PLATE = 7.94                                   # 5/16 inch, thickness of both blades, of the link and of the feet


@dataclass(frozen=True)
class Design:
    """What differs between the model of December 2025 and the corrected one. Everything else is the same."""

    name: str
    link_angle: float                          # degrees between the two holes of the link, seen from the centre of its arc
    pocket_extra: float                        # mm, how much deeper the pocket for the lower blade is
    pocket_length: float                       # mm, the lower blade ends at 135.26
    blade_mirrored: bool                       # the upper blade as a mirror image, so that its sharp side looks at the lower blade
    long_bolt: int                             # length of the bolt that carries the hold-down
    link_bolt: int                             # length of the bolt between the lever and the link
    slot_offset: float                         # mm between the slot of the hold-down and the hole in the base, along the machine
    hold_bolt: tuple[float, float]             # X and Z of the bolt of the hold-down, the hole in the base is at -100, 123.0751


ORIGINAL = Design("2025", 45.0, 0.0, 130.0, False, 50, 25, 0.295, (-100.295, 125.0751))
CORRECTED = Design("2026", 50.0, 2.97585, 136.0, True, 55, 35, 0.0, (-100.0, 123.0751))


def base(d: Design = ORIGINAL) -> cq.Workplane:
    """Two plates joined by an S-shaped bend, two feet, a pocket for the lower blade. x: thickness, y: up, z: length."""
    r_in, r_out = 10.0, 25.875
    left, right = 100.8906, 116.7656           # upper plate
    front_in, front = 125.0156, 140.8906       # lower plate
    ground, top, foot = -31.9249, 148.0751, 7.94
    table = 38.0751

    def arc(c, r, a):
        a = math.radians(a)
        return c[0] + r * math.cos(a), c[1] + r * math.sin(a)

    # S-shaped section of the part behind the slot, z from 140 to 250
    behind = (
        cq.Workplane("XY", origin=(0, 0, 140))
        .moveTo(left, top).lineTo(left, 48.0158)
        .threePointArc(arc((126.7656, 48.0158), r_out, -144.6), (118.2908, 23.568))
        .threePointArc(arc((115.0156, 14.1196), r_in, 35.4), (front_in, 14.1196))
        .lineTo(front_in, ground).lineTo(front, ground).lineTo(front, 12.2593)
        .threePointArc(arc((115.0156, 12.2593), r_out, 35.4), (123.4903, 36.7071))
        .threePointArc(arc((126.7656, 46.1555), r_in, -144.6), (right, 46.1555))
        .lineTo(right, top).close().extrude(110)
    )
    # behind the pocket the lower plate goes up to the table over the first 30 mm
    corner = cq.Workplane("XY", origin=(0, 0, 140)).polyline(
        [(right, table), (front, table), (front, 0), (front_in + 2, 0), (front_in, 23.568), (118.2908, 23.568), (110, 32)]).close().extrude(30)
    front_plate = cq.Workplane("XY").box(front - front_in, table - ground, 140, centered=False).translate((front_in, ground, 0))
    behind = behind.cut(cq.Workplane("XY").box(40, 20, 30, centered=False).translate((right, table, 140)))
    # upper plate over the slot
    over = cq.Workplane("XY").box(right - left, top - 58.0751, 100, centered=False).translate((left, 58.0751, 40))
    body = behind.union(corner).union(front_plate).union(over)
    # outline of the upper plate, seen from the side
    outline = (
        cq.Workplane("ZY").moveTo(0, -60).lineTo(250, -60).lineTo(250, 87.7197)
        .threePointArc((225 + 25 * math.cos(math.radians(22.5)), 87.7197 + 25 * math.sin(math.radians(22.5))), (242.6777, 105.3974))
        .lineTo(207.3223, 140.7527)
        .threePointArc((189.6447 + 25 * math.cos(math.radians(67.5)), 123.0751 + 25 * math.sin(math.radians(67.5))), (189.6447, top))
        .lineTo(65, top).threePointArc((65 - 25 * math.sqrt(.5), 123.0751 + 25 * math.sqrt(.5)), (40, 123.0751))
        .lineTo(40, 50).lineTo(0, 50).close().extrude(-300)
    )
    body = body.intersect(outline)
    # rounded lower edge between the feet
    edge = (
        cq.Workplane("XY", origin=(0, 0, 50)).moveTo(120, -22.8154).lineTo(front_in, -22.8154)
        .threePointArc((135.0156 - 10 * math.cos(math.radians(32)), -22.8154 - 10 * math.sin(math.radians(32))), (130.8906, ground))
        .threePointArc((130.8906 + 10 * math.sqrt(.5), -21.9249 - 10 * math.sqrt(.5)), (front, -21.9249))
        .lineTo(146, -21.9249).lineTo(146, -45).lineTo(120, -45).close().extrude(150)
    )
    body = body.cut(edge)
    for z in (0, 200):
        feet = (
            cq.Workplane("XY", origin=(0, 0, z)).moveTo(85.0156, ground - foot).lineTo(180.8906, ground - foot).lineTo(180.8906, ground)
            .lineTo(150.8906, ground).threePointArc((150.8906 - 10 * math.sqrt(.5), -21.9249 - 10 * math.sqrt(.5)), (front, -21.9249))
            .lineTo(front_in, -21.9249).threePointArc((115.0156 + 10 * math.sqrt(.5), -21.9249 - 10 * math.sqrt(.5)), (115.0156, ground))
            .lineTo(85.0156, ground).close().extrude(50)
        )
        body = body.union(feet)
        for x in (105.0156, 160.8906):
            body = body.cut(cq.Workplane("XZ", origin=(x, 0, z + 25)).circle(5).extrude(60))
    pocket = 4.7541 + d.pocket_extra
    body = body.cut(cq.Workplane("XY").box(pocket + 1, 60, d.pocket_length, centered=False).translate((front_in - 1, -1.9249, 0)))
    for y, z in ((13.0751, 100.2619), (13.0751, 50.2619), (123.0751, 100), (68.0751, 128), (123.0751, 65), (58.0751, 155)):
        body = body.cut(cq.Workplane("YZ", origin=(90, y, z)).circle(5).extrude(60))
    return body


def blade(d: Design = ORIGINAL) -> cq.Workplane:
    """Upper blade. The cutting edge is an arc of 300 mm, its side is relieved by 5 degrees."""
    c, r, y1 = (134.7562, 311.8095), 300.0, 52.8117
    low = c[1] - math.sqrt(r * r - (110.256 - c[0]) ** 2)
    s = (
        cq.Workplane("XY").moveTo(45.256, y1).lineTo(215.256, y1).lineTo(215.256, c[1] - math.sqrt(r * r - (215.256 - c[0]) ** 2))
        .threePointArc((c[0], c[1] - r), (110.256, low)).lineTo(110.256, 22.8117).lineTo(60.256, 22.8117)
        .threePointArc((60.256 - 15 * math.sqrt(.5), 37.8117 - 15 * math.sqrt(.5)), (45.256, 37.8117)).close().extrude(PLATE)
    )
    cone = cq.Workplane("XY").add(cq.Solid.makeCone(r, r - PLATE * math.tan(math.radians(5)), PLATE, cq.Vector(*c, 0), cq.Vector(0, 0, 1)))
    s = s.intersect(cone)
    for x, y in ((60.256, 39.2051), (90.256, 39.2051), (200.256, 37.8117)):
        s = s.cut(cq.Workplane("XY").center(x, y).circle(5).extrude(PLATE))
    if d.blade_mirrored:
        s = s.mirror("XY").translate((0, 0, PLATE))
    return s


def lower_blade(d: Design = ORIGINAL) -> cq.Workplane:
    """120 mm long, two holes, upper side relieved by 5 degrees."""
    y0, y1, drop = -32.3359, 12.6641, PLATE * math.tan(math.radians(5))
    s = cq.Workplane("YZ", origin=(2.107, 0, 0)).polyline([(y0, 0), (y1, 0), (y1 - drop, PLATE), (y0, PLATE)]).close().extrude(120)
    for x in (37.107, 87.107):
        s = s.cut(cq.Workplane("XY").center(x, -17.3359).circle(5).extrude(PLATE))
    return s


def link(d: Design = ORIGINAL) -> cq.Workplane:
    """The curved link between the lever and the blade: a slot shape on an arc of 65 mm, 30 mm wide."""
    cx, cy, r, a = 14.4384, 3.2603, 65.0, d.link_angle

    def at(radius, deg):
        t = math.radians(90 - deg)
        return cx + radius * math.cos(t), cy + radius * math.sin(t)

    far = at(r, a)
    t = math.radians(-a)
    tip = far[0] + 15 * math.cos(t), far[1] + 15 * math.sin(t)
    s = (
        cq.Workplane("XY").moveTo(*at(80, 0)).threePointArc(at(80, a / 2), at(80, a)).threePointArc(tip, at(50, a))
        .threePointArc(at(50, a / 2), at(50, 0)).threePointArc((cx - 15, cy + r), at(80, 0)).close().extrude(PLATE)
    )
    for x, y in (at(r, 0), far):
        s = s.cut(cq.Workplane("XY").center(x, y).circle(5).extrude(PLATE))
    return s


def handle(d: Design = ORIGINAL) -> cq.Workplane:
    """A flat bar, 1 3/8 x 3/8 inch, 300 mm long."""
    return cq.Workplane("XY").box(300, 34.93, 9.525, centered=False).cut(cq.Workplane("XY").center(17, 17.465).circle(5).extrude(9.525))


def lever(d: Design = ORIGINAL) -> cq.Workplane:
    """Holds the handle in a channel, turns around the upper bolt and pushes the link ("handle_suppolrt" in the original)."""
    back = 101.3524 + 18 * math.cos(math.pi - .1), 100.0944 + 18 * math.sin(math.pi - .1)
    s = (
        cq.Workplane("XY").moveTo(114.2301, 112.6707).lineTo(128.7582, 97.7943)
        .threePointArc((139.4897 - 15 * math.sin(math.radians(22.9)), 108.2746 - 15 * math.cos(math.radians(22.9))), (139.4897, 93.2746))
        .lineTo(233.1722, 93.2746).lineTo(233.1722, 43.2746).lineTo(139.3402, 43.2746)
        .threePointArc((139.3402 - 15 * math.sin(math.radians(22.35)), 58.2746 - 15 * math.cos(math.radians(22.35))), (128.7883, 47.6135))
        .lineTo(88.6901, 87.3011).threePointArc(back, (114.2301, 112.6707)).close().extrude(8)
    )
    block = cq.Workplane("XY").box(70, 50, 8, centered=False).translate((163.1722, 43.2746, -8))
    channel = cq.Workplane("XY").box(50, 36, 8, centered=False).translate((183.1722, 50.2746, -8))
    s = s.union(block.cut(channel))
    for x, y in ((133.1722, 68.2746), (101.3524, 100.0944), (216.1722, 68.2746)):
        s = s.cut(cq.Workplane("XY").center(x, y).circle(5).extrude(8))
    return s


def hold_down(d: Design = ORIGINAL) -> cq.Workplane:
    """Presses the sheet onto the lower blade, its slot lets it go up by 15 mm ("stand" in the original)."""
    s = cq.Workplane("XY").box(80, 5, 15, centered=False).translate((0, -5, 0))
    s = s.union(cq.Workplane("XY").box(10, 62, 12, centered=False).translate((15, 0, 0)))
    tube = cq.Workplane("XY", origin=(0, 0, -8)).center(20, 74.5).slot2D(35, 20, 90).extrude(20)
    s = s.union(tube).cut(cq.Workplane("XY", origin=(0, 0, -8)).center(20, 74.5).slot2D(25, 10, 90).extrude(20))
    rib1 = cq.Workplane("XY", origin=(0, 0, 4)).moveTo(0, 0).threePointArc((15 * math.sqrt(.5), 15 - 15 * math.sqrt(.5)), (15, 15)).lineTo(15, 0).close().extrude(4)
    m = math.radians(180 + 38)
    rib2 = (
        cq.Workplane("XY", origin=(0, 0, 4)).moveTo(25, 0).lineTo(25, 19).threePointArc((40 + 15 * math.cos(m), 19 + 15 * math.sin(m)), (36.4254, 4.4321))
        .lineTo(52.5, 0).close().extrude(4)
    )
    return s.union(rib1).union(rib2)


def bolt(length: float) -> cq.Workplane:
    """ISO 4762 M10 without the thread: head below z = 0, shank upwards."""
    s = cq.Workplane("XY").circle(5).extrude(length).faces(">Z").chamfer(1.0)
    head = cq.Workplane("XY").circle(8).extrude(-10).faces("<Z").edges().chamfer(.6)
    return s.union(head).cut(cq.Workplane("XY", origin=(0, 0, -10)).polygon(6, 8 / math.cos(math.pi / 6)).extrude(5))


def nut() -> cq.Workplane:
    """ISO 4034 M10 without the thread."""
    s = cq.Workplane("XY").polygon(6, 16 / math.cos(math.pi / 6)).extrude(9.5)
    s = s.intersect(cq.Workplane("XY").circle(9.24).extrude(9.5).edges().chamfer(.9))
    return s.cut(cq.Workplane("XY").circle(5).extrude(9.5))


def washer() -> cq.Workplane:
    """ISO 7090, size 10."""
    return cq.Workplane("XY").circle(10).circle(5.25).extrude(2).faces("|Z").edges("%CIRCLE").chamfer(.25)


PARTS = {"base": base, "lower_blade": lower_blade, "blade": blade, "link": link, "lever": lever, "handle": handle, "hold_down": hold_down}
