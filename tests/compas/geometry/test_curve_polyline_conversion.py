from math import inf
from math import nan
from math import pi
from math import tau

import pytest

from compas.geometry import Arc
from compas.geometry import Bezier
from compas.geometry import Circle
from compas.geometry import Curve
from compas.geometry import Ellipse
from compas.geometry import Frame
from compas.geometry import Hyperbola
from compas.geometry import LineCurve
from compas.geometry import NurbsCurve
from compas.geometry import Parabola
from compas.geometry import Point
from compas.geometry import Polyline
from compas.geometry import Rotation
from compas.geometry import Translation
from compas.geometry.curves import nurbs


@pytest.fixture
def nurbs_curve(monkeypatch):
    def create(evaluate, *, periodic=False, closed=False):
        monkeypatch.setattr(nurbs, "curve_domain", lambda curve: (2.0, 4.0))
        monkeypatch.setattr(nurbs, "curve_is_periodic", lambda curve: periodic)
        monkeypatch.setattr(nurbs, "curve_is_closed", lambda curve: closed)
        monkeypatch.setattr(nurbs, "curve_point_at", lambda curve, t, world: evaluate(t) if world else Point(0, 0, 0))
        return NurbsCurve(object())

    return create


@pytest.fixture(params=["circle", "arc", "ellipse", "parabola", "positive_hyperbola", "negative_hyperbola", "bezier", "nurbs", "linecurve"])
def curve_and_span(request, nurbs_curve):
    frame = Frame([9, -3, 4], [0, 1, 0], [0, 0, 1])
    bounded_span = (0.2, 0.7)
    unbounded_span = (-2.3, 1.7)
    if request.param == "circle":
        return Circle(2, frame=frame), bounded_span
    elif request.param == "arc":
        return Arc(2, pi, 0, frame=frame), bounded_span
    elif request.param == "ellipse":
        return Ellipse(2, 1, frame=frame), bounded_span
    elif request.param == "parabola":
        return Parabola(2, frame=frame), unbounded_span
    elif request.param == "positive_hyperbola":
        return Hyperbola(2, 1, branch=1, frame=frame), unbounded_span
    elif request.param == "negative_hyperbola":
        return Hyperbola(2, 1, branch=-1, frame=frame), unbounded_span
    elif request.param == "bezier":
        curve = Bezier([[0, 0, 0], [1, 1, 0], [2, 0, 0]])
    elif request.param == "nurbs":
        return nurbs_curve(lambda t: Point(t + 9, t * t - 3, 4)), (2.2, 3.7)
    elif request.param == "linecurve":
        curve = LineCurve([0, 0, 0], [2, 0, 0])
    else:
        raise AssertionError(request.param)

    curve.transform(Translation.from_vector([9, -3, 4]) * Rotation.from_axis_and_angle([0, 0, 1], pi / 2))
    return curve, bounded_span


def test_polyline_order_and_samples(curve_and_span):
    curve, domain = curve_and_span
    start, end = domain
    source_start = tuple(curve.point_at(start))
    source_end = tuple(curve.point_at(end))
    polyline = curve.to_polyline(4, domain)
    reverse = curve.to_polyline(n=4, domain=(end, start))

    assert isinstance(polyline, Polyline)
    assert len(polyline.points) == len(reverse.points) == 5
    assert len(polyline.lines) == len(reverse.lines) == 4
    assert tuple(polyline.start) == tuple(reverse.end) == source_start
    assert tuple(polyline.end) == tuple(reverse.start) == source_end
    for index, (sample, reversed_sample) in enumerate(zip(polyline.points, reversed(reverse.points))):
        assert tuple(sample) == pytest.approx(tuple(reversed_sample))
        assert tuple(sample) == pytest.approx(tuple(curve.point_at(start + (end - start) * index / 4)))
    if isinstance(curve, LineCurve):
        assert [part.length for part in polyline.lines] == pytest.approx([curve.length * (end - start) / 4] * 4)

    another_polyline = curve.to_polyline(4, domain)
    polyline.start.x += 1
    assert tuple(curve.point_at(start)) == tuple(another_polyline.start) == source_start
    assert tuple(curve.point_at(end)) == source_end


def test_polyline_default_count_and_one_segment_open_span(curve_and_span):
    curve, domain = curve_and_span
    if isinstance(curve, (Hyperbola, Parabola)):
        default = curve.to_polyline(domain=domain)
        with pytest.raises(ValueError):
            curve.to_polyline()
        with pytest.raises(ValueError):
            curve.to_polyline(domain=None)
    else:
        default = curve.to_polyline()
        lower, upper = curve.domain
        assert tuple(default.start) == tuple(curve.point_at(lower))
        if isinstance(curve, (Circle, Ellipse)):
            assert tuple(default.end) == tuple(default.start)
        else:
            assert tuple(default.end) == tuple(curve.point_at(upper))
        assert [tuple(point) for point in curve.to_polyline(domain=None).points] == [tuple(point) for point in default.points]
    assert len(default.points) == 129
    assert len(default.lines) == 128

    one_segment = curve.to_polyline(n=1, domain=domain)
    assert len(one_segment.points) == 2
    assert len(one_segment.lines) == 1
    assert tuple(one_segment.start) == tuple(curve.point_at(domain[0]))
    assert tuple(one_segment.end) == tuple(curve.point_at(domain[1]))


def test_polyline_validates_counts_and_domains(curve_and_span):
    curve, domain = curve_and_span
    for count in (True, False, 1.5, 2.0):
        with pytest.raises(TypeError):
            curve.to_polyline(n=count, domain=domain)
    for count in (0, -1):
        with pytest.raises(ValueError):
            curve.to_polyline(n=count, domain=domain)
    start, _ = domain
    with pytest.raises(ValueError):
        curve.to_polyline(domain=(start, start))
    for bound in (nan, inf, -inf):
        with pytest.raises(ValueError):
            curve.to_polyline(domain=(bound, start))
        with pytest.raises(ValueError):
            curve.to_polyline(domain=(start, bound))
    if not isinstance(curve, (Parabola, Hyperbola)):
        lower, upper = curve.domain
        for bound in (lower - 0.1, upper + 0.1):
            with pytest.raises(ValueError):
                curve.to_polyline(domain=(bound, start))
            with pytest.raises(ValueError):
                curve.to_polyline(domain=(start, bound))


@pytest.mark.parametrize("curve", [Circle(2), Ellipse(2, 1), Arc(2, 0, tau), Arc(2, tau, 0)])
@pytest.mark.parametrize("domain", [(0.0, 1.0), (1.0, 0.0)])
def test_full_analytic_loop_repeats_the_first_point(curve, domain):
    for count in (1, 2):
        with pytest.raises(ValueError):
            curve.to_polyline(count, domain)

    polyline = curve.to_polyline(3, domain)
    assert len(polyline.lines) == 3
    assert tuple(polyline.start) == tuple(polyline.end) == tuple(curve.point_at(domain[0]))
    assert polyline.start is not polyline.end
    polyline.end.x += 1
    assert tuple(polyline.start) == tuple(curve.point_at(domain[0]))


def test_arc_keeps_a_near_full_gap():
    curve = Arc(1_000_000, 0, tau - 1e-7)
    assert curve.is_closed

    polyline = curve.to_polyline(n=1)
    assert tuple(polyline.start) == tuple(curve.point_at(0.0))
    assert tuple(polyline.end) == tuple(curve.point_at(1.0))
    assert polyline.lines[0].length == pytest.approx(0.1)


def test_polyline_rejects_a_zero_sweep_arc():
    curve = Arc(2, 1, 1)
    with pytest.raises(ValueError):
        curve.to_polyline(n=3, domain=(0.25, 0.75))


@pytest.mark.parametrize("curve_type", ["bezier", "nurbs"])
@pytest.mark.parametrize("gap", [0.0, 5e-10])
def test_nonperiodic_spline_uses_exact_coincidence_for_a_full_loop(curve_type, gap, nurbs_curve):
    if curve_type == "bezier":
        curve = Bezier([[0, 0, 0], [2, 4, 0], [-2, 3, 0], [0, gap, 0]])
    else:
        curve = nurbs_curve(lambda t: Point((t - 2) * (4 - t), (t - 2) * gap / 2, 0), closed=True)
    assert curve.is_closed
    lower, upper = curve.domain
    for domain in ((lower, upper), (upper, lower)):
        if gap == 0:
            for count in (1, 2):
                with pytest.raises(ValueError):
                    curve.to_polyline(count, domain)
        count = 1 if gap else 3
        polyline = curve.to_polyline(count, domain)
        assert len(polyline.lines) == count
        assert tuple(polyline.start) == tuple(curve.point_at(domain[0]))
        assert tuple(polyline.end) == tuple(curve.point_at(domain[1]))
        assert polyline.start is not polyline.end


def test_bezier_partial_span_with_coincident_endpoints_can_use_one_segment():
    curve = Bezier([[0, 0, 0], [1, 1, 0], [0, 0, 0]])
    polyline = curve.to_polyline(n=1, domain=(0.25, 0.75))
    assert len(polyline.lines) == 1
    assert tuple(polyline.start) == tuple(polyline.end) == tuple(curve.point_at(0.25))
    assert polyline.start is not polyline.end


def test_nurbs_periodic_full_domain_repeats_the_evaluated_first_point(nurbs_curve):
    curve = nurbs_curve(lambda t: Point((t - 2) * (4 - t), (t - 2) * 5e-10, 4), periodic=True, closed=True)

    for domain in ((2.0, 4.0), (4.0, 2.0)):
        for count in (1, 2):
            with pytest.raises(ValueError):
                curve.to_polyline(count, domain)
        polyline = curve.to_polyline(3, domain)
        assert len(polyline.lines) == 3
        assert tuple(polyline.start) == tuple(polyline.end) == tuple(curve.point_at(domain[0]))
        assert polyline.start is not polyline.end

    partial = curve.to_polyline(n=1, domain=(3.75, 2.25))
    assert tuple(partial.start) == tuple(curve.point_at(3.75))
    assert tuple(partial.end) == tuple(curve.point_at(2.25))
    with pytest.raises(ValueError):
        curve.to_polyline(domain=(3.75, 4.25))


@pytest.mark.parametrize("count", [1, 4])
def test_degenerate_linecurve_keeps_its_segment_count(count):
    curve = LineCurve([1, 2, 3], [1, 2, 3])
    polyline = curve.to_polyline(count)
    assert len(polyline.points) == count + 1
    assert len({id(point) for point in polyline.points}) == count + 1
    assert [part.length for part in polyline.lines] == [0] * count


def test_linecurve_preserves_its_direction_when_sampling_the_reversed_full_span():
    curve = LineCurve([0, 1, 2], [3, 4, 5])
    polyline = curve.to_polyline(1, (1.0, 0.0))
    assert tuple(polyline.start) == (3.0, 4.0, 5.0)
    assert tuple(polyline.end) == (0.0, 1.0, 2.0)
    assert tuple(curve.start) == (0.0, 1.0, 2.0)
    assert tuple(curve.end) == (3.0, 4.0, 5.0)


@pytest.mark.parametrize("curve", [LineCurve([0, 0, 0], [1, 0, 0]), Parabola(1), Hyperbola(2, 1)])
def test_distinct_bounds_within_point_tolerance_keep_both_evaluations(curve):
    domain = (0.0, 1e-10)
    polyline = curve.to_polyline(n=1, domain=domain)
    assert polyline.is_closed
    assert tuple(polyline.start) != tuple(polyline.end)
    assert tuple(polyline.start) == tuple(curve.point_at(domain[0]))
    assert tuple(polyline.end) == tuple(curve.point_at(domain[1]))
    assert len(polyline.lines) == 1


def test_other_curve_subclasses_keep_the_inherited_sampling_contract():
    class OtherCurve(Curve):
        def point_at(self, t, world=True):
            return Point(t, 0, 0)

    curve = OtherCurve()
    polyline = curve.to_polyline(n=1, domain=(-1.0, 2.0))
    assert tuple(polyline.start) == (-1.0, 0.0, 0.0)
    assert tuple(polyline.end) == (2.0, 0.0, 0.0)
