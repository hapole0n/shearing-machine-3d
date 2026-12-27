"""The new models against the geometry inside the Inventor files, and against closed formulas."""
import math

import numpy as np
import pytest

from shear import compare, inventor, parts
from shear.parts import CORRECTED, ORIGINAL, PLATE

NAMES = list(parts.PARTS)


@pytest.mark.parametrize("name", NAMES)
def test_every_corner_of_the_original_lies_on_an_edge_of_the_model(name):
    d = compare.corners(name)
    assert len(d) >= 10
    assert d.max() < 0.001


@pytest.mark.parametrize("name", NAMES)
def test_planes_and_cylinders_are_the_ones_of_the_original(name):
    """The other direction: the model has no flat side and no hole that the original does not have."""
    g = inventor.read(compare.BREP / f"{name}.sab")
    planes = [(np.array(p[:3]), p[3]) for p in g.planes]
    axes = [(np.array(p[:3]), np.array(p[3:6]), p[6]) for p in g.cylinders]
    for f in parts.PARTS[name](ORIGINAL).val().Faces():
        if f.geomType() == "PLANE":
            n, c = f.normalAt(), f.Center()
            n, c = np.array(n.toTuple()), np.array(c.toTuple())
            assert any(abs(abs(n @ q) - 1) < 1e-4 and abs(abs(c @ q) - abs(w)) < 2e-3 for q, w in planes), (name, n, c @ n)
        elif f.geomType() == "CYLINDER":
            q = f._geomAdaptor().Cylinder()
            a, u, r = q.Axis().Location(), q.Axis().Direction(), q.Radius()
            a, u = np.array((a.X(), a.Y(), a.Z())), np.array((u.X(), u.Y(), u.Z()))
            assert any(abs(r - w) < 1e-3 and abs(abs(u @ v) - 1) < 1e-6 and np.linalg.norm(np.cross(a - p, v)) < 2e-3 for p, v, w in axes), (name, a, r)


@pytest.mark.parametrize("name", ["base", "blade", "handle", "lever", "hold_down"])
def test_volume_is_the_one_that_inventor_wrote_into_the_file(name):
    """The relief of the blade starts 0.0025 mm behind the edge in the original and at the edge here, that is 2 millionths."""
    v = parts.PARTS[name](ORIGINAL).val().Volume() / 1000
    assert v == pytest.approx(compare.saved()["volume_cm3"][name], rel=3e-6)


def test_lower_blade_was_weighed_before_its_edge_was_relieved():
    """The saved volume of this part is larger by the wedge that was cut off afterwards."""
    v = parts.lower_blade(ORIGINAL).val().Volume()
    wedge = 120 * PLATE * PLATE * math.tan(math.radians(5)) / 2
    assert v + wedge == pytest.approx(compare.saved()["volume_cm3"]["lower_blade"] * 1000, rel=2e-6)


def test_handle_and_link_against_closed_formulas():
    hole = math.pi * 25
    assert parts.handle().val().Volume() == pytest.approx((300 * 34.93 - hole) * 9.525)
    for d in (ORIGINAL, CORRECTED):
        ring = math.radians(d.link_angle) * (80**2 - 50**2) / 2 + math.pi * 15**2
        assert parts.link(d).val().Volume() == pytest.approx((ring - 2 * hole) * PLATE)


def test_the_correction_takes_only_the_pocket_out_of_the_base():
    old, new = parts.base(ORIGINAL).val(), parts.base(CORRECTED).val()
    assert new.cut(old).Volume() < 1e-3
    deeper = (40 * CORRECTED.pocket_length * (4.7541 + CORRECTED.pocket_extra)) - 40 * 130 * 4.7541
    assert old.Volume() - new.Volume() + 2 * math.pi * 25 * CORRECTED.pocket_extra == pytest.approx(deeper, rel=1e-4)


def test_all_shapes_are_valid_single_solids():
    for d in (ORIGINAL, CORRECTED):
        for name, make in parts.PARTS.items():
            s = make(d)
            assert s.val().isValid() and s.solids().size() == 1, name
    for s in (parts.bolt(35), parts.nut(), parts.washer()):
        assert s.val().isValid() and s.solids().size() == 1
