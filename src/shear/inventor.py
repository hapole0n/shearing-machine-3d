"""Reads the exact geometry out of an Autodesk Inventor part, without Inventor.

An .ipt file is an OLE container. One of its streams holds the boundary representation of the part in the binary form of
Autodesk ShapeManager ("ASM BinaryFile4"), which goes back to ACIS, packed with zstd in files of Inventor 2026. This module unpacks the stream, splits
it into tagged values and records, follows the references from the body and returns corners, planes and cylinders in
millimetres. Only what such a machine needs is read: no splines, no feature tree.

    shear read part.ipt        shear read coursework/brep/handle.sab
"""
from __future__ import annotations

import io
import re
import struct
from dataclasses import dataclass, field
from pathlib import Path

MAGIC = b"ASM BinaryFile4"
ZSTD = b"\x28\xb5\x2f\xfd"


@dataclass(frozen=True)
class Ref:
    """Number of another record."""

    index: int


@dataclass
class Geometry:
    saved: str = ""
    faces: int = 0
    corners: list[tuple] = field(default_factory=list)
    planes: list[tuple] = field(default_factory=list)          # normal x, y, z and distance from the origin
    cylinders: list[tuple] = field(default_factory=list)       # point x, y, z, axis x, y, z, radius


def unpack(path: str | Path) -> bytes:
    """The geometry stream of an .ipt file, or the file itself when it was unpacked before."""
    raw = Path(path).read_bytes()
    if MAGIC in raw:
        return raw
    import olefile
    import zstandard

    with olefile.OleFileIO(io.BytesIO(raw)) as ole:
        for name in ole.listdir():
            if name[0] != "RSeStorage" or not name[-1].startswith("B"):
                continue
            packed = ole.openstream(name).read()
            start = packed.find(ZSTD)
            if start < 0:
                continue
            data = zstandard.ZstdDecompressor().stream_reader(io.BytesIO(packed[start:])).read()
            if MAGIC in data[:4096]:
                return data
    raise ValueError(f"no geometry found in {path}")


def values(data: bytes):
    """All tagged values after the header as pairs (tag, value). Tag 17 ends a record."""
    i = data.index(MAGIC) + len(MAGIC) + 16
    numbers = {3: "<h", 4: "<i", 5: "<f", 6: "<d", 21: "<i", 23: "<q"}
    texts = {7: "<B", 8: "<H", 9: "<I", 13: "<B", 14: "<B", 18: "<I"}
    while i < len(data):
        tag = data[i]
        i += 1
        if tag in numbers:
            yield tag, struct.unpack_from(numbers[tag], data, i)[0]
            i += struct.calcsize(numbers[tag])
        elif tag in texts:
            n = struct.unpack_from(texts[tag], data, i)[0]
            i += struct.calcsize(texts[tag])
            yield tag, data[i:i + n].decode("latin1")
            i += n
        elif tag == 2:
            yield tag, data[i]
            i += 1
        elif tag == 12:
            yield tag, Ref(struct.unpack_from("<i", data, i)[0])
            i += 4
        elif tag in (10, 11):
            yield tag, tag == 10
        elif tag in (15, 16, 17):
            yield tag, None
        elif tag in (19, 20):
            yield tag, struct.unpack_from("<3d", data, i)
            i += 24
        elif tag == 22:
            yield tag, struct.unpack_from("<2d", data, i)
            i += 16
        else:                                              # the stream of the modeller is over, something else follows
            return


def records(data: bytes) -> tuple[list, list[tuple[str, list]]]:
    """Header and records. The name of a record is written in pieces: "surface", "plane" becomes "plane-surface"."""
    header, out, name, args, started = [], [], [], [], False
    for tag, v in values(data):
        if not started and tag not in (13, 14):
            header.append(v)
            continue
        started = True
        if tag == 17:
            out.append(("-".join(name), args))
            name, args = [], []
        elif tag in (13, 14) and not args and not (name and name[-1] is None):
            name.append(v)
        else:
            args.append(v)
    return header, out


def read(path: str | Path) -> Geometry:
    header, recs = records(unpack(path))
    todo = [next(i for i, (n, _) in enumerate(recs) if n == "body")]
    seen: set[int] = set()
    while todo:
        i = todo.pop()
        if i in seen or not 0 <= i < len(recs) or re.match("delta|Begin|ATTRIB|asmheader", recs[i][0]):
            continue
        seen.add(i)
        todo += [a.index for a in recs[i][1] if isinstance(a, Ref)]
    g = Geometry(saved=header[2])
    mm = lambda v: tuple(round(10 * q, 4) + 0.0 for q in v)  # noqa: E731, the modeller counts in centimetres
    unit = lambda v: tuple(round(q, 6) + 0.0 for q in v)  # noqa: E731
    for i in sorted(seen):
        name, args = recs[i]
        vec = [a for a in args if isinstance(a, tuple) and len(a) == 3]
        if name == "face":
            g.faces += 1
        elif name == "point":
            g.corners.append(mm(vec[0]))
        elif name == "plane-surface":
            g.planes.append((*unit(vec[1]), round(10 * sum(a * b for a, b in zip(vec[0], vec[1], strict=True)), 4)))
        elif name == "cone-surface":
            g.cylinders.append((*mm(vec[0]), *unit(vec[1]), round(10 * sum(q * q for q in vec[2]) ** 0.5, 4)))
    g.corners = sorted(set(g.corners))
    return g
