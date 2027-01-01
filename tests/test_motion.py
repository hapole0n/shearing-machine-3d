"""Linkage, places of the pieces, collisions."""
import math

import numpy as np
import pytest

from shear import compare
from shear import linkage as lk
from shear.assembly import bill, clashes, gap, machine
from shear.parts import CORRECTED, ORIGINAL, PLATE


@pytest.mark.parametrize("d", [ORIGINAL, CORRECTED], ids=["2025", "2026"])
def test_the_bars_keep_their_length(d):
    m = lk.Linkage(d)
    for a in np.radians(np.linspace(-15, 45, 25)):
        p = m.pose(a)
        assert math.dist(p.top, p.low) == pytest.approx(m.link)
        assert math.dist(p.low, lk.BLADE_PIVOT) == pytest.approx(m.arm)
        assert math.dist(p.top, lk.LEVER_PIVOT) == pytest.approx(m.crank)


def test_the_ratio_is_the_slope_of_the_motion():
    m, h = lk.Linkage(CORRECTED), 1e-6
    for a in np.radians([-9, 0, 20, 44]):
        slope = (m.pose(a + h).blade - m.pose(a - h).blade) / (2 * h)
        assert m.pose(a).ratio == pytest.approx(slope, rel=1e-6)


def test_at_the_dead_centre_the_blade_turns_back():
    for d in (ORIGINAL, CORRECTED):
        m = lk.Linkage(d)
        a = m.dead_centre()
        low = m.pose(a).blade
        assert m.pose(a).ratio == pytest.approx(0, abs=1e-9)
        assert m.pose(a - .02).blade > low and m.pose(a + .02).blade > low


def test_the_drawn_position_of_2025_is_the_zero():
    p = lk.Linkage(ORIGINAL).pose(0.0)
    assert p.blade == pytest.approx(0, abs=1e-5)
    assert np.allclose(p.low, lk.LINK_LOW, atol=2e-3)


def test_places_are_the_ones_of_the_original_assembly():
    """Origin of all 31 pieces against the matrices in the assembly file."""
    from shear import parts

    where = compare.saved()
    items = {i.name: i.shape for i in machine(ORIGINAL)}
    for name, q in where["places"].items():
        local = parts.PARTS[name](ORIGINAL).val()
        axes = np.array([q["x"], q["y"], q["z"]]).T
        for v in local.Vertices()[:6]:
            p = axes @ np.array(v.toTuple()) + np.array(q["origin"])
            assert min(math.dist(p, w.toTuple()) for w in items[name].Vertices()) < 0.01, name
    for kind in ("bolt", "nut"):
        for o in where[f"{kind}s"]:
            found = []
            for n, s in items.items():
                if n.startswith(kind):
                    b = s.BoundingBox()
                    face = b.xmax - 10 if kind == "bolt" else b.xmax
                    found.append(math.dist((face, b.center.y, b.center.z), o))
            assert min(found) < 0.01, (kind, o)


def test_the_design_of_2025_cannot_cut():
    r = compare.look(ORIGINAL)
    assert r["gap_between_blades_mm"] == pytest.approx(-2.876, abs=1e-3)
    assert r["lever_touches_blade_deg"] > r["dead_centre_deg"]
    assert r["lowest_edge_over_lower_blade_mm"] > 0
    assert set(r["clashes_at_rest_mm3"]) == {"base, lower_blade", "base, bolt hold-down", "bolt hold-down, washer hold-down", "bolt hold-down, nut hold-down"}


def test_the_bolt_of_the_hold_down_was_beside_its_hole():
    """Two circles of 5 mm, 2.02 mm apart: the part of the bolt outside the hole, times 15.875 mm of the plate."""
    c = math.dist(ORIGINAL.hold_bolt, (-100, 123.0751))
    lens = 2 * 25 * math.acos(c / 10) - c / 2 * math.sqrt(100 - c * c)
    v = next(v for a, b, v in clashes(machine(ORIGINAL)) if (a, b) == ("base", "bolt hold-down"))
    assert c == pytest.approx(2.022, abs=1e-3)
    assert v == pytest.approx((math.pi * 25 - lens) * 15.875, rel=2e-3)


def test_the_lower_blade_of_2025_stands_in_the_base():
    """5.26 mm beyond the end of the pocket, 40 mm high, as deep as the pocket."""
    v = next(v for a, b, v in clashes(machine(ORIGINAL)) if (a, b) == ("base", "lower_blade"))
    assert v == pytest.approx((135.2619 - 130) * 40 * 4.7541, rel=1e-3)


@pytest.mark.parametrize("angle", np.arange(lk.RANGE[0], lk.RANGE[1] + 1, 5.0))
def test_no_collision_over_the_whole_stroke(angle):
    assert clashes(machine(CORRECTED, math.radians(angle))) == []


def test_no_collision_with_a_sheet_under_the_hold_down():
    for t in (0.5, 5.0):
        assert clashes(machine(CORRECTED, 0.3, sheet=t)) == []


def test_the_new_blades_pass_each_other_over_the_whole_sheet():
    m = lk.Linkage(CORRECTED)
    blade = m.pose(math.radians(lk.RANGE[0])).blade
    x = np.linspace(-75.5, lk.LOWER_BLADE_X[1], 200)
    assert m.height_over(blade, x).max() < -2
    assert gap(CORRECTED) == pytest.approx(0.1, abs=1e-4)
    upper = next(i.shape for i in machine(CORRECTED) if i.name == "blade").BoundingBox()
    lower = next(i.shape for i in machine(CORRECTED) if i.name == "lower_blade").BoundingBox()
    assert lower.xmin - upper.xmax == pytest.approx(0.1, abs=1e-3)
    assert upper.xmax - upper.xmin == pytest.approx(PLATE, abs=1e-6)


def test_sharp_edges_are_at_the_gap():
    """Lowest corner of the upper blade and highest corners of the lower one. In 2025 the upper edge was on the far side."""
    for d, near in ((CORRECTED, True), (ORIGINAL, False)):
        s = {i.name: i.shape for i in machine(d, math.radians(-4))}
        up, low = s["blade"], s["lower_blade"]
        edge = min(up.Vertices(), key=lambda v: v.Y).X
        b = up.BoundingBox()
        assert edge == pytest.approx(b.xmax if near else b.xmin, abs=1e-3)
        assert pytest.approx(low.BoundingBox().xmin, abs=1e-3) == max(low.Vertices(), key=lambda v: v.Y).X


def test_nothing_stops_the_lever_before_it_hits_the_blade():
    """The README says so: free at -15 degrees, at -15.2 the lever lands on the blade."""
    assert clashes(machine(CORRECTED, math.radians(-15.0))) == []
    assert compare.contact(CORRECTED) == pytest.approx(-15.19, abs=0.02)


def test_the_upper_bolt_of_the_link_was_too_short():
    """Its end against the back of its nut: 2.4 mm inside in 2025, outside now."""
    for d, out in ((ORIGINAL, -2.44), (CORRECTED, 7.56)):
        s = {i.name: i.shape.BoundingBox() for i in machine(d)}
        assert s["nut link, upper"].xmin - s["bolt link, upper"].xmin == pytest.approx(out, abs=0.01)


def test_bill_counts_all_pieces():
    items = machine(CORRECTED)
    rows = bill(items)
    assert sum(r["count"] for r in rows) == len(items) == 31
    base = next(r for r in rows if r["part"] == "Base")
    assert base["mass_each_kg"] == pytest.approx(4.9596, abs=1e-3)
