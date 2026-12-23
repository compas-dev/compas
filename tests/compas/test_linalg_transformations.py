import re
from importlib import import_module

import numpy as np
import pytest

from compas import geometry
from compas import linalg
from compas.datastructures import Mesh
from compas.geometry import Frame
from compas.geometry import Point
from compas.linalg import dehomogenize
from compas.linalg import homogenize
from compas.linalg import local_to_world_coordinates
from compas.linalg import transform_frames
from compas.linalg import transform_points
from compas.linalg import transform_vectors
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
@pytest.mark.parametrize("use_numpy", [False, True])
def test_apply_matrix(count, representation, final_row, use_numpy):
    matrix = np.asarray([*TRANSLATION[:3], final_row])
    points = representation([[1, 2, 3], [-1, -2, -3]] * count)
    vectors = points
    frames = representation([[[1, 2, 3], [-1, 2, 0], [0, 1, 0]]] * count)

    for transform, data, weights in (
        (transform_points, points, 1),
        (transform_vectors, vectors, 0),
        (transform_frames, frames, [1, 0, 0]),
    ):
        before = np.array(data, copy=True)
        xyzw = np.concatenate([before, np.broadcast_to(weights, before.shape[:-1])[..., None]], axis=-1)
        expected = (xyzw @ matrix.T)[..., :3]
        w = (xyzw @ matrix.T)[..., 3:4]
        expected = expected / np.where(w != 0, w, 1)

        actual = transform(data, matrix, use_numpy=use_numpy)

        assert isinstance(actual, np.ndarray if use_numpy or representation is np.asarray else list)
        np.testing.assert_allclose(actual, expected)
        np.testing.assert_array_equal(data, before)


@pytest.mark.parametrize("representation", [list, np.asarray])
@pytest.mark.parametrize("weight", [0.0, 1.0, -2.0, 0.5])
@pytest.mark.parametrize("use_numpy", [False, True])
def test_homogeneous_weight(representation, weight, use_numpy):
    coords = representation([[1, 2, 3], [4, 5, 6]])
    homogeneous = homogenize(coords, w=weight, use_numpy=use_numpy)
    xyz = np.array(coords) * (weight or 1)
    assert isinstance(homogeneous, np.ndarray if use_numpy or representation is np.asarray else list)
    np.testing.assert_allclose(np.asarray(homogeneous)[:, :3], xyz)
    np.testing.assert_allclose(np.asarray(homogeneous)[:, 3], weight)
    np.testing.assert_allclose(dehomogenize(homogeneous, use_numpy=use_numpy), coords)
    if use_numpy:
        restored = dehomogenize(homogeneous.tolist(), use_numpy=True)
        assert isinstance(restored, np.ndarray)
        np.testing.assert_allclose(restored, coords)


def test_dehomogenize_mixed_weights_without_zero_divisions():
    rows = np.array([[2, 4, 6, 2], [1, 2, 3, 0], [-1, -2, -3, -1]])
    with np.errstate(divide="raise", invalid="raise"):
        np.testing.assert_array_equal(dehomogenize(rows), [[1, 2, 3]] * 3)


@pytest.mark.parametrize("count", [1, 256])
@pytest.mark.parametrize("representation", [tuple, np.asarray])
@pytest.mark.parametrize("use_numpy", [False, True])
def test_coordinate_conversion_with_oblique_basis(representation, count, use_numpy):
    frame = [[10, -2, 1], [2, 0, 0], [1, 3, 0]]
    local = representation([[1, 2, 3], [-2, 4, -6]] * count)
    expected_world = [[14, 4, 19], [10, 10, -35]] * count
    world = local_to_world_coordinates(frame, local, use_numpy=use_numpy)
    restored = world_to_local_coordinates(frame, representation(expected_world), use_numpy=use_numpy)
    output_type = np.ndarray if use_numpy or representation is np.asarray else list
    assert isinstance(world, output_type)
    assert isinstance(restored, output_type)
    np.testing.assert_allclose(world, expected_world)
    np.testing.assert_allclose(restored, local)


def test_integer_frame_basis_is_promoted_before_coordinate_conversion():
    frame = np.array([[10, 20, 30], [16, 0, 0], [0, 16, 0]], dtype=np.int16)
    world = [[26.0, 52.0, 798.0]]
    np.testing.assert_allclose(world_to_local_coordinates(frame, world), [[1, 2, 3]])
    np.testing.assert_allclose(world_to_local_coordinates(frame, world, use_numpy=True), [[1, 2, 3]])

    frame[1, 0] = frame[2, 1] = 200
    np.testing.assert_allclose(local_to_world_coordinates(frame, [[1, 2, 3]]), [[210, 420, 120030]])


def test_coordinate_conversion_with_singular_basis():
    with pytest.raises(ValueError, match="singular"):
        world_to_local_coordinates([[0, 0, 0], [1, 0, 0], [2, 0, 0]], [[1, 2, 3]])


def test_geometry_objects_and_empty_batches():
    assert transform_points([Point(1, 2, 3)] * 64, TRANSLATION) == [[5, 7, 9]] * 64
    assert transform_frames([Frame.worldXY()] * 64, TRANSLATION) == [[[4, 5, 6], [1, 0, 0], [0, 1, 0]]] * 64
    assert transform_points([], TRANSLATION) == []
    assert transform_points([], TRANSLATION, use_numpy=True).shape == (0, 3)
    assert transform_frames(np.empty((0, 3, 3)), TRANSLATION).shape == (0, 3, 3)
    assert homogenize(np.empty((0, 3))).shape == (0, 4)
    assert dehomogenize(np.empty((0, 4))).shape == (0, 3)


@pytest.mark.parametrize("count", [1, 256])
def test_transform_accepts_one_shot_matrix_rows(count):
    rows = (iter(row) for row in TRANSLATION)
    assert transform_points([[1, 2, 3]] * count, rows) == [[5, 7, 9]] * count


def test_geometry_numpy_aliases():
    frame = Frame([4, 5, 6], [1, 0, 0], [0, 1, 0])
    cases = [
        ("transform_points", {"points": [Point(1, 2, 3)], "T": TRANSLATION}, [[5, 7, 9]]),
        ("transform_vectors", {"vectors": [[1, 2, 3]], "T": TRANSLATION}, [[1, 2, 3]]),
        ("transform_frames", {"frames": [Frame.worldXY()], "T": TRANSLATION}, [[[4, 5, 6], [1, 0, 0], [0, 1, 0]]]),
        ("world_to_local_coordinates", {"frame": frame, "xyz": [[5, 7, 9]]}, [[1, 2, 3]]),
        ("local_to_world_coordinates", {"frame": frame, "rst": [[1, 2, 3]]}, [[5, 7, 9]]),
    ]
    for name, kwargs, expected in cases:
        alias = name + "_numpy"
        message = f"compas.geometry.{alias} is deprecated. Use compas.linalg.{name}(..., use_numpy=True)."
        with pytest.warns(DeprecationWarning, match=re.escape(message)) as warnings:
            actual = getattr(geometry, alias)(**kwargs)
        assert len(warnings) == 1
        assert warnings[0].filename == __file__
        assert isinstance(actual, np.ndarray)
        np.testing.assert_allclose(actual, expected)


def test_geometry_list_aliases_preserve_release_keywords_and_return_types():
    frame = np.eye(3)[[2, 0, 1]]
    frame[0] = [4, 5, 6]
    cases = [
        ("transform_points", {"points": np.array([[1, 2, 3]]), "T": TRANSLATION}, [[5, 7, 9]]),
        ("transform_vectors", {"vectors": np.array([[1, 2, 3]]), "T": TRANSLATION}, [[1, 2, 3]]),
        ("transform_frames", {"frames": [Frame.worldXY()], "T": TRANSLATION}, [[[4, 5, 6], [1, 0, 0], [0, 1, 0]]]),
        ("world_to_local_coordinates", {"frame": frame, "xyz": np.array([[5, 7, 9]])}, [[1, 2, 3]]),
        ("local_to_world_coordinates", {"frame": frame, "xyz": np.array([[1, 2, 3]])}, [[5, 7, 9]]),
    ]
    for name, kwargs, expected in cases:
        with pytest.warns(DeprecationWarning, match=rf"compas\.geometry\.{name} is deprecated") as warnings:
            result = getattr(geometry, name)(**kwargs)
        assert len(warnings) == 1
        assert isinstance(result, list)
        np.testing.assert_allclose(result, expected)


def test_legacy_homogeneous_weights_and_frame_packing():
    with pytest.warns(DeprecationWarning, match="homogenize_numpy is deprecated"):
        rows = geometry.homogenize_numpy(data=[[2, 4, 6]], w=2)
    np.testing.assert_array_equal(rows, [[2, 4, 6, 2]])
    with pytest.warns(DeprecationWarning, match="dehomogenize_numpy is deprecated"):
        np.testing.assert_array_equal(geometry.dehomogenize_numpy(data=rows), [[1, 2, 3]])
    with pytest.warns(DeprecationWarning, match="homogenize_vectors is deprecated"):
        vectors = linalg.homogenize_vectors(vectors=[[2, 4, 6]], w=2)
    assert vectors == [[1, 2, 3, 2]]
    with pytest.warns(DeprecationWarning, match="dehomogenize_vectors is deprecated"):
        assert linalg.dehomogenize_vectors(vectors=vectors) == [[2, 4, 6]]

    frames = [[[4, 5, 6], [1, 0, 0], [0, 1, 0]]]
    with pytest.warns(DeprecationWarning, match="homogenize_and_flatten_frames_numpy is deprecated"):
        homogeneous_frames = geometry.homogenize_and_flatten_frames_numpy(frames=frames)
    np.testing.assert_array_equal(homogeneous_frames, [[4, 5, 6, 1], [1, 0, 0, 0], [0, 1, 0, 0]])
    with pytest.warns(DeprecationWarning, match="dehomogenize_and_unflatten_frames_numpy is deprecated"):
        np.testing.assert_array_equal(geometry.dehomogenize_and_unflatten_frames_numpy(points_and_vectors=homogeneous_frames), frames)


@pytest.mark.parametrize("name", ["local_to_world_coordinates_numpy", "world_to_local_coordinates_numpy"])
def test_legacy_numpy_coordinate_conversion_preserves_float32(name):
    frame = np.eye(3, dtype=np.float32)[[2, 0, 1]]
    frame[0] = 0
    coordinates = np.array([[1, 2, 3]], dtype=np.float32)
    with pytest.warns(DeprecationWarning, match=rf"{name} is deprecated"):
        result = getattr(geometry, name)(frame, coordinates)
    assert result.dtype == np.float32
    np.testing.assert_array_equal(result, coordinates)


@pytest.mark.parametrize(
    ("module", "name", "replacement_module", "replacement"),
    [
        ("decompositions", "nullspace", "matrices", "nullspace"),
        ("operators", "adjacency_matrix", "matrices", "adjacency_matrix"),
        ("operators", "MatrixResult", "matrices", "MatrixLike"),
        ("operators", "SparseFormat", "matrices", "SparseFormat"),
        ("solvers", "solve_with_known", "matrices", "solve_with_known"),
        ("transformations", "identity_matrix", "matrices", "identity_matrix"),
        ("transformations", "matrix_from_frame", "matrices4x4", "matrix_from_frame"),
    ],
)
def test_release_matrix_submodule_aliases_warn_on_access(module, name, replacement_module, replacement):
    old_module = import_module(f"compas.linalg.{module}")
    canonical = import_module(f"compas.linalg.{replacement_module}")
    message = f"{old_module.__name__}.{name} is deprecated. Use {canonical.__name__}.{replacement} instead."
    with pytest.warns(DeprecationWarning, match=re.escape(message)) as warnings:
        assert getattr(old_module, name) is getattr(canonical, replacement)
    assert warnings[0].filename == __file__


def test_translation_from_matrix_warns_and_retains_released_keyword():
    with pytest.warns(DeprecationWarning, match="translation_from_matrix4x4"):
        assert linalg.translation_from_matrix(M=TRANSLATION) == [4, 5, 6]


def test_mesh_transform_numpy_retains_numpy_vertex_coordinates():
    mesh = Mesh.from_vertices_and_faces([[1, 2, 3]], [])
    mesh.transform_numpy(T=TRANSLATION)
    coordinates = mesh.vertex_coordinates(0)
    assert coordinates == [5, 7, 9]
    assert all(isinstance(value, np.float64) for value in coordinates)
