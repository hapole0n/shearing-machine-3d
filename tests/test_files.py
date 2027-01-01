"""Reader for Inventor, STEP and STL, drawings, command line."""
import re
import struct
from pathlib import Path

import cadquery as cq
import ezdxf
import numpy as np
import pytest

from shear import compare, export, inventor, parts, sheets
from shear.cli import main
from shear.drawing import num, project
from shear.parts import CORRECTED

ROOT = Path(__file__).resolve().parents[1]


def test_reader_finds_the_date_and_the_faces():
    g = inventor.read(compare.BREP / "handle.sab")
    assert g.saved == "Fri Dec  5 01:10:52 2025"
    assert (g.faces, len(g.corners), len(g.planes), len(g.cylinders)) == (7, 10, 6, 1)
    assert g.cylinders[0] == (17.0, 17.465, 0.0, 0.0, 0.0, 1.0, 5.0)


def test_reader_takes_a_whole_inventor_file_apart(monkeypatch, tmp_path):
    """No .ipt lies in the repository, so the container is imitated: a stream packed with zstd behind 18 other bytes."""
    zstandard, olefile = pytest.importorskip("zstandard"), pytest.importorskip("olefile")
    data = (compare.BREP / "handle.sab").read_bytes()

    class Ole:
        def __init__(self, _): ...
        def __enter__(self): return self
        def __exit__(self, *_): ...
        def listdir(self): return [["\x05Summary"], ["RSeStorage", "Mabc"], ["RSeStorage", "Bxyz"]]
        def openstream(self, name): return __import__("io").BytesIO(bytes(18) + zstandard.ZstdCompressor().compress(data))

    monkeypatch.setattr(olefile, "OleFileIO", Ole)
    f = tmp_path / "part.ipt"
    f.write_bytes(b"\xd0\xcf\x11\xe0 container")
    assert inventor.read(f) == inventor.read(compare.BREP / "handle.sab")


def test_nothing_private_is_left_in_the_extracts():
    for f in [*compare.BREP.glob("*.sab"), *(ROOT / "coursework/previews").glob("*.png")]:
        raw = f.read_bytes()
        for q in (raw, raw.replace(b"\0", b"")):
            assert not re.search(rb"[A-Z]:\\|/home/|/Users/|\.ipj", q), f.name


@pytest.fixture(scope="module")
def models(tmp_path_factory):
    folder = tmp_path_factory.mktemp("models")
    return folder, export.models(folder)


def triangles(f: Path) -> np.ndarray:
    raw = f.read_bytes()
    n, = struct.unpack_from("<I", raw, 80)
    assert len(raw) == 84 + 50 * n
    a = np.frombuffer(raw, np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]), n, 84)
    return a["v"].reshape(-1, 3, 3).astype(float)


@pytest.mark.parametrize("name", [*parts.PARTS, "bolt_m10x35", "nut_m10", "washer_10"])
def test_meshes_are_closed_and_have_the_right_volume(models, name):
    t = triangles(models[0] / "stl" / f"{name}.stl")
    q = np.unique(np.round(t.reshape(-1, 3), 3), axis=0, return_inverse=True)[1].reshape(-1, 3)
    q = q[(q[:, 0] != q[:, 1]) & (q[:, 1] != q[:, 2]) & (q[:, 2] != q[:, 0])]
    edges = {}
    for a, b, c in q:
        for e in ((a, b), (b, c), (c, a)):
            edges[e] = edges.get(e, 0) + 1
    assert all(edges.get((b, a), 0) == n for (a, b), n in edges.items())          # every edge is used once in each direction
    volume = np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6
    step = cq.importers.importStep(str(models[0] / "step" / f"{name}.step")).val().Volume()
    assert volume == pytest.approx(step, rel=3e-3)


def test_step_of_the_machine_has_all_pieces_and_no_path(models):
    f = models[0] / "step/machine.step"
    assert cq.importers.importStep(str(f)).solids().size() == 31
    text = f.read_text(encoding="utf-8")
    assert "/tmp" not in text and "Users" not in text
    assert "'2026-12-26T00:00:00'" in text[:2000]


def test_models_in_the_repository_are_up_to_date(models):
    for f in (models[0] / "step").glob("*.step"):
        a, b = (cq.importers.importStep(str(p)).val() for p in (f, ROOT / "models/step" / f.name))
        assert a.Volume() == pytest.approx(b.Volume(), rel=1e-9), f.name


def test_projection_of_a_box_with_a_hole():
    s = cq.Workplane().box(40, 20, 10, centered=False).cut(cq.Workplane().center(10, 10).circle(3).extrude(10)).val()
    seen, hidden = project(s, (0, 0, 1), (1, 0, 0))
    assert sum(c.kind == "circle" and c.radius == pytest.approx(3) for c in seen) >= 1
    assert {round(p[0], 6) for c in seen if c.kind == "line" for p in c.points} == {0, 40}
    side = project(s, (0, -1, 0), (1, 0, 0))[1]
    assert {round(p[0], 6) for c in side for p in c.points} >= {7, 13}


def test_numbers_on_the_sheets():
    assert [num(v) for v in (15.875, 7.94, 300.0, 54.9404, 0.0, 41.0022)] == ["15.875", "7.94", "300", "54.94", "0", "41"]


@pytest.mark.parametrize("name", list(sheets.SHEETS))
def test_dimensions_in_the_dxf_measure_the_model(tmp_path, name):
    s = sheets.SHEETS[name](CORRECTED)
    doc = ezdxf.readfile(s.dxf(tmp_path / "a.dxf"))
    assert not doc.audit().errors
    drawn = sorted(round(d.get_measurement(), 3) for d in doc.modelspace().query("DIMENSION") if d.dimtype in (0, 1))
    wanted = sorted(round(abs(q["b"][0] - q["a"][0]) if q["kind"] == "h" else abs(q["b"][1] - q["a"][1]) if q["kind"] == "v" else float(np.hypot(q["b"][0] - q["a"][0], q["b"][1] - q["a"][1])), 3)
                    for v in s.views for q in v.dims if q["kind"] in "hva")
    assert drawn == pytest.approx(wanted, abs=2e-3)


@pytest.mark.parametrize("name", list(sheets.SHEETS))
def test_nothing_leaves_the_frame(name):
    s = sheets.SHEETS[name](CORRECTED)
    w, h = s.size
    svg = s.svg()
    for x, y in re.findall(r"[ML](-?\d+\.\d{3}) (-?\d+\.\d{3})", svg) + re.findall(r'<text x="(-?[\d.]+)" y="(-?[\d.]+)"', svg):
        assert 9 <= float(x) <= w - 9 and 9 <= float(y) <= h - 9, (name, x, y)


@pytest.mark.parametrize("name", [n for n in sheets.SHEETS if n not in ("base", "assembly")])
def test_the_second_view_is_the_one_from_the_left(name):
    """First angle projection: it stands on the right and shows the part from the left, where the axis x is negative."""
    front, side = sheets.SHEETS[name](CORRECTED).views
    assert side.title == "From the left" and side.at[0] > front.at[0]
    left = project(parts.PARTS[name](CORRECTED).val(), (-1, 0, 0), (0, 0, 1))
    assert [c.points for c in side.seen] == [c.points for c in left[0]]


def test_the_sheets_hold_what_a_workshop_needs():
    def numbers(name):
        s = sheets.SHEETS[name](CORRECTED)
        return {num(abs(q["b"][0] - q["a"][0]) if q["kind"] == "h" else abs(q["b"][1] - q["a"][1])) for v in s.views for q in v.dims if q["kind"] in "hv"}

    assert {"27", "97.94", "30", "50.26", "87.88", "52.12", "20", "15.875"} <= numbers("base")      # fourth hole, raised end, bend, feet
    assert {"27.5", "19"} <= numbers("hold_down")                                                   # right rib
    assert "40" in numbers("blade")


def test_command_line(capsys):
    main(["force", "--material", "steel", "--t", "0.8"])
    assert "is enough" in capsys.readouterr().out
    main(["force", "--material", "stainless", "--t", "2"])
    out = capsys.readouterr().out
    assert "not enough" in out and "not measured" in out
    main(["read", str(compare.BREP / "link.sab")])
    out = capsys.readouterr().out
    assert "12 corners" in out and len(out.split("\ncorners\n")[1].splitlines()) == 12
