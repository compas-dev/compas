from math import pi

import pytest

from compas.geometry import Arc
from compas.geometry import Frame
from compas.geometry import NurbsCurve
from compas.geometry import compute_basisfuncs
from compas.geometry import compute_basisfuncsderivs
from compas.geometry import construct_knotvector
from compas.geometry import find_span
from compas.geometry import knots_and_mults_to_knotvector
from compas.geometry import knotvector_to_knots_and_mults
from compas.plugins import plugin_manager


def test_construct_knotvector():
    knotvector = construct_knotvector(degree=2, pointcount=5)

    assert knotvector == pytest.approx([0, 0, 0, 1 / 3, 2 / 3, 1, 1, 1])

    with pytest.raises(ValueError):
        construct_knotvector(degree=3, pointcount=3)


def test_convert_knotvector_representation():
    knotvector = [0, 0, 0, 0.5, 1, 1, 1]

    knots, multiplicities = knotvector_to_knots_and_mults(knotvector)

    assert knots == [0, 0.5, 1]
    assert multiplicities == [3, 1, 3]
    assert knots_and_mults_to_knotvector(knots, multiplicities) == knotvector


def test_find_span_at_domain_boundaries():
    knotvector = construct_knotvector(degree=2, pointcount=5)

    assert find_span(4, 2, knotvector, 0.0) == 2
    assert find_span(4, 2, knotvector, 0.5) == 3
    assert find_span(4, 2, knotvector, 1.0) == 4

    with pytest.raises(ValueError):
        find_span(4, 2, knotvector, -0.1)

    with pytest.raises(ValueError):
        find_span(4, 2, knotvector, 1.1)


def test_compute_basis_functions_and_derivatives():
    knotvector = construct_knotvector(degree=2, pointcount=5)
    span = find_span(4, 2, knotvector, 0.5)

    basis = compute_basisfuncs(2, knotvector, span, 0.5)
    derivatives = compute_basisfuncsderivs(2, knotvector, span, 0.5, 2)

    assert basis == pytest.approx([0.125, 0.75, 0.125])
    assert sum(basis) == pytest.approx(1.0)
    assert derivatives[0] == pytest.approx(basis)
    assert derivatives[1] == pytest.approx([-1.5, 0.0, 1.5])
    assert derivatives[2] == pytest.approx([9.0, -18.0, 9.0])


@pytest.mark.parametrize(
    ("start_angle", "end_angle", "span_count"),
    [(0.25, 1.0, 1), (0.25, 4.0, 3), (4.0, 0.25, 3), (0.0, 2 * pi, 4), (0.2, 0.200001, 1)],
)
def test_arc_fallback_builds_exact_rational_spans(monkeypatch, start_angle, end_angle, span_count):
    arc = Arc(2.0, start_angle, end_angle, frame=Frame([2, 3, 4], [0, 1, 0], [0, 0, 1]))
    curve = NurbsCurve()
    calls = []

    def from_parameters(points, weights, knots, multiplicities, degree):
        calls.append((points, weights, knots, multiplicities, degree))
        return curve

    monkeypatch.setattr(plugin_manager, "select", lambda extension_point: None)
    monkeypatch.setattr(NurbsCurve, "from_parameters", from_parameters)

    assert NurbsCurve.from_arc(arc) is curve
    ((points, weights, knots, multiplicities, degree),) = calls
    assert degree == 2
    assert knots == pytest.approx([index / span_count for index in range(span_count + 1)])
    assert multiplicities == [3] + [2] * (span_count - 1) + [3]
    assert len(points) == len(weights) == 2 * span_count + 1
    assert list(points[0]) == pytest.approx(list(arc.point_at(0.0)))
    assert list(points[-1]) == pytest.approx(list(arc.point_at(1.0)))
    if abs(arc.angle) == 2 * pi:
        assert points[-1] == points[0]

    for span in range(span_count):
        assert list(points[2 * span]) == pytest.approx(list(arc.point_at(span / span_count)))
        # Evaluate inside each rational span, where angular and NURBS parameters differ.
        basis = [0.5625, 0.375, 0.0625]
        start = 2 * span
        weighted_basis = [value * weight for value, weight in zip(basis, weights[start : start + 3])]
        point = [sum(value * pole[axis] for value, pole in zip(weighted_basis, points[start : start + 3])) / sum(weighted_basis) for axis in range(3)]
        offset = arc.center - point
        assert offset.length == pytest.approx(arc.radius)
        assert offset.dot(arc.frame.zaxis) == pytest.approx(0.0)


def test_arc_fallback_rejects_zero_sweep(monkeypatch):
    monkeypatch.setattr(plugin_manager, "select", lambda extension_point: None)

    with pytest.raises(ValueError, match="zero sweep"):
        NurbsCurve.from_arc(Arc(1.0, 0.5, 0.5))
