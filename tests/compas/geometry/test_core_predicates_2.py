# from compas.geometry import Circle
# from compas.geometry import Plane
# from compas.geometry import Point
import numpy as np
import pytest

from compas.geometry import Polygon

# from compas.geometry import Vector
from compas.geometry import is_point_in_circle_xy
from compas.geometry import is_polygon_in_polygon_xy
from compas.geometry._core.predicates_2 import is_intersection_segment_segment_xy


def test_is_point_in_circle_xy():
    pt = [1, 2, 0]  # only testing in xy
    circle = [[[2, 2, 10], [0, 0, 1]], 4.7]

    assert is_point_in_circle_xy(pt, circle)

    pt_outside = [15, 15, 0]
    assert not is_point_in_circle_xy(pt_outside, circle)


def test_is_intersection_segment_segment_xy_preserves_scalar_return_type():
    python_result = is_intersection_segment_segment_xy(
        [[0, 0, 0], [1, 1, 0]],
        [[0, 1, 0], [1, 0, 0]],
    )
    numpy_result = is_intersection_segment_segment_xy(
        np.asarray([[0, 0, 0], [1, 1, 0]], dtype=np.float32),
        np.asarray([[0, 1, 0], [1, 0, 0]], dtype=np.float64),
    )

    assert type(python_result) is bool
    assert type(numpy_result) is np.bool_


@pytest.mark.parametrize(
    "ab, cd, expected",
    [
        ([(0, 0, 0), (2, 0, 0)], [(2, -1, 4), (2, 1, 4)], True),
        ([(0, 0, 0), (2, 0, 0)], [(2, 0, 0), (3, 1, 0)], True),
        ([(0, 0, 0), (2, 0, 0)], [(1, -1, 0), (1, 1, 0)], True),
        ([(0, 0, 0), (2, 0, 0)], [(3, -1, 0), (3, 1, 0)], False),
        ([(0, 0, 0), (2, 0, 0)], [(1, 0, 0), (3, 0, 0)], True),
        ([(0, 0, 0), (0, 2, 0)], [(0, 3, 0), (0, 4, 0)], False),
        ([(1, 1, 0), (1, 1, 0)], [(0, 0, 0), (2, 2, 0)], True),
        ([(1, 1, 0), (1, 1, 0)], [(0, 0, 0), (2, 1, 0)], False),
    ],
)
def test_segment_intersection_xy_is_independent_of_endpoint_order(ab, cd, expected):
    for first in (ab, ab[::-1]):
        for second in (cd, cd[::-1]):
            assert is_intersection_segment_segment_xy(first, second) is expected
            assert is_intersection_segment_segment_xy(second, first) is expected

    result = is_intersection_segment_segment_xy(np.asarray(ab), np.asarray(cd))
    assert type(result) is np.bool_
    assert result == expected


# def test_is_point_in_circle_xy_class_input():
#     pt_inside = Point(1, 2, 0)
#     plane = Plane(Point(2, 2, 10), Vector(0, 0, 1))
#     radius = 4.7
#     circle = Circle(plane, radius)
#     assert is_point_in_circle_xy(pt_inside, circle)

#     pt_outside = Point(15, 15, 0)
#     assert not is_point_in_circle_xy(pt_outside, circle)


def test_is_polygon_in_polygon_xy():
    polygon_contour = Polygon([(0, 0, 0), (4, 2, 0), (10, 0, 0), (11, 10, 0), (8, 12, 0), (0, 10, 0)])
    polygon_inside = Polygon([(5, 5, 0), (10, 5, 0), (10, 10, 0), (5, 10, 0)])
    assert is_polygon_in_polygon_xy(polygon_contour, polygon_inside)

    polygon_outside = Polygon([(15, 5, 0), (20, 5, 0), (20, 10, 0), (15, 10, 0)])
    assert not is_polygon_in_polygon_xy(polygon_contour, polygon_outside)

    polygon_intersecting = Polygon([(10, 10, 0), (10, 5, 0), (15, 5, 0), (15, 10, 0)])
    assert not is_polygon_in_polygon_xy(polygon_contour, polygon_intersecting)

    # shifting the vertices list of the same polygon shouldn't affect the containment check output anymore
    polygon_intersecting_shifted = Polygon(polygon_intersecting[1:] + polygon_intersecting[:1])
    assert not is_polygon_in_polygon_xy(polygon_contour, polygon_intersecting_shifted)


def test_polygon_touching_concave_boundary_is_not_interior():
    boundary = [(0, 0, 0), (4, 0, 0), (4, 2, 0), (2, 2, 0), (2, 4, 0), (0, 4, 0)]
    triangle = [(1, 0, 0), (2, 1, 0), (1, 1, 0)]

    assert not is_polygon_in_polygon_xy(boundary, triangle)
    assert not is_polygon_in_polygon_xy(boundary[::-1], triangle)
