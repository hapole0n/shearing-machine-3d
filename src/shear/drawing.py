"""Drawing sheets: projections of a model with hidden lines, dimensions, title block. Written as SVG and as DXF.

One unit of the sheet is one millimetre of paper. Views are placed in first angle projection: the view from the left stands
on the right, the view from above stands below. In the DXF the model has its real size and the dimensions are real
DIMENSION entities, so a CAD program measures them again.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from html import escape
from pathlib import Path

import cadquery as cq
import ezdxf
from OCP.BRepLib import BRepLib
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
from OCP.HLRAlgo import HLRAlgo_Projector
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape

INK, THIN, HIDDEN, CENTRE = "#101418", "#30363c", "#6a727a", "#a03020"
FONT = "Liberation Sans, Arimo, Arial, Helvetica, sans-serif"
TEXT = 3.5                                     # height of the numbers on paper


def num(v: float) -> str:
    """Two decimals at most and no zeros at the end, three only for sizes that come from inches, such as 15.875."""
    k = round(v * 1000)
    s = (f"{v:.3f}" if abs(v * 1000 - k) < .04 and k % 5 == 0 else f"{v:.2f}").rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


@dataclass
class Curve:
    kind: str                                  # line, arc, circle, poly
    points: list[tuple[float, float]]          # line and poly: the points, arc: start, middle, end
    centre: tuple[float, float] = (0.0, 0.0)
    radius: float = 0.0


def _curves(compound) -> list[Curve]:
    if compound is None or compound.IsNull():
        return []
    BRepLib.BuildCurves3d_s(compound)
    out = []
    for e in cq.Shape.cast(compound).Edges():
        a, b = e.startPoint(), e.endPoint()
        kind = e.geomType()
        if kind == "LINE":
            if (b - a).Length > 1e-4:
                out.append(Curve("line", [(a.x, a.y), (b.x, b.y)]))
        elif kind == "CIRCLE":
            c = e._geomAdaptor().Circle()
            p = c.Location()
            m = e.positionAt(.5)
            closed = (b - a).Length < 1e-6
            out.append(Curve("circle" if closed else "arc", [(a.x, a.y), (m.x, m.y), (b.x, b.y)], (p.X(), p.Y()), c.Radius()))
        else:
            pts = [e.positionAt(t / 24) for t in range(25)]
            out.append(Curve("poly", [(p.x, p.y) for p in pts]))
    return out


def project(shape: cq.Shape, normal, right) -> tuple[list[Curve], list[Curve]]:
    """Visible and hidden lines, seen from the side to which `normal` points, `right` goes to the right on paper."""
    algo = HLRBRep_Algo()
    algo.Add(shape.wrapped)
    algo.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(*normal), gp_Dir(*right))))
    algo.Update()
    algo.Hide()
    s = HLRBRep_HLRToShape(algo)
    seen = _curves(s.VCompound()) + _curves(s.OutLineVCompound())
    return seen, _curves(s.HCompound()) + _curves(s.OutLineHCompound())


@dataclass
class View:
    """A projection with its dimensions, all in millimetres of the part."""

    at: tuple[float, float]                    # place on paper of the point (0, 0) of the view
    scale: float
    seen: list[Curve]
    hidden: list[Curve]
    dims: list[dict] = field(default_factory=list)
    centres: list[tuple[float, float, float]] = field(default_factory=list)
    axes: list[tuple[float, float, float, float]] = field(default_factory=list)
    title: str = ""

    @property
    def box(self) -> tuple[float, float, float, float]:
        pts = [p for c in self.seen for p in (c.points if c.kind != "circle" else
               [(c.centre[0] - c.radius, c.centre[1] - c.radius), (c.centre[0] + c.radius, c.centre[1] + c.radius)])]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return min(xs), min(ys), max(xs), max(ys)

    def h(self, a, b, level=1, side="below", text=None):
        """Horizontal dimension between two points, `level` counts the lines away from the view."""
        x0, y0, x1, y1 = self.box
        y = y0 - (level * 8 + 1) / self.scale if side == "below" else y1 + (level * 8 + 1) / self.scale
        self.dims.append({"kind": "h", "a": a, "b": b, "line": y, "text": text})
        return self

    def v(self, a, b, level=1, side="left", text=None):
        x0, y0, x1, y1 = self.box
        x = x0 - (level * 8 + 1) / self.scale if side == "left" else x1 + (level * 8 + 1) / self.scale
        self.dims.append({"kind": "v", "a": a, "b": b, "line": x, "text": text})
        return self

    def aligned(self, a, b, off, text=None):
        """Dimension along the line from a to b, `off` paper millimetres to its left."""
        self.dims.append({"kind": "a", "a": a, "b": b, "line": off / self.scale, "text": text})
        return self

    def hole(self, x, y, d, angle=45.0, reach=9.0, count=1, text=None):
        """Diameter with a leader. The centre gets its cross."""
        self.dims.append({"kind": "d", "a": (x, y), "r": d / 2, "angle": angle, "reach": reach, "text": text or (f"{count} x " if count > 1 else "") + f"\u00d8{num(d)}"})
        return self

    def radius(self, x, y, r, angle, reach=8.0, count=1, text=None):
        """Radius with a leader, `angle` shows from the centre to the arc. reach below 0: the text stands inside."""
        self.dims.append({"kind": "r", "a": (x, y), "r": r, "angle": angle, "reach": reach, "text": text or (f"{count} x " if count > 1 else "") + f"R{num(r)}"})
        return self

    def note(self, x, y, dx, dy, text):
        """Leader from a point to a text, dx and dy on paper."""
        self.dims.append({"kind": "n", "a": (x, y), "dx": dx, "dy": dy, "text": text})
        return self

    def cross(self, *points, r=5.0):
        self.centres += [(x, y, r) for x, y in points]
        return self


class Sheet:
    """A3 or A4 in landscape with frame, title block and views."""

    def __init__(self, number: str, title: str, material: str, mass: float | None, scale: str, size=(420.0, 297.0), rev="2026", notes=(), notes_at=(14.0, 14.0)):
        self.number, self.title, self.material, self.mass, self.scale, self.size, self.rev = number, title, material, mass, scale, size, rev
        self.views: list[View] = []
        self.notes, self.notes_at = list(notes), notes_at
        self.balloons: list[tuple[float, float, float, float, str]] = []
        self.table: list[tuple[str, ...]] = []

    def view(self, shape: cq.Shape, normal, right, at, scale=1.0, title="", hidden=True) -> View:
        seen, hid = project(shape, normal, right)
        v = View(at, scale, seen, hid if hidden else [], title=title)
        self.views.append(v)
        return v

    # ------------------------------------------------------------------------------------------------------------- SVG
    def svg(self) -> str:
        w, h = self.size
        o: list[str] = []

        def line(pts, sw=.18, c=THIN, dash=None):
            d = f' stroke-dasharray="{dash}"' if dash else ""
            o.append(f'<path d="M{" L".join(f"{x:.3f} {h - y:.3f}" for x, y in pts)}" fill="none" stroke="{c}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"{d}/>')

        def text(x, y, s, size=TEXT, anchor="middle", rot=0.0, bold=False, halo=True, c=INK):
            t = f' transform="rotate({-rot:.2f} {x:.3f} {h - y:.3f})"' if rot else ""
            k = f' stroke="#fff" stroke-width="{size * .3:.2f}" paint-order="stroke" stroke-linejoin="round"' if halo else ""
            b = ' font-weight="bold"' if bold else ""
            a = f' text-anchor="{anchor}"' if anchor != "start" else ""
            o.append(f'<text x="{x:.3f}" y="{h - y:.3f}" font-size="{size * 1.38:.2f}" fill="{c}"{a}{b}{k}{t}>{escape(s)}</text>')

        def arrow(x, y, a):
            c, s = math.cos(a), math.sin(a)
            p = [(x, y), (x - 3 * c + .5 * s, y - 3 * s - .5 * c), (x - 3 * c - .5 * s, y - 3 * s + .5 * c)]
            o.append(f'<path d="M{" L".join(f"{u:.3f} {h - q:.3f}" for u, q in p)}Z" fill="{THIN}"/>')

        def curve(c: Curve, v: View, sw, col, dash=None):
            k, (ax, ay) = v.scale, v.at
            q = [(ax + k * x, ay + k * y) for x, y in c.points]
            d = f' stroke-dasharray="{dash}"' if dash else ""
            style = f'fill="none" stroke="{col}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"{d}'
            if c.kind == "circle":
                o.append(f'<circle cx="{ax + k * c.centre[0]:.3f}" cy="{h - ay - k * c.centre[1]:.3f}" r="{k * c.radius:.3f}" {style}/>')
            elif c.kind == "arc":
                (x0, y0), (xm, ym), (x1, y1) = q
                cx, cy = ax + k * c.centre[0], ay + k * c.centre[1]
                ccw = lambda p, r: (math.atan2(r[1] - cy, r[0] - cx) - math.atan2(p[1] - cy, p[0] - cx)) % (2 * math.pi)  # noqa: E731, B023
                sweep = ccw(q[0], q[2])
                if ccw(q[0], q[1]) > sweep:
                    sweep, flag = 2 * math.pi - sweep, 1
                else:
                    flag = 0
                o.append(f'<path d="M{x0:.3f} {h - y0:.3f}A{k * c.radius:.3f} {k * c.radius:.3f} 0 {int(sweep > math.pi)} {flag} {x1:.3f} {h - y1:.3f}" {style}/>')
            else:
                line(q, sw, col, dash)

        o.append(f'<rect width="{w}" height="{h}" fill="#fff"/>')
        for v in self.views:
            for c in v.hidden:
                curve(c, v, .18, HIDDEN, "2 1")
        for v in self.views:
            for c in v.seen:
                curve(c, v, .5, INK)
        for v in self.views:
            self._dims(v, line, text, arrow)
        for x, y, bx, by, t in self.balloons:
            line([(x, y), (bx, by)], .18)
            o.append(f'<circle cx="{x:.2f}" cy="{h - y:.2f}" r=".6" fill="{THIN}"/><circle cx="{bx:.2f}" cy="{h - by:.2f}" r="4.4" fill="#fff" stroke="{INK}" stroke-width=".35"/>')
            text(bx, by - 1.6, t, 3.5, halo=False)
        self._frame(line, text, o)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}" font-family="{FONT}">\n' + "\n".join(o) + "\n</svg>\n")

    def _dims(self, v: View, line, text, arrow):
        k, (ax, ay) = v.scale, v.at
        P = lambda p: (ax + k * p[0], ay + k * p[1])  # noqa: E731
        for x, y, r in v.centres:
            cx, cy = P((x, y))
            q = r * k + 2
            line([(cx - q, cy), (cx + q, cy)], .13, CENTRE, "4 .8 .8 .8")
            line([(cx, cy - q), (cx, cy + q)], .13, CENTRE, "4 .8 .8 .8")
        for x0, y0, x1, y1 in v.axes:
            line([P((x0, y0)), P((x1, y1))], .13, CENTRE, "6 1 1 1")
        for d in v.dims:
            a = P(d["a"])
            if d["kind"] in "hva":
                b = P(d["b"])
                if d["kind"] == "h":
                    n = (0.0, 1.0)
                    y = ay + k * d["line"]
                    p, q = (a[0], y), (b[0], y)
                elif d["kind"] == "v":
                    n = (1.0, 0.0)
                    x = ax + k * d["line"]
                    p, q = (x, a[1]), (x, b[1])
                else:
                    t = math.atan2(b[1] - a[1], b[0] - a[0])
                    n = (-math.sin(t), math.cos(t))
                    off = k * d["line"]
                    p, q = (a[0] + n[0] * off, a[1] + n[1] * off), (b[0] + n[0] * off, b[1] + n[1] * off)
                for s, e in ((a, p), (b, q)):
                    g = math.dist(s, e)
                    if g > 1.2:
                        u = ((e[0] - s[0]) / g, (e[1] - s[1]) / g)
                        line([(s[0] + u[0] * .8, s[1] + u[1] * .8), (e[0] + u[0] * 1.5, e[1] + u[1] * 1.5)])
                size = math.dist(p, q)
                t = math.atan2(q[1] - p[1], q[0] - p[0])
                word = d["text"] or num(size / k)
                wide = len(word) * TEXT * .72
                if size > 8:
                    line([p, q])
                    arrow(*q, t)
                    arrow(*p, t + math.pi)
                else:
                    c, s = math.cos(t), math.sin(t)
                    line([(p[0] - 6 * c, p[1] - 6 * s), (q[0] + 6 * c, q[1] + 6 * s)])
                    arrow(*p, t)
                    arrow(*q, t + math.pi)
                deg = math.degrees(t)
                deg = deg - 180 if deg > 90.01 else deg + 180 if deg <= -89.99 else deg
                r = math.radians(deg)
                m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
                if size < wide + 1:                          # no room between the arrows: next to the line
                    far = size / 2 + 6 + wide / 2
                    m = (m[0] + far * math.cos(r), m[1] + far * math.sin(r))
                    if size <= 8:
                        line([(m[0] - far * math.cos(r), m[1] - far * math.sin(r)), (m[0] + wide / 2 * math.cos(r), m[1] + wide / 2 * math.sin(r))])
                    else:
                        line([(m[0] - (wide / 2 + 6) * math.cos(r), m[1] - (wide / 2 + 6) * math.sin(r)), (m[0] + wide / 2 * math.cos(r), m[1] + wide / 2 * math.sin(r))])
                text(m[0] - math.sin(r), m[1] + math.cos(r), word, rot=deg)
            elif d["kind"] in "dr":
                t = math.radians(d["angle"])
                c, s = math.cos(t), math.sin(t)
                e = (a[0] + k * d["r"] * c, a[1] + k * d["r"] * s)
                g = (e[0] + d["reach"] * c, e[1] + d["reach"] * s)
                wide = len(d["text"]) * TEXT * .72
                right = c >= -1e-9
                f = (g[0] + (wide + 1 if right else -wide - 1), g[1])
                line([e, g, f])
                arrow(*e, t + math.pi if d["reach"] > 0 else t)
                text(g[0] + (.8 if right else -.8), g[1] + 1, d["text"], anchor="start" if right else "end")
            else:
                g = (a[0] + d["dx"], a[1] + d["dy"])
                rows = d["text"].split("\n")
                wide = max(len(q) for q in rows) * TEXT * .66
                right = d["dx"] >= 0
                line([a, g, (g[0] + (wide if right else -wide), g[1])])
                arrow(*a, math.atan2(-d["dy"], -d["dx"]))
                for i, q in enumerate(reversed(rows)):
                    text(g[0] + (.8 if right else -.8), g[1] + 1 + i * 5, q, anchor="start" if right else "end")
        if v.title:
            x0, y0, x1, y1 = v.box
            top = max([y1] + [d["line"] for d in v.dims if d["kind"] == "h"])
            text(ax + k * (x0 + x1) / 2, ay + k * top + (5 if top == y1 else 9), v.title, 3.5, bold=True)

    def _frame(self, line, text, o):
        w, h = self.size
        line([(10, 10), (w - 10, 10), (w - 10, h - 10), (10, h - 10), (10, 10)], .7, INK)
        x = w - 10 - 180
        line([(x, 10), (x, 46), (w - 10, 46)], .5, INK)
        for a, b in (((x, 34), (w - 10, 34)), ((x, 22), (w - 10, 22)), ((x + 110, 34), (x + 110, 10)), ((x + 60, 34), (x + 60, 10)), ((x + 145, 46), (x + 145, 10))):
            line([a, b], .25, INK)
        cells = [
            (x, 42.4, "shearing-machine-3d", self.title, 5.0), (x + 145, 42.4, "Sheet", self.number, 5.0), (x, 30.6, "Material", self.material, 3.2),
            (x + 60, 30.6, "Mass", f"{self.mass:.3f} kg" if self.mass else "see list", 3.2), (x + 110, 30.6, "Scale", self.scale, 3.2),
            (x + 145, 30.6, "Design", self.rev, 3.2), (x, 18.6, "Drawn after", "design of 2025, corrected", 3.2), (x + 60, 18.6, "Unit", "mm", 3.2),
            (x + 110, 18.6, "Date", "01.01.2027", 3.2),
        ]
        for a, b, small, big, size in cells:
            text(a + 2, b, small, 1.9, "start", halo=False, c=HIDDEN)
            text(a + 2, b - (6.6 if size > 4 else 5.6), big, size, "start", halo=False, bold=size > 4)
        # symbol of the first angle projection: the cone seen from the left stands on the right
        a, b = x + 156, 16.0
        line([(a - 5, b - 1.8), (a + 3, b - 3.2), (a + 3, b + 3.2), (a - 5, b + 1.8), (a - 5, b - 1.8)], .3, INK)
        for r in (1.8, 3.2):
            o.append(f'<circle cx="{a + 11}" cy="{h - b}" r="{r}" fill="none" stroke="{INK}" stroke-width=".3"/>')
        line([(a - 7, b), (a + 5, b)], .13, CENTRE, "3 .7 .7 .7")
        line([(a + 6.5, b), (a + 15.5, b)], .13, CENTRE, "3 .7 .7 .7")
        line([(a + 11, b - 4.5), (a + 11, b + 4.5)], .13, CENTRE, "3 .7 .7 .7")
        for i, t in enumerate(reversed(self.notes)):
            text(self.notes_at[0], self.notes_at[1] + i * 5.4, t, 3.2, "start", halo=False)
        if self.table:
            wide = [12, 58, 20, 52, 24]
            top = 46 + 7 * len(self.table)
            for i, row in enumerate(self.table):
                yy = top - 7 * (i + 1)
                line([(x, yy + 7), (w - 10, yy + 7)], .25 if i > 1 else .5, INK)
                xx = x
                for c, cw in zip(row, wide, strict=False):
                    text(xx + 2, yy + 2, c, 3.0, "start", halo=False, bold=i == 0)
                    xx += cw
            line([(x, 46), (x, top)], .5, INK)
            xx = x
            for cw in wide[:-1]:
                xx += cw
                line([(xx, 46), (xx, top)], .18, INK)

    # ------------------------------------------------------------------------------------------------------------- DXF
    def dxf(self, path: str | Path) -> Path:
        """The views in their real size, dimensions as DIMENSION entities. Layers: visible, hidden, centre, dimensions, text."""
        doc = ezdxf.new("R2010", setup=True)
        doc.units = ezdxf.units.MM
        for name, colour, kind, weight in (("visible", 7, "CONTINUOUS", 50), ("hidden", 8, "DASHED", 18), ("centre", 1, "CENTER", 13), ("dimensions", 5, "CONTINUOUS", 18), ("text", 7, "CONTINUOUS", 18)):
            doc.layers.add(name, color=colour, linetype=kind, lineweight=weight)
        msp = doc.modelspace()
        s0 = self.views[0].scale
        for v in self.views:
            ox, oy = v.at[0] / s0, v.at[1] / s0
            f = v.scale / s0                                 # a detail may be drawn larger than the first view
            for curves, layer in ((v.seen, "visible"), (v.hidden, "hidden")):
                at = {"layer": layer}
                for c in curves:
                    q = [(ox + f * x, oy + f * y) for x, y in c.points]
                    m = (ox + f * c.centre[0], oy + f * c.centre[1])
                    if c.kind == "line":
                        msp.add_line(*q, dxfattribs=at)
                    elif c.kind == "circle":
                        msp.add_circle(m, f * c.radius, dxfattribs=at)
                    elif c.kind == "arc":
                        a = [math.degrees(math.atan2(y - m[1], x - m[0])) for x, y in q]
                        turned = (a[1] - a[0]) % 360 > (a[2] - a[0]) % 360
                        msp.add_arc(m, f * c.radius, *((a[2], a[0]) if turned else (a[0], a[2])), dxfattribs=at)
                    else:
                        msp.add_lwpolyline(q, dxfattribs=at)
            for x, y, r in v.centres:
                q = r + 3
                msp.add_line((ox + f * (x - q), oy + f * y), (ox + f * (x + q), oy + f * y), dxfattribs={"layer": "centre"})
                msp.add_line((ox + f * x, oy + f * (y - q)), (ox + f * x, oy + f * (y + q)), dxfattribs={"layer": "centre"})
            style = {"dimtxt": TEXT / s0, "dimasz": 3 / s0, "dimexe": 1.5 / s0, "dimexo": .8 / s0, "dimgap": 1 / s0, "dimtad": 1, "dimlfac": 1 / f, "dimdec": 2, "dimzin": 8, "dimdsep": ord(".")}
            at = {"layer": "dimensions"}
            for d in v.dims:
                a = (ox + f * d["a"][0], oy + f * d["a"][1])
                if d["kind"] in "hva":
                    b = (ox + f * d["b"][0], oy + f * d["b"][1])
                    word = d["text"] or "<>"
                    if d["kind"] == "h":
                        q = msp.add_linear_dim((a[0], oy + f * d["line"]), a, b, text=word, override=style, dxfattribs=at)
                    elif d["kind"] == "v":
                        q = msp.add_linear_dim((ox + f * d["line"], a[1]), a, b, angle=90, text=word, override=style, dxfattribs=at)
                    else:
                        q = msp.add_aligned_dim(a, b, f * d["line"], text=word, override=style, dxfattribs=at)
                    q.render()
                elif d["kind"] in "dr":
                    r, reach = f * d["r"], abs(d["reach"]) / s0
                    t = math.radians(d["angle"])
                    spot = (a[0] + (r + reach) * math.cos(t), a[1] + (r + reach) * math.sin(t))
                    make = msp.add_diameter_dim if d["kind"] == "d" else msp.add_radius_dim
                    make(a, radius=r, angle=d["angle"], location=spot, text=d["text"], override=style, dxfattribs=at).render()
                else:
                    g = (a[0] + d["dx"] / s0, a[1] + d["dy"] / s0)
                    msp.add_line(a, g, dxfattribs=at)
                    msp.add_mtext(d["text"], dxfattribs={"layer": "text", "char_height": TEXT / s0, "insert": g, "attachment_point": 7 if d["dx"] >= 0 else 9})
        msp.add_mtext(f"{self.number} {self.title}\n{self.material}\nshearing-machine-3d, design {self.rev}, unit mm",
                      dxfattribs={"layer": "text", "char_height": TEXT / s0, "insert": (0, 0), "attachment_point": 1})
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        doc.saveas(path)
        return path
