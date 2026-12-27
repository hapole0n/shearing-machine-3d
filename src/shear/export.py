"""Models for other programs: STEP for CAD, STL for printers and for the 3D view of GitHub."""
from __future__ import annotations

import math
import re
from pathlib import Path

import cadquery as cq

from . import parts
from .assembly import machine
from .parts import CORRECTED, Design

LEVER = 12.0                                   # degrees, the position of the lever in the file of the whole machine


def _clean(path: Path) -> None:
    """The header of a STEP file gets a fixed text, so that the same model always gives the same file."""
    s = path.read_text(encoding="utf-8")
    s = re.sub(r"FILE_NAME\(.*?\);", f"FILE_NAME('{path.stem}','2026-12-26T00:00:00',('Oleh Kropyva'),('shearing-machine-3d'),'','','');", s, count=1, flags=re.S)
    path.write_text(s, encoding="utf-8", newline="\n")


def models(folder: Path, d: Design = CORRECTED) -> list[Path]:
    """One STEP and one STL for every part, and the whole machine in both formats."""
    out = []
    for sub in ("step", "stl"):
        (folder / sub).mkdir(parents=True, exist_ok=True)
    pieces = {name: make(d) for name, make in parts.PARTS.items()}
    pieces |= {"bolt_m10x35": parts.bolt(35), "nut_m10": parts.nut(), "washer_10": parts.washer()}
    for name, s in pieces.items():
        f = folder / "step" / f"{name}.step"
        cq.exporters.export(s, str(f))
        _clean(f)
        g = folder / "stl" / f"{name}.stl"
        s.val().exportStl(str(g), .03, .15, ascii=False)
        out += [f, g]
    items = machine(d, math.radians(LEVER))
    whole = cq.Assembly(name="shearing_machine")
    for i in items:
        whole.add(cq.Workplane(obj=i.shape), name=re.sub(r"\W+", "_", i.name))
    f = folder / "step" / "machine.step"
    whole.export(str(f))
    _clean(f)
    # the STL stands on its feet: Z up, X to the handle
    up = cq.Compound.makeCompound([i.shape for i in items]).rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), 90).rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), 90)
    g = folder / "stl" / "machine.stl"
    up.exportStl(str(g), .06, .2, ascii=False)
    return [*out, f, g]
