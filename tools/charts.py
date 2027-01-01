"""Charts, drawing sheets and the previews of 2025, each in a window."""
from __future__ import annotations

import math
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import okna as o
from okna import Box, Screen
from PIL import Image
from wykres import NAVY, RED, TEAL, okno, plt

from shear import cutting
from shear import linkage as lk
from shear.assembly import gap
from shear.parts import CORRECTED, ORIGINAL, PLATE

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "docs/assets"


def charts(_frames=None):
    m = lk.Linkage()
    fig, ax = plt.subplots(1, 2, figsize=(10, 4.1), gridspec_kw={"width_ratios": [1.25, 1]})
    colours = {"aluminium": TEAL, "steel": NAVY, "stainless": "#c47622"}
    short = {"aluminium": "aluminium 1.5 mm", "steel": "steel DC01 0.8 mm", "stainless": "stainless 0.5 mm"}
    for (key, mat), t in zip(cutting.MATERIALS.items(), (1.5, .8, .5), strict=True):
        q = cutting.stroke(m, cutting.Sheet(mat, t), 441)
        ax[0].plot(np.degrees([a.lever for a in q]), [a.hand for a in q], color=colours[key], label=short[key])
    ax[0].axhline(cutting.HAND, color=RED, lw=1.4)
    ax[0].text(19.6, cutting.HAND + 5, "one arm, 250 N", color=RED, ha="left")
    ax[0].set(xlim=(20, -10), ylim=(0, 290), xlabel="angle of the lever, handle goes down", ylabel="force on the handle, N", title="Force on the handle during one cut")
    ax[0].xaxis.set_major_formatter(lambda v, _: f"{v:g}\u00b0")
    ax[0].legend(loc="upper right", bbox_to_anchor=(1, .86))
    ts = np.arange(.3, 2.51, .1)
    for key, mat in cutting.MATERIALS.items():
        ax[1].plot(ts, [max(a.hand for a in cutting.stroke(m, cutting.Sheet(mat, float(t)), 441)) for t in ts], color=colours[key], label=mat.name.split(" EN")[0])
        best = cutting.thickest(m, mat)
        ax[1].plot([best], [max(a.hand for a in cutting.stroke(m, cutting.Sheet(mat, best), 441))], "o", color=colours[key], ms=7)
        ax[1].annotate(f"{best:g} mm", (best, cutting.HAND), xytext=(-6, 8) if key == "stainless" else (7, -27), textcoords="offset points", ha="right" if key == "stainless" else "left", color=colours[key], weight="bold")
    ax[1].axhline(cutting.HAND, color=RED, lw=1.4)
    ax[1].set_xticks(np.arange(.5, 2.6, .5))
    ax[1].set(xlim=(.1, 2.5), ylim=(0, 600), xlabel="thickness of the sheet, mm", title="Largest force, strip 60 mm wide")
    ax[1].legend(loc="upper left", bbox_to_anchor=(0, .99))
    print(okno(fig, ASSETS / "force.png", "handle.xls", "chart", status=["calculated, not measured", "no friction, sharp edges"]))
    section()


def section():
    """Cut across both blades, seen along the machine: 2025 where the lever lands on the blade, 2026 at -10 degrees."""
    fig, ax = plt.subplots(1, 2, figsize=(10, 4.4), sharey=True)
    rise = PLATE * math.tan(math.radians(5))
    for a, d, stop in ((ax[0], ORIGINAL, -4.66), (ax[1], CORRECTED, lk.RANGE[0])):
        m = lk.Linkage(d)
        x = -45.0
        up = lk.LOWER_EDGE + float(m.height_over(m.pose(math.radians(stop)).blade, x))
        e, u0 = d.pocket_extra, 116.7656
        lo = 121.8297 + e
        a.fill([100.8906, 116.7656, 116.7656, 100.8906], [58.1, 58.1, 72, 72], fc="#e79a94", ec="#7c1712", lw=1.2)
        wall = 129.7697 + e
        a.fill([wall, 140.8906, 140.8906, wall], [20, 20, 38.0751, 38.0751], fc="#e79a94", ec="#7c1712", lw=1.2)
        left, right = (up + rise, up) if d.blade_mirrored else (up, up + rise)
        a.fill([u0, u0 + PLATE, u0 + PLATE, u0], [left, right, 72, 72], fc="#f2b233", ec="#6d4a00", lw=1.2)
        a.fill([lo, lo + PLATE, lo + PLATE, lo], [20, 20, lk.LOWER_EDGE - rise, lk.LOWER_EDGE], fc="#a9b4bd", ec="#2f3a42", lw=1.2)
        a.text(u0 + PLATE / 2, 61, "upper\nblade", ha="center", va="center")
        a.text(lo + PLATE / 2, 27, "lower\nblade", ha="center", va="center")
        a.text(108.8, 65, "base", ha="center", va="center")
        a.text(137.0 if e else 135.4, 29, "base", ha="center", va="center", fontsize=9)
        a.set(xlim=(98, 150), ylim=(20, 72), aspect="equal", xlabel="across the machine, mm")
        a.grid(False)
        if d is ORIGINAL:
            a.axvspan(lo, u0 + PLATE, color=RED, alpha=.25, lw=0)
            a.annotate(f"the blades overlap\nsideways by {-gap(d):.1f} mm", ((lo + u0 + PLATE) / 2, 47.2), xytext=(134, 55), color=RED, weight="bold", arrowprops={"arrowstyle": "->", "color": RED})
            a.annotate("sharp edge on\nthe wrong side", (u0, up), xytext=(99, 47), arrowprops={"arrowstyle": "->"}, va="center")
        else:
            a.annotate(f"gap {gap(d):.1f} mm", (lo - .05, 40.5), xytext=(134, 50), color=TEAL, weight="bold", arrowprops={"arrowstyle": "->", "color": TEAL})
            a.annotate("both sharp edges\nat the gap", (u0 + PLATE, up), xytext=(99, 47), arrowprops={"arrowstyle": "->"}, va="center")
        a.set_title("December 2025, lever on the blade, -4.7\u00b0" if d is ORIGINAL else "December 2026, handle at -10\u00b0")
    print(okno(fig, ASSETS / "section.png", "blades.dxf", "shear", status=["section 45 mm from the end of the base", "relief of the edges: 5 degrees"]))


def _png(svg: Path, width: int) -> Image.Image:
    with tempfile.TemporaryDirectory() as t:
        f = Path(t) / "a.png"
        subprocess.run(["rsvg-convert", "-w", str(width), "-o", str(f), str(svg)], check=True)
        return Image.open(f).convert("RGB")


def sheets(_frames=None):
    """The assembly sheet in one window, four part sheets in another picture."""
    d = ROOT / "docs/drawings"
    print(okno(_png(d / "8_assembly.svg", 1640), ASSETS / "assembly.png", "8_assembly.dxf", "shear", status=["sheet 8 of 8", "1:2 on A3", "first angle projection"]))
    names = ["1_base", "3_blade", "5_lever", "7_hold_down"]
    s = Screen(840, 640)
    boxes = []
    for i, n in enumerate(names):
        c = s.window(6 + i % 2 * 416, 5 + i // 2 * 316, 412, 312, f"{n}.dxf", "shear", active=i == 0)
        b = Box(c.x + 1, c.y + 1, c.w - 2, c.h - 2)
        s.rect(b, o.WHITE)
        boxes.append((b, n))
    big = s.big(2)
    for b, n in boxes:
        im = _png(d / f"{n}.svg", 2 * b.w)
        big.paste(im, (2 * b.x, 2 * b.y + (2 * b.h - im.height) // 2))
    big.save(ASSETS / "sheets.png")
    print("sheets", big.size)


def original(_frames=None):
    """The pictures that Inventor saved inside its files in December 2025."""
    p = ROOT / "coursework/previews"
    s = Screen(840, 420)
    names = [("base", "base"), ("blade", "blade"), ("lever", "lever"), ("hold_down", "stand"), ("link", "support"), ("handle", "handle"), ("lower_blade", "lower blade")]
    c = s.window(6, 5, 404, 410, "shearing_machine.iam", "shear", status=["5 December 2025, 04:08", "preview saved by Inventor"])
    big_box = Box(c.x + 1, c.y + 1, c.w - 2, c.h - 2)
    boxes = [(big_box, "assembly")]
    for i, (n, label) in enumerate(names):
        c = s.window(416 + i % 3 * 140, 5 + i // 3 * 138, 137, 134, label, None, active=False)
        boxes.append((Box(c.x + 1, c.y + 1, c.w - 2, c.h - 2), n))
    for b, _ in boxes:
        s.rect(b, (43, 51, 64))
    s.lines(560, 300, ["Seven parts in Inventor 2026,", "5 December 2025. The link was", "shown in denim, the handle in", "wood, the lower blade in glass.", "The new pictures keep the", "denim and the wood."], "lead", o.WHITE, step=18)
    big = s.big(2)
    for b, n in boxes:
        im = Image.open(p / f"{n}.png").convert("RGB")
        w, h = 2 * b.w, 2 * b.h
        if n == "assembly":
            im = im.crop((60, 96, 440, 444))
        k = min(w / im.width, h / im.height) if n == "assembly" else max(w / im.width, h / im.height)
        im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
        x, y = max((im.width - w) // 2, 0), max((im.height - h) // 2, 0)
        im = im.crop((x, y, min(x + w, im.width), min(y + h, im.height)))
        big.paste(im, (2 * b.x + (w - im.width) // 2, 2 * b.y + (h - im.height) // 2))
    big.save(ASSETS / "original.png", optimize=True)
    print("original", big.size)
