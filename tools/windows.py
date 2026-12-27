"""Puts the finished frames into the windows of a desktop from 1995 and draws the charts.

python tools/windows.py FRAMES [banner cut both explode stills charts sheets original mp4 ...]     FRAMES holds hero/, explode/, both/, stills/
"""
from __future__ import annotations

import json
import math
import sys
from functools import cache
from pathlib import Path

import matplotlib.pyplot  # noqa: F401, before cadquery: both bring a libexpat, the one of the system has to come first
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools"), str(ROOT / "tools/style")]
import okna as o  # noqa: E402
import ostre  # noqa: E402
from films import COUNT, EXPLODE, FILM_SHEET, FPS, REST, TURN, hero  # noqa: E402
from okna import Box  # noqa: E402
from ostre import Ostry  # noqa: E402

from shear import cutting  # noqa: E402
from shear import linkage as lk  # noqa: E402

ASSETS = ROOT / "docs/assets"
LAST = COUNT - REST
NAVY, RED, GREY, INK = (0, 0, 128), (200, 30, 30), (128, 128, 128), (0, 0, 0)


def font(size, bold=False):
    return ImageFont.truetype(str(o.FONTS / f"LiberationSans-{'Bold' if bold else 'Regular'}.ttf"), size)


@cache
def curve() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Lever angle, force on the handle and parted share for the sheet of the film."""
    q = cutting.stroke(lk.Linkage(), FILM_SHEET, 441)
    return np.degrees([a.lever for a in q]), np.array([a.hand for a in q]), np.array([a.cut for a in q])


def lever_at(i: int) -> float:
    return hero(min(i, LAST))["lever"]


def chart(w: int, h: int, lever: float, cutting_now: bool, from_=26.0, to=-11.0) -> Image.Image:
    """Force on the handle over the angle, drawn up to the present angle. On the way up there is no force. w and h in units."""
    k = 4
    im = Image.new("RGB", (w * k, h * k), "white")
    d = ImageDraw.Draw(im)
    f, fb = font(11 * k), font(12 * k, True)
    x0, x1, y0, y1 = 34 * k, (w - 10) * k, (h - 34) * k, 22 * k
    a, force, _ = curve()
    X = lambda q: x0 + (from_ - q) / (from_ - to) * (x1 - x0)  # noqa: E731
    Y = lambda q: y0 - q / 260 * (y0 - y1)  # noqa: E731
    for v in (0, 50, 100, 150, 200, 250):
        d.line([(x0, Y(v)), (x1, Y(v))], fill=(214, 214, 214), width=k // 2)
        d.text((x0 - 5 * k, Y(v)), str(v), font=f, fill=INK, anchor="rm")
    for v in (20, 10, 0, -10):
        d.line([(X(v), y0), (X(v), y0 + 4 * k)], fill=INK, width=k // 2)
        d.text((X(v), y0 + 5 * k), f"{v}\u00b0", font=f, fill=INK, anchor="ma")
    d.line([(x0, y1), (x0, y0), (x1, y0)], fill=INK, width=k)
    d.line([(x0, Y(250)), (x1, Y(250))], fill=RED, width=k)
    d.text((x1, Y(250) - 3 * k), "one arm, 250 N", font=f, fill=RED, anchor="rs")
    d.text((x0 + 3 * k, 4 * k), "N on the handle", font=fb, fill=INK)
    d.text(((x0 + x1) / 2, (h - 3) * k), "lever goes down", font=f, fill=INK, anchor="ms")
    faint = [(X(p), Y(q)) for p, q in zip(a, force, strict=True) if from_ >= p >= to]
    d.line(faint, fill=(196, 200, 226), width=k)
    done = [(X(p), Y(q)) for p, q in zip(a, force, strict=True) if from_ >= p >= lever] if cutting_now else [(X(lever), y0)]
    if len(done) > 1:
        d.polygon([(done[0][0], y0), *done, (done[-1][0], y0)], fill=(222, 226, 246))
        for v in (50, 100, 150, 200):
            d.line([(x0, Y(v)), (done[-1][0], Y(v))], fill=(206, 210, 230), width=k // 2)
        d.line(done, fill=NAVY, width=2 * k, joint="curve")
        d.line([(x0, y1), (x0, y0), (x1, y0)], fill=INK, width=k)
    px, py = done[-1]
    r = 4 * k
    d.ellipse([px - r, py - r, px + r, py + r], fill=NAVY, outline="white", width=k)
    return im.resize((2 * w, 2 * h), Image.LANCZOS)


def picture(folder: Path, i: int, w: int, h: int, cx=.5, cy=.5, zoom=1.0) -> Image.Image:
    return ostre.kadr(Image.open(folder / f"{i:03}.png"), w, h, cx, cy, zoom)


def clock(i: int) -> str:
    return f"00:{i / FPS:04.1f}"


def text_window(s: Ostry, x, y, w, h):
    c = s.window(x, y, w, h, "shearing-machine-3d", "shear", menu=["File", "View", "Help"], status=["CAD in 3D, 2025", "calculated, not tested"])
    s.text(c.x + 9, c.y + 2, "Lever shear", "h1s", NAVY)
    s.lines(c.x + 10, c.y + 42, ["Cuts sheet metal. Models,", "drawings, motion and force."], "lead", step=18)
    for i, (ik, t) in enumerate([("shear", "31 pieces, 7.7 kg"), ("folder", "STEP, STL, DXF and drawings"), ("warning", "in 2025 it could not cut")]):
        s.icon(ik, c.x + 10, c.b - 62 + i * 20, 16)
        s.text(c.x + 33, c.b - 60 + i * 20, t, "ui")


def banner(frames: Path):
    out = []
    pw, ph = Ostry.picture_size(340, 246)
    for i in range(0, COUNT):
        j = min(i, LAST)
        s = Ostry(840, 280)
        text_window(s, 6, 4, 236, 244)
        s.player(246, 3, 340, 246, "cut.avi", "camera", picture(frames / "hero", j, pw, ph, cy=.85), i / (COUNT - 1), clock(i))
        c = s.window(590, 4, 244, 244, "handle.xls", "chart", active=False, status=["aluminium 1.5 mm", f"{lever_at(j):.0f}\u00b0"])
        b = Box(c.x + 1, c.y + 1, c.w - 2, c.h - 2)
        s.foto(b, chart(b.w, b.h, lever_at(j), i >= TURN))
        s.taskbar([("shear", "Lever shear"), ("camera", "cut.avi"), ("chart", "handle.xls")], "26.12.2026", active=1)
        out.append(s.gotowa())
    ms = [1000 // FPS] * COUNT
    ms[-1] = 1400
    print("banner", ostre.zapisz(out, ASSETS / "banner.webp", ms, quality=80) // 1000, "kB")
    Image.fromarray(out[TURN + 24]).save(frames / "banner_check.png")


def cut(frames: Path):
    """The second half of the film, large, with the numbers of every moment."""
    out, first = [], TURN - 6
    m = lk.Linkage()
    for i in range(first, COUNT):
        j = min(i, LAST)
        a = lever_at(j)
        q = cutting.load(m, math.radians(max(a, 24.0) if i < TURN else a), FILM_SHEET)   # no force while the handle goes up
        s = Ostry(840, 400)
        s.player(6, 4, 496, 379 + 17, "the_cut.avi", "camera", picture(frames / "hero", j, 486, 343), (i - first) / (COUNT - 1 - first), clock(i - first))
        c = s.window(508, 4, 326, 232, "force on the handle", "chart")
        b = Box(c.x + 1, c.y + 1, c.w - 2, c.h - 2)
        s.foto(b, chart(b.w, b.h, a, i >= TURN))
        c = s.window(508, 242, 326, 158, "this moment", "info", active=False)
        rows = [("Lever", f"{a:.1f}\u00b0"), ("Force on the sheet", f"{q.force:.0f} N"), ("Force on the handle", f"{q.hand:.0f} N"), ("Sheet parted", f"{100 * q.cut:.0f} %")]
        for n, (t, v) in enumerate(rows):
            y = c.y + 6 + n * 31
            s.text(c.x + 8, y + 5, t, "lead")
            bb = Box(c.r - 118, y, 110, 26)
            s.sunken(bb, (0, 0, 0))
            s.text(bb.r - 7, y + 3, v.replace("\u00b0", ""), "term2", o.GREEN, size=22, anchor="ra")
        out.append(s.gotowa())
    ms = [1000 // FPS] * len(out)
    ms[-1] = 1600
    print("cut", ostre.zapisz(out, ASSETS / "cut.webp", ms, quality=80) // 1000, "kB")
    Image.fromarray(out[40]).save(frames / "cut_check.png")


def explode(frames: Path):
    r = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))["machine"]
    order = [*range(EXPLODE), *[EXPLODE - 1] * 1, *reversed(range(EXPLODE))]
    out, ms = [], []
    for n, i in enumerate(order):
        s = Ostry(840, 400)
        s.player(6, 4, 536, 392, "exploded.avi", "camera", picture(frames / "explode", i, 526, 339, zoom=1.0), n / (len(order) - 1), clock(n))
        c = s.window(548, 4, 286, 392, "parts.txt", "notepad", active=False, status=[f"{r['pieces']} pieces", f"{r['mass_kg']:.2f} kg"])
        b = Box(c.x + 1, c.y + 1, c.w - 2, c.h - 2)
        s.sunken(b)
        s.text(b.x + 8, b.y + 8, "Part", "uib")
        s.text(b.r - 74, b.y + 8, "Pcs", "uib", anchor="ra")
        s.text(b.r - 10, b.y + 8, "kg", "uib", anchor="ra")
        for k, q in enumerate(r["bill"]):
            y = b.y + 32 + k * 28
            s.text(b.x + 8, y, q["part"], "ui")
            s.text(b.x + 8, y + 12, q["material"], "small", GREY)
            s.text(b.r - 74, y, str(q["count"]), "ui", anchor="ra")
            s.text(b.r - 10, y, f"{q['mass_kg']:.3f}", "ui", anchor="ra")
        out.append(s.gotowa())
        ms.append(900 if i in (0, EXPLODE - 1) and n in (0, EXPLODE) else 1000 // 14)
    print("explode", ostre.zapisz(out, ASSETS / "explode.webp", ms, quality=80) // 1000, "kB")
    Image.fromarray(out[EXPLODE]).save(frames / "explode_check.png")


def _note(im: Image.Image, at, to, lines, fill=(255, 255, 225)):
    """A yellow note with an arrow, all in pixels of the picture."""
    d = ImageDraw.Draw(im)
    f = font(24)
    w = max(d.textlength(t, font=f) for t in lines) + 24
    h = 30 * len(lines) + 14
    x, y = at
    d.line([(x + w / 2, y + h / 2), to], fill=INK, width=3)
    a = math.atan2(to[1] - y - h / 2, to[0] - x - w / 2)
    d.polygon([to, (to[0] - 20 * math.cos(a - .32), to[1] - 20 * math.sin(a - .32)), (to[0] - 20 * math.cos(a + .32), to[1] - 20 * math.sin(a + .32))], fill=INK)
    d.rectangle([x, y, x + w, y + h], fill=fill, outline=INK, width=2)
    for i, t in enumerate(lines):
        d.text((x + 12, y + 7 + 30 * i), t, font=f, fill=INK)
    return im


def both(frames: Path):
    """The designs of 2025 and 2026 next to each other, the handle goes down until something stops it."""
    from films import BOTH, both_angles

    r = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    old, new = r["design_2025"], r["design_2026"]
    out, ms = [], []
    pw, ph = 402, 300
    for i in range(BOTH):
        s = Ostry(840, 354)
        for k, year in enumerate(("2025", "2026")):
            a = both_angles(i)[k]
            im = picture(frames / f"both_{year}", i, pw, ph)
            if i == BOTH - 1:
                if k == 0:
                    im = _note(im, (24, 20), (392, 262), ["The lever lands on the blade", f"at {old['lever_touches_blade_deg']:.1f}\u00b0"])
                    im = _note(im, (40, 470), (304, 352), [f"End of the lower blade: {old['edge_at_the_end_of_the_lower_blade_mm']:.1f} mm apart"])
                else:
                    im = _note(im, (24, 20), (330, 372), ["The edges have passed", "each other over the whole width"])
            c = s.window(6 + k * 416, 4, 412, 346, f"design of December {year}", "shear", active=k == 1,
                         status=[f"lever {a:.1f}\u00b0", "stopped, nothing is cut" if k == 0 and a <= old["lever_touches_blade_deg"] + .05 else "stopped, sheet parted" if k == 1 and i >= BOTH - 2 else "handle goes down"])
            s.foto(Box(c.x + 1, c.y + 1, pw, ph), im)
        out.append(s.gotowa())
        ms.append(3200 if i == BOTH - 1 else 1000 // FPS)
    print("both", ostre.zapisz(out, ASSETS / "both.webp", ms, quality=82) // 1000, "kB", new["gap_between_blades_mm"])
    Image.fromarray(out[-1]).save(frames / "both_check.png")


def stills(frames: Path):
    im = Image.open(frames / "stills/machine.png").convert("RGB").crop((196, 86, 1764, 968))
    im.save(ASSETS / "machine.jpg", quality=92, subsampling=0)
    print("machine", im.size)


def main():
    frames = Path(sys.argv[1])
    ASSETS.mkdir(parents=True, exist_ok=True)
    from charts import charts, original, sheets
    from mp4 import mp4

    jobs = {"banner": banner, "cut": cut, "explode": explode, "both": both, "stills": stills, "charts": charts, "sheets": sheets, "original": original, "mp4": mp4}
    for name in sys.argv[2:] or [q for q in jobs if q != "mp4"]:
        jobs[name](frames)


if __name__ == "__main__":
    main()

