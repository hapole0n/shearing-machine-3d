"""The eight drawing sheets of the corrected design. Every number on them comes from the points of the model."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from . import linkage as lk
from . import parts
from .assembly import MATERIAL, bill, machine
from .drawing import Sheet
from .parts import CORRECTED, PLATE, Design

X, Y, Z, _X, _Y, _Z = (1, 0, 0), (0, 1, 0), (0, 0, 1), (-1, 0, 0), (0, -1, 0), (0, 0, -1)
A4 = (297.0, 210.0)
GENERAL = ("Edges without a note: broken 0.2 x 45\u00b0", "Tolerances not given: ISO 2768-m")


def _mass(name: str, d: Design) -> float:
    return parts.PARTS[name](d).val().Volume() * MATERIAL[name][1] * 1e-6


def _sheet(number, title, name, d, scale, size=(420.0, 297.0), notes=(), notes_at=(14.0, 14.0)):
    return Sheet(number, title, MATERIAL[name][0], _mass(name, d), scale, size, d.name, (*notes, *GENERAL), notes_at)


def base(d: Design = CORRECTED) -> Sheet:
    s = _sheet("1 / 8", "Base", "base", d, "1:2", notes=(f"Pocket for the lower blade: {4.7541 + d.pocket_extra:.2f} deep, {d.pocket_length:g} long, 40 high",
                      "Radii without a number: R10, also the lower edge between the feet"), notes_at=(234.0, 54.0))
    p, k = parts.base(d).val(), .5
    ground, top, table = -39.8649, 148.0751, 38.0751
    v = s.view(p, X, _Z, (172, 156), k, "Front")
    v.h((-250, ground), (0, ground), 3).h((-250, ground), (-200, ground)).h((-50, ground), (0, ground)).h((-225, ground), (-25, ground), 2)
    v.v((-250, ground), (-250, top), 3).v((-250, ground), (-250, table), 2).v((-250, ground), (-250, -31.9249))
    v.h((-140, 58.0751), (0, table), 1, "above", "140").h((-40, 123.0751), (0, table), 2, "above").h((-65, 123.0751), (0, table), 3, "above").h((-100, 123.0751), (0, table), 4, "above").h((-128, 68.0751), (0, table), 5, "above")
    v.h((-155, 58.0751), (-128, 68.0751), 2, "above").h((-170, table), (-140, 58.0751), 3, "above").note(-225, 123.0751, -4, 6, "50 x 45\u00b0")
    v.v((0, table), (-40, 58.0751), 1, "right").v((0, ground), (-50.2619, 13.0751), 2, "right").v((0, ground), (-155, 58.0751), 3, "right").v((0, ground), (-128, 68.0751), 4, "right").v((0, ground), (-65, 123.0751), 5, "right")
    v.hole(-155, 58.0751, 10, 215, 14).hole(-100, 123.0751, 10, 135, 6, 3)
    v.radius(-189.6447, 123.0751, 25, 112, 9, 3).cross((-65, 123.0751), (-100, 123.0751), (-128, 68.0751), (-155, 58.0751), (-50.2619, 13.0751), (-100.2619, 13.0751))
    v.h((-100.2619, 13.0751), (-50.2619, 13.0751), 4).h((-50.2619, 13.0751), (0, ground), 4).hole(-100.2619, 13.0751, 10, 220, 10, 2)
    q = s.view(p, Z, X, (250, 156), k, "From the left")
    q.h((85.0156, ground), (180.8906, ground), 2).h((105.0156, ground), (160.8906, ground)).h((100.8906, top), (116.7656, top), 1, "above").h((125.0156, -10), (140.8906, -10), 3)
    q.h((100.8906, top), (125.0156, 14.1196), 2, "above").radius(126.7656, 48.0158, 25.875, 180, 10).radius(115.0156, 12.2593, 25.875, 35, 12)
    q.h((85.0156, ground), (105.0156, ground)).h((85.0156, ground), (100.8906, 48.0158), 4).v((85.0156, ground), (100.8906, 48.0158), 1).v((180.8906, ground), (140.8906, 12.2593), 1, "right")
    u = s.view(p, Y, _Z, (172, 128), k, "")
    u.hole(-225, -160.8906, 10, 235, 8, 4).cross((-225, -105.0156), (-225, -160.8906), (-25, -105.0156), (-25, -160.8906))
    u.v((0, -132.7456 if d.pocket_extra else -129.7697), (0, -140.8906), 1, "right")
    return s


def blade(d: Design = CORRECTED) -> Sheet:
    s = _sheet("3 / 8", "Upper blade", "blade", d, "1:1", A4, ("Edge R300 ground, not broken", "Relieved by 5\u00b0 behind the edge"))
    p = parts.blade(d).val()
    v = s.view(p, Z, X, (-2, 92), 1.0, "Front")
    v.h((45.256, 52.8117), (215.256, 52.8117), 3, "above").h((45.256, 52.8117), (60.256, 39.2051), 1, "above").h((45.256, 52.8117), (90.256, 39.2051), 2, "above").h((200.256, 37.8117), (215.256, 52.8117), 1, "above")
    v.h((45.256, 37.8117), (110.256, 22.8117)).h((110.256, 12.8117), (215.256, 22.8117), 1)
    v.v((60.256, 39.2051), (45.256, 52.8117), 1).v((60.256, 22.8117), (45.256, 52.8117), 2).v((110.256, 12.8117), (45.256, 52.8117), 3)
    v.v((200.256, 37.8117), (215.256, 52.8117), 1, "right").v((215.256, 22.8117), (215.256, 52.8117), 2, "right")
    v.hole(90.256, 39.2051, 10, 25, 12, 3).radius(60.256, 37.8117, 15, 215, 9).radius(134.7562, 311.8095, 300, 278, 14)
    v.cross((60.256, 39.2051), (90.256, 39.2051), (200.256, 37.8117))
    q = s.view(p, _X, Z, (258, 92), 1.0, "From the left")
    q.h((0, 52.8117), (PLATE, 52.8117), 1, "above")
    q.note(4, 12.2, 9, -8, "5\u00b0")
    return s


def lower_blade(d: Design = CORRECTED) -> Sheet:
    s = _sheet("2 / 8", "Lower blade", "lower_blade", d, "1:1", A4, ("Upper edge ground, not broken",))
    p = parts.lower_blade(d).val()
    v = s.view(p, Z, X, (36, 118), 1.0, "Front")
    v.h((2.107, -32.3359), (122.107, -32.3359), 3).h((2.107, -32.3359), (37.107, -17.3359), 1).h((37.107, -17.3359), (87.107, -17.3359), 2)
    v.v((2.107, -32.3359), (2.107, 12.6641), 2).v((2.107, -32.3359), (37.107, -17.3359), 1).hole(87.107, -17.3359, 10, 40, 9, 2).cross((37.107, -17.3359), (87.107, -17.3359))
    q = s.view(p, _X, Z, (205, 118), 1.0, "From the left")
    q.h((0, -32.3359), (PLATE, -32.3359)).note(4, 12.3, 18, 1, "5\u00b0")
    return s


def link(d: Design = CORRECTED) -> Sheet:
    s = _sheet("4 / 8", "Link", "link", d, "1:1", A4, (f"Holes {lk.Linkage(d).link:.2f} apart, in 2025 it was 49.75",))
    p = parts.link(d).val()
    a = math.radians(90 - d.link_angle)
    c = (14.4384, 3.2603)
    far = (c[0] + 65 * math.cos(a), c[1] + 65 * math.sin(a))
    v = s.view(p, Z, X, (70, 92), 1.0, "Front", hidden=False)
    v.aligned((c[0], c[1] + 65), far, 24).v((c[0] - 15, c[1] + 50), (c[0] - 15, c[1] + 80), 1, "left", "30")
    v.radius(*c, 80, 58, 9).radius(*c, 50, 75, -22).radius(*far, 15, 300, 8, 2).hole(*far, 10, 20, 18, 2).cross((c[0], c[1] + 65), far, r=5)
    v.axes += [(c[0], c[1], c[0], c[1] + 55), (c[0], c[1], c[0] + 55 * math.cos(a), c[1] + 55 * math.sin(a))]
    v.note(c[0] + 26 * math.sin(math.radians(d.link_angle / 2)), c[1] + 26 * math.cos(math.radians(d.link_angle / 2)), 24, -10, f"{d.link_angle:g}\u00b0 between the holes")
    q = s.view(p, _X, Z, (215, 92), 1.0, "From the left", hidden=False)
    q.h((0, q.box[1]), (PLATE, q.box[1]))
    return s


def lever(d: Design = CORRECTED) -> Sheet:
    s = _sheet("5 / 8", "Lever with channel", "lever", d, "1:1", A4, (f"Upper R15 begins {233.1722 - 139.4897:.2f} from the right end,", f"lower R15 {233.1722 - 139.3402:.2f}"))
    p = parts.lever(d).val()
    v = s.view(p, Z, X, (-44, 42), 1.0, "Front")
    y0, y1 = 43.2746, 93.2746
    v.h((101.3524, 100.0944), (133.1722, 68.2746), 1).h((133.1722, 68.2746), (216.1722, 68.2746), 1).h((216.1722, 68.2746), (233.1722, y0), 1)
    v.h((163.1722, y0), (233.1722, y0), 2).h((183.1722, 50.2746), (233.1722, y0), 3)
    v.v((101.3524, 100.0944), (133.1722, 68.2746), 1).v((233.1722, y0), (233.1722, y1), 3, "right").v((233.1722, y0), (216.1722, 68.2746), 2, "right").v((233.1722, 50.2746), (233.1722, 86.2746), 1, "right")
    v.radius(101.3524, 100.0944, 18, 160, 9).radius(139.4897, 108.2746, 15, 246, -9).radius(139.3402, 58.2746, 15, 248, -10)
    v.hole(133.1722, 68.2746, 10, 25, 14, 3).cross((101.3524, 100.0944), (133.1722, 68.2746), (216.1722, 68.2746))
    q = s.view(p, _X, Z, (250, 42), 1.0, "From the left")
    q.h((-8, y0), (8, y0), 2).h((0, y0), (8, y0), 1).v((-8, y0), (-8, 50.2746), 1, "left")
    return s


def handle(d: Design = CORRECTED) -> Sheet:
    s = _sheet("6 / 8", "Handle", "handle", d, "1:2", A4, ("Flat bar, 1 3/8 x 3/8 inch",))
    p = parts.handle(d).val()
    v = s.view(p, Z, X, (40, 130), .5, "Front")
    v.h((0, 0), (300, 0), 2).h((0, 0), (17, 17.465)).v((0, 0), (0, 34.93), 1).v((0, 0), (17, 17.465), 2).hole(17, 17.465, 10, 30, 12).cross((17, 17.465))
    q = s.view(p, _X, Z, (225, 130), .5, "From the left")
    q.h((0, 0), (9.525, 0))
    return s


def hold_down(d: Design = CORRECTED) -> Sheet:
    s = _sheet("7 / 8", "Hold-down", "hold_down", d, "1:1", A4, ("Ribs 4 thick, 4 from the flat side",))
    p = parts.hold_down(d).val()
    v = s.view(p, Z, X, (62, 82), 1.0, "Front")
    v.h((0, -5), (80, -5), 3).h((0, -5), (15, 0), 1).h((15, 0), (25, 0), 1).h((0, -5), (20, 67), 2).h((52.5, 0), (80, -5), 2).v((80, 0), (25, 19), 1, "right").v((0, -5), (0, 0), 1).v((0, -5), (20, 67), 2).v((20, 67), (20, 82), 1, "right").v((80, -5), (20, 92), 3, "right")
    v.radius(20, 82, 10, 150, 9, 2).radius(20, 82, 5, 20, 15, 2).radius(0, 15, 15, 315, -9).radius(40, 19, 15, 215, -8).cross((20, 67), (20, 82))
    q = s.view(p, _X, Z, (200, 82), 1.0, "From the left")
    q.h((0, -5), (15, -5), 1).h((0, 58), (12, 58), 2, "below").h((-8, 92), (12, 92), 1, "above").h((4, 0), (8, 0), 3, "below")
    return s


def assembly(d: Design = CORRECTED) -> Sheet:
    """The machine with the handle at -10 degrees, with numbers and the bill of materials."""
    import cadquery as cq

    lever = math.radians(lk.RANGE[0])
    items = machine(d, lever)
    rows = bill(items)
    s = Sheet("8 / 8", "Assembly", "see list", sum(r["mass_kg"] for r in rows), "1:2", (420.0, 297.0), d.name, ("Drawn with the handle at -10\u00b0, blades closed",))
    whole = cq.Compound.makeCompound([i.shape for i in items])
    m = lk.Linkage(d)
    pose = m.pose(lever)
    ox, oy = 166.0, 152.0
    v = s.view(whole, X, _Z, (ox, oy), .5, "", hidden=False)
    right = v.box[2]
    end = max((p for c in v.seen for p in c.points), key=lambda p: p[1])
    v.h((-250, -39.8649), (0, -39.8649), 1)
    v.v((-250, -39.8649), end, 2).v((-250, -39.8649), (-250, 148.0751), 1, "left")
    bolt = lk.turn(lk.HANDLE_BOLT, lk.LEVER_PIVOT, lever)
    v.cross(*((float(x), float(z)) for x, z in (lk.BLADE_PIVOT, lk.LEVER_PIVOT, pose.top, pose.low, bolt)))
    link = (pose.top + pose.low) / 2 + np.array((9.0, 5.0))
    grip = m.handle_point(200, lever)
    hub = lk.turn(np.array((12.0, 140.0)), lk.LEVER_PIVOT, lever)
    spots = {"Base": ((-215, 90), (-262, 190)), "Upper blade": ((-50, 58), (72, 48)), "Lower blade": ((-20, 40), (72, 14)), "Link": (link, (72, 82)), "Lever with channel": (hub, (-6, 208)),
             "Handle": (grip, (grip[0] - 30, grip[1] + 62)), "Hold-down": ((-101, 72), (-190, 204)), "Bolt": (bolt, (32, 220)), "Washer": ((-128, 77.4), (-226, 200))}
    s.table = [("No", "Part", "Pieces", "Material", "Mass, kg")]
    for i, r in enumerate(rows, 1):
        s.table.append((str(i), r["part"], str(r["count"]), r["material"], f"{r['mass_kg']:.3f}"))
        for k, (a, b) in spots.items():
            if r["part"].startswith(k) and not r["part"].endswith(f"x {d.long_bolt}"):
                s.balloons.append((ox + .5 * float(a[0]), oy + .5 * float(a[1]), ox + .5 * float(b[0]), oy + .5 * float(b[1]), str(i)))
    side = ox + .5 * right - 22
    s.view(whole, Z, X, (side, oy), .5, "", hidden=False)
    # the nuts are at the back, only the second view shows them
    number = next(str(i) for i, r in enumerate(rows, 1) if r["part"].startswith("Nut"))
    s.balloons.append((side + .5 * 96, oy + .5 * float(lk.BLADE_PIVOT[1]), side + 22, oy + 18, number))
    s.notes.append(f"Length in this position: {right + 250:.0f} mm")
    return s


SHEETS = {"base": base, "lower_blade": lower_blade, "blade": blade, "link": link, "lever": lever, "handle": handle, "hold_down": hold_down, "assembly": assembly}


def save(folder: Path, d: Design = CORRECTED, only: list[str] | None = None) -> list[Path]:
    out = []
    for i, (name, make) in enumerate(SHEETS.items(), 1):
        if only and name not in only:
            continue
        s = make(d)
        f = folder / f"{i}_{name}.svg"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(s.svg(), encoding="utf-8", newline="\n")
        out += [f, s.dxf(folder / f"{i}_{name}.dxf")]
    return out
