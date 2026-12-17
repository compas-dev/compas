import numpy as np
import pytest

from compas.geometry import Frame
from compas.geometry import Point
from compas.linalg import dehomogenize
from compas.linalg import homogenize
from compas.linalg import local_to_world_coordinates
from compas.linalg import transform_frames_with_matrix4x4
from compas.linalg import transform_points_with_matrix4x4
from compas.linalg import transform_vectors_with_matrix4x4
from compas.linalg import world_to_local_coordinates

TRANSLATION = [
    [1.0, 0.0, 0.0, 4.0],
    [0.0, 1.0, 0.0, 5.0],
    [0.0, 0.0, 1.0, 6.0],
    [0.0, 0.0, 0.0, 1.0],
]


@pytest.mark.parametrize("count", [1, 128])
@pytest.mark.parametrize("representation", [list, tuple, np.asarray])
@pytest.mark.parametrize("final_row", [[0, 0, 0, 1], [1, 0, 0, 1]])
def test_apply_matrix(count, representation, final_row):
    matrix = np.asarray([*TRANSLATION[:3], final_row])
    points = representation([[1, 2, 3], [-1, -2, -3]] * count)
    vectors = points
    frames = representation([[[1, 2, 3], [-1, 2, 0], [0, 1, 0]]] * count)

    for transform, data, weights in (
        (transform_points_with_matrix4x4, points, 1),
        (transform_vectors_with_matrix4x4, vectors, 0),
        (transform_frames_with_matrix4x4, frames, [1, 0, 0]),
    ):
        before = np.array(data, copy=True)
        xyzw = np.concatenate([before, np.broadcast_to(weights, before.shape[:-1])[..., None]], axis=-1)
        expected = (xyzw @ matrix.T)[..., :3]
        w = (xyzw @ matrix.T)[..., 3:4]
        expected = expected / np.where(w != 0, w, 1)

        actual = transform(data, matrix)

        assert isinstance(actual, np.ndarray if representation is np.asarray else list)
        np.testing.assert_allclose(actual, expected)
        np.testing.assert_array_equal(data, before)


@pytest.mark.parametrize("representation", [list, np.asarray])
@pytest.mark.parametrize("weight", [0.0, 1.0, -2.0, 0.5])
def test_homogeneous_weight(representation, weight):
    coords = representation([[1, 2, 3], [4, 5, 6]])
    homogeneous = homogenize(coords, w=weight)
    xyz = np.array(coords) * (weight or 1)
    assert isinstance(homogeneous, np.ndarray if representation is np.asarray else list)
    np.testing.assert_allclose(np.asarray(homogeneous)[:, :3], xyz)
    np.testing.assert_allclose(np.asarray(homogeneous)[:, 3], weight)
    np.testing.assert_allclose(dehomogenize(homogeneous), coords)


def test_dehomogenize_mixed_weights_without_zero_divisions():
    rows = np.array([[2, 4, 6, 2], [1, 2, 3, 0], [-1, -2, -3, -1]])
    with np.errstate(divide="raise", invalid="raise"):
        np.testing.assert_array_equal(dehomogenize(rows), [[1, 2, 3]] * 3)


@pytest.mark.parametrize("count", [1, 256])
@pytest.mark.parametrize("representation", [tuple, np.asarray])
def test_coordinate_conversion_with_oblique_basis(representation, count):
    frame = [[10, -2, 1], [2, 0, 0], [1, 3, 0]]
    local = representation([[1, 2, 3], [-2, 4, -6]] * count)
    world = local_to_world_coordinates(frame, local)
    np.testing.assert_allclose(world, [[14, 4, 19], [10, 10, -35]] * count)
    np.testing.assert_allclose(world_to_local_coordinates(frame, world), local)
    assert isinstance(world, np.ndarray if representation is np.asarray else list)


def test_coordinate_conversion_with_singular_basis():
    with pytest.raises(ValueError, match="singular"):
        world_to_local_coordinates([[0, 0, 0], [1, 0, 0], [2, 0, 0]], [[1, 2, 3]])


def test_geometry_objects_and_empty_batches():
    assert transform_points_with_matrix4x4([Point(1, 2, 3)] * 64, TRANSLATION) == [[5, 7, 9]] * 64
    assert transform_frames_with_matrix4x4([Frame.worldXY()] * 64, TRANSLATION) == [[[4, 5, 6], [1, 0, 0], [0, 1, 0]]] * 64
    assert transform_points_with_matrix4x4([], TRANSLATION) == []
    assert transform_frames_with_matrix4x4(np.empty((0, 3, 3)), TRANSLATION).shape == (0, 3, 3)
    assert homogenize(np.empty((0, 3))).shape == (0, 4)
    assert dehomogenize(np.empty((0, 4))).shape == (0, 3)


@pytest.mark.parametrize("count", [1, 256])
def test_transform_accepts_one_shot_matrix_rows(count):
    rows = (iter(row) for row in TRANSLATION)
    assert transform_points_with_matrix4x4([[1, 2, 3]] * count, rows) == [[5, 7, 9]] * count
