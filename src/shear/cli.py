"""Command line: shear force | check | read | results | models | sheets."""
from __future__ import annotations

import argparse
import math
from pathlib import Path

from .linkage import RANGE, Linkage
from .parts import CORRECTED, ORIGINAL

ROOT = Path(__file__).resolve().parents[2]


def force(a) -> None:
    from . import cutting

    m = Linkage(CORRECTED)
    mat = cutting.MATERIALS[a.material]
    s = cutting.Sheet(mat, a.t, cutting.LOWER_BLADE_X[1] - a.width)
    loads = cutting.stroke(m, s)
    top = max(loads, key=lambda q: q.hand)
    print(f"{mat.name}, Rm {mat.rm:g} MPa, {a.t:g} mm thick, {a.width:g} mm wide")
    print(f"largest force on the sheet   {max(q.force for q in loads):8.0f} N")
    print(f"largest force on the handle  {top.hand:8.0f} N, with the lever at {math.degrees(top.lever):.1f} degrees")
    print(f"work for one cut             {cutting.work(loads, m)[0]:8.1f} J")
    print(f"one arm ({cutting.HAND:g} N) is " + ("enough" if top.hand <= cutting.HAND and loads[-1].cut == 1 else "not enough"))
    print("Calculated, not measured: no friction, sharp edges.")


def check(a) -> None:
    from . import compare

    for d in (ORIGINAL, CORRECTED):
        print(f"\ndesign of {d.name}")
        for k, v in compare.look(d).items():
            print(f"  {k:42} {v}")
    print(f"\ndesign of 2026, all pieces against each other from {RANGE[1]:g} to {RANGE[0]:g} degrees")
    for angle, found in compare.stroke_is_free(CORRECTED, a.step):
        print(f"  {angle:6.1f}  {found or 'free'}")


def read(a) -> None:
    from . import inventor

    g = inventor.read(a.file)
    print(f"saved {g.saved}, {g.faces} faces, {len(g.corners)} corners")
    print("planes, normal and distance")
    for p in g.planes:
        print("  ", *(f"{q:10.4f}" for q in p))
    print("cylinders and cones, point, axis, radius")
    for p in g.cylinders:
        print("  ", *(f"{q:10.4f}" for q in p))
    print("corners")
    for p in g.corners:
        print("  ", *(f"{q:10.4f}" for q in p))


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="shear", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("force", help="force on the sheet and on the handle for one sheet")
    q.add_argument("--material", choices=["aluminium", "steel", "stainless"], default="steel")
    q.add_argument("--t", type=float, default=0.8, help="thickness in mm")
    q.add_argument("--width", type=float, default=60.2, help="width of the strip in mm, at most 60.2, it lies at the outer end of the lower blade")
    q.set_defaults(run=force)
    q = sub.add_parser("check", help="gaps, dead centre and collisions of both designs")
    q.add_argument("--step", type=float, default=5.0, help="degrees between two positions")
    q.set_defaults(run=check)
    q = sub.add_parser("read", help="geometry of an Inventor part (.ipt) or of a file from coursework/brep")
    q.add_argument("file")
    q.set_defaults(run=read)
    q = sub.add_parser("results", help="writes results.json")
    q.add_argument("--out", type=Path, default=ROOT / "results.json")
    q.set_defaults(run=lambda a: __import__("shear.results", fromlist=["save"]).save(a.out))
    q = sub.add_parser("models", help="writes STEP and STL")
    q.add_argument("--out", type=Path, default=ROOT / "models")
    q.set_defaults(run=lambda a: print(len(__import__("shear.export", fromlist=["models"]).models(a.out)), "files"))
    q = sub.add_parser("sheets", help="writes the drawings as SVG and DXF")
    q.add_argument("--out", type=Path, default=ROOT / "docs" / "drawings")
    q.set_defaults(run=lambda a: print(len(__import__("shear.sheets", fromlist=["save"]).save(a.out)), "files"))
    a = p.parse_args(argv)
    a.run(a)


if __name__ == "__main__":
    main()
