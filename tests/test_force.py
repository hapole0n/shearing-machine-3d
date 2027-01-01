"""Force and strength against formulas that can be checked on paper."""
import json
import math
from pathlib import Path

import numpy as np
import pytest

from shear import cutting, results, strength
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


def test_the_sheet_is_parted_at_the_end_of_the_range():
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


def same(a, b, where=""):
    """Two trees of numbers, the last digit may differ between computers."""
    if isinstance(a, dict):
        assert set(a) == set(b), where
        for k in a:
            same(a[k], b[k], f"{where}/{k}")
    elif isinstance(a, (int, float)):
        assert a == pytest.approx(b, rel=3e-3, abs=0.06), where
    else:
        assert a == b, where


@pytest.fixture(scope="module")
def stored() -> dict:
    return json.loads((Path(__file__).resolve().parents[1] / "results.json").read_text(encoding="utf-8"))


def test_forces_come_out_again(stored):
    same(results.force_table(), stored["force"])
    q = stored["force"]["aluminium"]["by_thickness"]["1.5"]
    assert q["force_on_handle_N"] == pytest.approx(177, abs=1) and q["force_on_sheet_N"] == pytest.approx(3367, abs=5)
    assert [stored["force"][k]["thickest_mm"] for k in ("aluminium", "steel", "stainless")] == [1.9, 0.8, 0.5]


def test_stresses_come_out_again(stored):
    """56.0 MPa at the blade pivot: link force and cutting force together, on the 58 mm2 of an M10 bolt."""
    same(results.strongest(), stored["strength_at_full_hand"])
    q = results.strongest()
    assert q["parts"]["blade pivot"]["stress"] == pytest.approx(55.96, abs=0.1)
    assert q["parts"]["blade pivot"]["stress"] > q["parts"]["bolt at the link"]["stress"] == pytest.approx(q["link_N"] / 58, rel=1e-3)


def test_the_cut_begins_with_a_long_piece(stored):
    """Half of the strip is being cut at the largest force, later 13 to 18 mm, and the cut ends at -1.6 degrees for every sheet."""
    q = results.course()
    same(q, stored["course_of_the_cut"])
    assert q["cutting_mm_at_the_largest_force"] == pytest.approx(30.3, abs=0.5) and q["longest_piece_mm"] == pytest.approx(42.3, abs=0.5)
    assert all(12 < q["cutting_mm"][k] < 19 for k in ("5", "4", "3", "2"))
    m = lk.Linkage(CORRECTED)
    for t in (0.5, 2.0):
        ends = min(a.lever for a in cutting.stroke(m, cutting.Sheet(cutting.MATERIALS["steel"], t)) if a.hand > 0)
        assert math.degrees(ends) == pytest.approx(-1.56, abs=0.07)


@pytest.mark.parametrize(("page", "comma"), [("README.md", "."), ("README.pl.md", ",")])
def test_the_table_of_the_readme_is_the_results_file(stored, page, comma):
    text = (Path(__file__).resolve().parents[1] / page).read_text(encoding="utf-8")
    rows = [line.strip("| ").split(" | ") for line in text.splitlines() if "EN AW-1050A |" in line or "DC01 |" in line or "1.4301 |" in line]
    assert len(rows) == 3
    for row, key in zip(rows, ("aluminium", "steel", "stainless"), strict=True):
        f = stored["force"][key]
        assert [int(c.split()[0]) for c in row[1:5]] == pytest.approx([f["by_thickness"][t]["force_on_handle_N"] for t in ("0.5", "1", "1.5", "2")], abs=0.5)
        assert float(row[5].split()[0].replace(comma, ".")) == f["thickest_mm"]
        for end in ("outer", "inner"):
            assert f"{f[f'thickest_20_mm_{end}_end']:g}".replace(".", comma) in text


def test_a_narrow_strip_is_easier_at_the_outer_end():
    m = lk.Linkage(CORRECTED)
    steel = cutting.MATERIALS["steel"]
    assert cutting.thickest(m, steel, width=20.0) > cutting.thickest(m, steel, width=20.0, inner=True) > cutting.thickest(m, steel)


def test_cantilever_against_a_worked_example():
    """100 N at the end of 236 mm of flat bar 34.93 x 9.525: 12.2 MPa at the root and 0.06 mm."""
    s, f = strength.cantilever(100, 236, 9.525, 34.93)
    assert s == pytest.approx(12.18, abs=.01)
    assert f == pytest.approx(0.0617, abs=.0005)
