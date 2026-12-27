"""Frames of the films. The windows around them are made by tools/windows.py.

python tools/films.py hero DIR [WIDTH]        the machine turns, the handle goes down, the sheet falls apart
python tools/films.py explode DIR [WIDTH]     all pieces move apart
python tools/films.py both_2025 DIR           the design of 2025, the handle goes down, the same with both_2026
python tools/films.py stills DIR              the pictures for the README

Finished frames are kept, so an interrupted run goes on where it stopped.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools")]
import render  # noqa: E402

from shear import linkage as lk  # noqa: E402
from shear.cutting import MATERIALS, Sheet  # noqa: E402
from shear.parts import CORRECTED, ORIGINAL  # noqa: E402

FILM_SHEET = Sheet(MATERIALS["aluminium"], 1.5)
TURN, DOWN, FALL, REST = 42, 40, 9, 10
COUNT = TURN + DOWN + FALL + REST
FPS = 12
EXPLODE = 24
BOTH = 30
STOP_2025 = -4.66                              # degrees, where the lever lands on the blade (shear check)


def ease(x: float) -> float:
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def hero(i: int) -> dict:
    """Angle of the lever in degrees, camera, and how far the cut piece has fallen at frame i. The handle goes up during the turn."""
    q = ease(i / TURN)
    close = ease((i - TURN * .72) / (DOWN * .5))
    s = min(max((i - TURN) / DOWN, 0.0), 1.0)              # quick to the sheet, slow through the metal
    lever = 24 * ease(i / (TURN * .85)) if i < TURN else 24 - 13 * ease(s / .25) if s < .25 else 11 - 15.5 * (s - .25) / .65 if s < .9 else -4.5 - 5.5 * ease((s - .9) / .1)
    target = np.array((-24, -120, 146)) * (1 - close) + np.array((-6, -122, 51)) * close
    azimuth = -58 + 210 * q
    return {"lever": lever, "view": (tuple(target), 1500.0, azimuth, 17 - 2 * close), "zoom": .29 - .182 * close,
            "fallen": min(max((i - TURN - DOWN) / FALL, 0.0), 1.0), "lamp": -560 + 900 * ease((azimuth - 90) / 55)}


def exploded(i: int) -> dict:
    s = ease(i / (EXPLODE - 1))
    return {"spread": s, "view": ((20 + 28 * (1 - s), -120 - 30 * s, 116 - 24 * s), 1900.0, 30 + 12 * s, 20 + 7 * s), "zoom": .158 + .012 * (1 - s), "lamp": -560.0}


def both_angles(i: int) -> tuple[float, float]:
    """Lever of 2025 and of 2026: the same speed, each of them until something stops it."""
    a = 20 - 30 * min(i / (BOTH - 4), 1.0)
    return max(a, STOP_2025), a


def frame(name: str, i: int, w: int, h: int, spp: int = 4):
    m = lk.Linkage()
    if name.startswith("both"):
        k = name.endswith("2026")
        g = render.scene(math.radians(both_angles(i)[k]), d=CORRECTED if k else ORIGINAL)
        return render.picture(g, ((-14, -120, 70), 1500, 163, 11), w, h, .098, spp, 1, lamp=340.0)
    if name == "hero":
        q = hero(i)
        a = math.radians(q["lever"])
        g = render.scene(a, render.sheet(m, a, FILM_SHEET.t, q["fallen"]), lift=5 + FILM_SHEET.t)
    else:
        q = exploded(i)
        g = render.scene(math.radians(6), spread=q["spread"])
    return render.picture(g, q["view"], w, h, q["zoom"], spp, 1, lamp=q["lamp"])


def stills(out: Path, w: int = 1920):
    """The whole machine, the cut from close by, and the lowest position of both designs."""
    m = lk.Linkage()
    jobs = {
        "machine": (math.radians(2), ((36, -120, 126), 1500, 26, 19), .262, CORRECTED, True, -560),
        "contact_2025": (math.radians(-4.62), ((-14, -120, 70), 1500, 163, 11), .098, ORIGINAL, False, 340),
        "contact_2026": (math.radians(lk.RANGE[0]), ((-14, -120, 70), 1500, 163, 11), .098, CORRECTED, False, 340),
    }
    for name, (a, view, zoom, design, with_sheet, lamp) in jobs.items():
        f = out / f"{name}.png"
        if f.exists():
            continue
        g = render.scene(a, render.sheet(m, a, FILM_SHEET.t) if with_sheet else None, d=design, lift=5 + FILM_SHEET.t if with_sheet else 0.0)
        ww = w if name == "machine" else 1000
        render.picture(g, view, ww, ww * 9 // 16 if name == "machine" else ww * 3 // 4, zoom, 8, 2, passes=3, lamp=lamp).save(f)
        print(name, flush=True)


def main():
    name, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    if name == "stills":
        return stills(out)
    w = int(sys.argv[3]) if len(sys.argv) > 3 else 960
    if name.startswith("both"):
        for i in range(BOTH):
            f, before = out / f"{i:03}.png", out / f"{i - 1:03}.png"
            if not f.exists() and i and both_angles(i)[name.endswith("2026")] == both_angles(i - 1)[name.endswith("2026")]:
                f.write_bytes(before.read_bytes())         # nothing moves any more
            elif not f.exists():
                frame(name, i, 804, 600).save(f)
        return print(name, flush=True)
    for i in range(COUNT - REST + 1 if name == "hero" else EXPLODE):       # the last picture stands still
        f = out / f"{i:03}.png"
        if not f.exists():
            frame(name, i, w, w * 2 // 3, 3 if name == "hero" and i < TURN - 6 else 4).save(f)
            print(name, i, flush=True)


if __name__ == "__main__":
    main()
