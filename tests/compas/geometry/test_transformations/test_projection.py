import pytest

from compas.geometry import Point
from compas.geometry import Projection
from compas.tolerance import TOL


def test_projection_orthogonal():
    point = [0, 0, 0]
    normal = [0, 0, 1]
    P = Projection.from_plane((point, normal))
    assert P.matrix == [
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 1.0, 0.0, 0.0],
        [0.0, 0.0, 0.0, 0.0],
        [0.0, 0.0, 0.0, 1.0],
    ]


def test_projection_parallel():
    point = [0, 0, 0]
    normal = [0, 0, 1]
    direction = [1, 1, 1]
    P = Projection.from_plane_and_direction((point, normal), direction)
    assert P.matrix == [
        [1.0, 0.0, -1.0, 0.0],
        [0.0, 1.0, -1.0, 0.0],
        [0.0, 0.0, 0.0, 0.0],
        [0.0, 0.0, 0.0, 1.0],
    ]


@pytest.mark.parametrize("height", [-2.0, 2.0])
def test_projection_perspective(height):
    plane = ([1, 1, 2], [0, 0, 3])
    projection = Projection.from_plane_and_point(plane, [2, 4, 2 + height])
    assert Point(4, 8, 2 - height).transformed(projection) == Point(3, 6, 2)


@pytest.mark.parametrize("z", [-2.0, -2.0 + 0.5 * TOL.absolute])
def test_perspective_projection_rejects_center_on_plane(z):
    plane = ([4, 2, 0], [3, 3, 3])
    with pytest.raises(ValueError, match="center of projection"):
        Projection.from_plane_and_point(plane, [5, 3, z])


def test_perspective_projection_rejects_zero_normal():
    with pytest.raises(ValueError, match="plane normal"):
        Projection.from_plane_and_point(([0, 0, 0], [0, 0, 0]), [1, 2, 3])


def test_projection_entries():
    persp1 = [0.3, 0.1, 0.1, 1]
    P1 = Projection.from_entries(persp1)
    assert P1.matrix == [
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 1.0, 0.0, 0.0],
        [0.0, 0.0, 1.0, 0.0],
        [0.3, 0.1, 0.1, 1.0],
    ]
