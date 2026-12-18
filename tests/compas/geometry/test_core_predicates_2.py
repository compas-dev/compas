# from compas.geometry import Circle
# from compas.geometry import Plane
# from compas.geometry import Point
import numpy as np

from compas.geometry import Point
from compas.geometry import Polygon

# from compas.geometry import Vector
from compas.geometry import is_point_in_circle_xy, is_polygon_in_polygon_xy
from compas.geometry import point_to_polygon_relationship_xy
from compas.geometry._core.predicates_2 import is_intersection_segment_segment_xy
from compas.tolerance import TOL


def test_is_point_in_circle_xy():
    pt = [1, 2, 0]  # only testing in xy
    circle = [[[2, 2, 10], [0, 0, 1]], 4.7]

    assert is_point_in_circle_xy(pt, circle)

    pt_outside = [15, 15, 0]
    assert not is_point_in_circle_xy(pt_outside, circle)


def test_point_to_polygon_relationship_xy_classifies_concave_polygon_in_both_windings():
    contour = [(0, 0, 0), (4, 0, 0), (4, 4, 0), (2, 2, 0), (0, 4, 0)]

    for polygon in (Polygon(contour), Polygon(contour[::-1])):
        assert point_to_polygon_relationship_xy(Point(2, 1, 10), polygon, tol=0) == 1
        assert point_to_polygon_relationship_xy(Point(2, 3, 10), polygon, tol=0) == -1
        assert point_to_polygon_relationship_xy(Point(1, 3, 10), polygon, tol=0) == 0
        assert point_to_polygon_relationship_xy(Point(2, 0, 10), polygon, tol=0) == 0
        assert point_to_polygon_relationship_xy(Point(0, 2, 10), polygon, tol=0) == 0


def test_point_to_polygon_relationship_xy_uses_distance_to_segments_and_vertices():
    square = [(0, 0, 0), (4, 0, 0), (4, 4, 0), (0, 4, 0)]
    tol = 0.125

    assert point_to_polygon_relationship_xy((-0.125, 2, 0), square, tol=tol) == 0
    assert point_to_polygon_relationship_xy((0.0625, 2, 0), square, tol=tol) == 0
    assert point_to_polygon_relationship_xy((4.0625, -0.0625, 0), square, tol=tol) == 0
    assert point_to_polygon_relationship_xy((4.125, -0.125, 0), square, tol=tol) == -1


def test_point_to_polygon_relationship_xy_allows_overriding_default_tolerance_with_zero():
    square = [(0, 0, 0), (4, 0, 0), (4, 4, 0), (0, 4, 0)]
    point = (-0.0625, 2, 0)

    with TOL.temporary(absolute=0.125):
        assert point_to_polygon_relationship_xy(point, square) == 0
        assert point_to_polygon_relationship_xy(point, square, tol=0) == -1


def test_point_to_polygon_relationship_xy_avoids_projection_rounding_at_zero_tolerance():
    triangle = [(0, 0, 0), (10, 90, 0), (0, 90, 0)]

    assert point_to_polygon_relationship_xy((7, 63, 0), triangle, tol=0) == 0


def test_point_to_polygon_relationship_xy_accepts_fixed_width_coordinates():
    square = np.array([(0, 0, 0), (80_000, 0, 0), (80_000, 80_000, 0), (0, 80_000, 0)], dtype=np.int32)
    point = np.array([40_000, -1, 0], dtype=np.int32)

    assert point_to_polygon_relationship_xy(point, square, tol=1) == 0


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
