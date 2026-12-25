from compas.geometry import is_coplanar
from compas.geometry import is_polygon_convex
import pytest


def test_is_coplanar():
    # 4 points that are colinear:
    points = [[0, 0, 0], [0, 1, 0], [0, 2, 0], [0, 4, 0]]

    try:
        is_coplanar(points)
    except IndexError:
        pytest.fail("is_coplanar raised an IndexError")


@pytest.mark.parametrize(
    "points,expected",
    [
        # square with an extra point halfway along the first edge
        ([[0, 0, 0], [1, 0, 0], [2, 0, 0], [2, 2, 0], [0, 2, 0]], True),
        # same outline, with a notch cut into the right side
        ([[0, 0, 0], [1, 0, 0], [2, 0, 0], [1, 1, 0], [2, 2, 0], [0, 2, 0]], False),
        # triangle with an edge midpoint that is only colinear up to rounding
        ([[0.3, 0.9, 0], [0.55, 0.55, 0], [0.8, 0.2, 0], [0.5, 0.9, 0]], True),
    ],
)
def test_is_polygon_convex_does_not_depend_on_first_vertex(points, expected):
    for i in range(len(points)):
        assert is_polygon_convex(points[i:] + points[:i]) is expected
