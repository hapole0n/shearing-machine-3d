"""Force and strength against formulas that can be checked on paper."""
import math

import numpy as np
import pytest

from shear import cutting, strength
from shear import linkage as lk
from shear.parts import CORRECTED


class Straight:
    """Stands in for the linkage: an edge that leans by one angle everywhere."""

    def __init__(self, angle, height):
        self.angle, self.height, self.link = angle, height, 50.0

    def pose(self, lever):
        return lk.Pose(lever, 0.0, 0.0, np.array([0.0, 100.0]), np.array([0.0, 50.0]), 0.2)

    def height_over(self, blade, x):
        return self.height + (np.asarray(x) + 75.5) * math.tan(self.angle)

    def inner_end(self, blade):
        return -80.0

    def handle_point(self, distance, lever):
        return lk.LEVER_PIVOT + np.array([400.0, 0.0])


def test_worked_example_of_the_textbook_formula():
    """2 mm of a steel with 350 MPa, edge at 10 degrees: 0.8 x 350 x 2^2 / (2 tan 10) = 3176 N."""
    assert cutting.rake_force(280, 2, math.radians(10)) == pytest.approx(3175.9, abs=.1)


@pytest.mark.parametrize(("t", "deg"), [(1.0, 6.0), (2.0, 10.0), (0.5, 3.0)])
def test_the_sum_along_a_straight_edge_is_the_formula(t, deg):
    s = cutting.Sheet(cutting.Material("test", 350.0), t)
    q = cutting.load(Straight(math.radians(deg), -10 * math.tan(math.radians(deg))), 0.0, s, n=60001)
    assert q.force == pytest.approx(cutting.rake_force(280, t, math.radians(deg)), rel=1e-3)


def test_no_work_gets_lost_in_the_linkage():
    m = lk.Linkage(CORRECTED)
    loads = cutting.stroke(m, cutting.Sheet(cutting.MATERIALS["steel"], 1.0), 881)
    blade, hand = cutting.work(loads, m)
    assert blade == pytest.approx(hand, rel=1e-3)
    area = 0.8 * 410 * 1.0**2 / 2 * 60.24 / 1000                # shearing k t^2 / 2 for every millimetre of the strip
    assert blade == pytest.approx(area, rel=0.02)


def test_force_grows_with_strength_and_faster_than_thickness():
    m = lk.Linkage(CORRECTED)
    top = lambda mat, t: max(q.hand for q in cutting.stroke(m, cutting.Sheet(mat, t), 111))  # noqa: E731
    a, b = cutting.Material("a", 200.0), cutting.Material("b", 400.0)
    assert top(b, 1.0) == pytest.approx(2 * top(a, 1.0))
    assert top(a, 2.0) > 2 * top(a, 1.0)


def test_the_sheet_is_parted_at_the_stop():
    m = lk.Linkage(CORRECTED)
    for t in (0.5, 2.0):
        loads = cutting.stroke(m, cutting.Sheet(cutting.MATERIALS["aluminium"], t))
        assert loads[0].hand == 0 and loads[-1].cut == 1
        assert all(b.cut >= a.cut for a, b in zip(loads, loads[1:], strict=False))


def test_thickest_sheet_is_the_last_one_below_the_limit():
    m = lk.Linkage(CORRECTED)
    steel = cutting.MATERIALS["steel"]
    t = cutting.thickest(m, steel)
    top = lambda q: max(a.hand for a in cutting.stroke(m, cutting.Sheet(steel, q), 111))  # noqa: E731
    assert top(t) <= cutting.HAND < top(t + .1)


def test_cantilever_against_a_worked_example():
    """100 N at the end of 236 mm of flat bar 34.93 x 9.525: 12.2 MPa at the root and 0.06 mm."""
    s, f = strength.cantilever(100, 236, 9.525, 34.93)
    assert s == pytest.approx(12.18, abs=.01)
    assert f == pytest.approx(0.0617, abs=.0005)
