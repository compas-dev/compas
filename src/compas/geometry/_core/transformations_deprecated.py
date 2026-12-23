"""Deprecated batch transformations with COMPAS 3.0.0 call and return conventions."""

from collections.abc import Iterable
from collections.abc import Sequence
from typing import Any
from typing import Union

from numpy import asarray
from numpy import cross
from numpy import hstack
from numpy import ones
from numpy import tile
from numpy import vectorize
from numpy.typing import ArrayLike
from numpy.typing import NDArray
from typing_extensions import deprecated

from compas.linalg import matrix_from_change_of_basis
from compas.linalg import multiply_matrices
from compas.linalg import transpose_matrix
from compas.typing import RealNumber
from compas.typing import RealSequences

_WORLD_XY = ([0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0])


def _homogenize(xyz: RealSequences, w: float = 1.0) -> list[list[RealNumber]]:
    return [[x * w, y * w, z * w, w] if w else [x, y, z, 0.0] for x, y, z in xyz]


@deprecated("compas.geometry._core.transformations.homogenize is deprecated. Use compas.linalg.homogenize.")
def homogenize(xyz: RealSequences, w: float = 1.0) -> list[list[RealNumber]]:
    """Encode XYZ rows using the old list-based helper."""
    return _homogenize(xyz, w)


def _dehomogenize(xyzw: Sequence[Sequence[RealNumber]]) -> list[list[RealNumber]]:
    return [[x / w, y / w, z / w] if w else [x, y, z] for x, y, z, w in xyzw]


@deprecated("compas.geometry._core.transformations.dehomogenize is deprecated. Use compas.linalg.dehomogenize.")
def dehomogenize(xyzw: Sequence[Sequence[RealNumber]]) -> list[list[RealNumber]]:
    """Decode homogeneous rows into lists."""
    return _dehomogenize(xyzw)


def _homogenize_and_flatten_frames(
    frames: Sequence[Sequence[Sequence[RealNumber]]],
) -> list[list[RealNumber]]:
    def homogenize_frame(frame: Sequence[Sequence[RealNumber]]) -> list[list[RealNumber]]:
        return _homogenize([frame[0]], w=1.0) + _homogenize([frame[1], frame[2]], w=0.0)

    return [v for frame in frames for v in homogenize_frame(frame)]


@deprecated("compas.geometry._core.transformations.homogenize_and_flatten_frames is deprecated. Use compas.linalg.transform_frames.")
def homogenize_and_flatten_frames(
    frames: Sequence[Sequence[Sequence[RealNumber]]],
) -> list[list[RealNumber]]:
    """Pack a sequence of frames into homogeneous rows."""
    return _homogenize_and_flatten_frames(frames)


def _dehomogenize_and_unflatten_frames(
    points_and_vectors: Sequence[Sequence[RealNumber]],
) -> list[list[list[RealNumber]]]:
    frames = _dehomogenize(points_and_vectors)
    return [frames[i : i + 3] for i in range(0, len(frames), 3)]


@deprecated("compas.geometry._core.transformations.dehomogenize_and_unflatten_frames is deprecated. Use compas.linalg.transform_frames.")
def dehomogenize_and_unflatten_frames(
    points_and_vectors: Sequence[Sequence[RealNumber]],
) -> list[list[list[RealNumber]]]:
    """Unpack homogeneous rows into a list of frames."""
    return _dehomogenize_and_unflatten_frames(points_and_vectors)


def _transform_points(points: RealSequences, T: Iterable[Iterable[RealNumber]]) -> list[list[RealNumber]]:
    return _dehomogenize(multiply_matrices(_homogenize(points, w=1.0), transpose_matrix(T)))


@deprecated("compas.geometry.transform_points is deprecated. Use compas.linalg.transform_points.")
def transform_points(points: RealSequences, T: Iterable[Iterable[RealNumber]]) -> list[list[RealNumber]]:
    """Transform points and return a list."""
    return _transform_points(points, T)


@deprecated("compas.geometry.transform_vectors is deprecated. Use compas.linalg.transform_vectors.")
def transform_vectors(vectors: RealSequences, T: Iterable[Iterable[RealNumber]]) -> list[list[RealNumber]]:
    """Transform direction vectors and return a list."""
    return _dehomogenize(multiply_matrices(_homogenize(vectors, w=0.0), transpose_matrix(T)))


@deprecated("compas.geometry.transform_frames is deprecated. Use compas.linalg.transform_frames.")
def transform_frames(frames: Sequence[Sequence[Sequence[RealNumber]]], T: Sequence[Sequence[RealNumber]]) -> list[list[list[RealNumber]]]:
    """Transform frames and return a list."""
    points_and_vectors = _homogenize_and_flatten_frames(frames)
    return _dehomogenize_and_unflatten_frames(multiply_matrices(points_and_vectors, transpose_matrix(T)))


@deprecated("compas.geometry.world_to_local_coordinates is deprecated. Use compas.linalg.world_to_local_coordinates.")
def world_to_local_coordinates(frame: Sequence[Sequence[RealNumber]], xyz: Sequence[Sequence[RealNumber]]) -> list[list[RealNumber]]:
    """Convert world coordinates to local coordinates and return a list."""
    T = matrix_from_change_of_basis(_WORLD_XY, frame)
    return _transform_points(xyz, T)


@deprecated("compas.geometry.local_to_world_coordinates is deprecated. Use compas.linalg.local_to_world_coordinates.")
def local_to_world_coordinates(frame: Sequence[Sequence[RealNumber]], xyz: Sequence[Sequence[RealNumber]]) -> list[list[RealNumber]]:
    """Convert local coordinates to world coordinates and return a list."""
    T = matrix_from_change_of_basis(frame, _WORLD_XY)
    return _transform_points(xyz, T)


def _homogenize_numpy(data: ArrayLike, w: float = 1.0) -> NDArray[Any]:
    data = asarray(data)
    data = hstack((data, w * ones((data.shape[0], 1))))
    return data


@deprecated("compas.geometry.homogenize_numpy is deprecated. Use compas.linalg.homogenize with the current weight convention.")
def homogenize_numpy(data: ArrayLike, w: float = 1.0) -> NDArray[Any]:
    """Append the weight to each XYZ row without scaling the coordinates."""
    return _homogenize_numpy(data, w)


def _dehomogenize_numpy(data: ArrayLike) -> NDArray[Any]:
    def func(a: float) -> float:
        return a if a else 1.0

    func = vectorize(func)

    data = asarray(data)
    return data[:, :-1] / func(data[:, -1]).reshape((-1, 1))


@deprecated("compas.geometry.dehomogenize_numpy is deprecated. Use compas.linalg.dehomogenize(..., use_numpy=True).")
def dehomogenize_numpy(data: ArrayLike) -> NDArray[Any]:
    """Decode the homogeneous rows to a NumPy array."""
    return _dehomogenize_numpy(data)


def _homogenize_and_flatten_frames_numpy(
    frames: Sequence[Sequence[Sequence[float]]],
) -> NDArray[Any]:
    n = len(frames)
    frames_array = asarray(frames).reshape(n * 3, 3)
    extend = tile(asarray([1, 0, 0]).reshape(3, 1), (n, 1))
    return hstack((frames_array, extend))


@deprecated("compas.geometry.homogenize_and_flatten_frames_numpy is deprecated. Use compas.linalg.transform_frames(..., use_numpy=True).")
def homogenize_and_flatten_frames_numpy(
    frames: Sequence[Sequence[Sequence[float]]],
) -> NDArray[Any]:
    """Pack a sequence of frames into a flat NumPy array."""
    return _homogenize_and_flatten_frames_numpy(frames)


def _dehomogenize_and_unflatten_frames_numpy(points_and_vectors: ArrayLike) -> NDArray[Any]:
    frames = _dehomogenize_numpy(points_and_vectors)
    return frames.reshape((int(frames.shape[0] / 3.0), 3, 3))


@deprecated("compas.geometry.dehomogenize_and_unflatten_frames_numpy is deprecated. Use compas.linalg.transform_frames(..., use_numpy=True).")
def dehomogenize_and_unflatten_frames_numpy(points_and_vectors: ArrayLike) -> NDArray[Any]:
    """Unpack homogeneous rows into a NumPy array of frames."""
    return _dehomogenize_and_unflatten_frames_numpy(points_and_vectors)


def _transform_points_numpy(points: ArrayLike, T: Union[Iterable[Iterable[RealNumber]], ArrayLike]) -> NDArray[Any]:
    T = asarray(T)
    points = _homogenize_numpy(points, w=1.0)
    return _dehomogenize_numpy(points.dot(T.T))


@deprecated("compas.geometry.transform_points_numpy is deprecated. Use compas.linalg.transform_points(..., use_numpy=True).")
def transform_points_numpy(points: ArrayLike, T: Union[Iterable[Iterable[RealNumber]], ArrayLike]) -> NDArray[Any]:
    """Transform points and return a NumPy array."""
    return _transform_points_numpy(points, T)


@deprecated("compas.geometry.transform_vectors_numpy is deprecated. Use compas.linalg.transform_vectors(..., use_numpy=True).")
def transform_vectors_numpy(vectors: ArrayLike, T: ArrayLike) -> NDArray[Any]:
    """Transform direction vectors and return a NumPy array."""
    T = asarray(T)
    vectors = _homogenize_numpy(vectors, w=0.0)
    return _dehomogenize_numpy(vectors.dot(T.T))


@deprecated("compas.geometry.transform_frames_numpy is deprecated. Use compas.linalg.transform_frames(..., use_numpy=True).")
def transform_frames_numpy(frames: Sequence[Sequence[Sequence[float]]], T: ArrayLike) -> NDArray[Any]:
    """Transform frames and return a NumPy array."""
    T = asarray(T)
    points_and_vectors = _homogenize_and_flatten_frames_numpy(frames)
    return _dehomogenize_and_unflatten_frames_numpy(points_and_vectors.dot(T.T))


@deprecated("compas.geometry.world_to_local_coordinates_numpy is deprecated. Use compas.linalg.world_to_local_coordinates(..., use_numpy=True).")
def world_to_local_coordinates_numpy(frame: ArrayLike, xyz: ArrayLike) -> NDArray[Any]:
    """Convert world coordinates to local coordinates and return a NumPy array."""
    from scipy.linalg import solve

    frame = asarray(frame)
    origin = frame[0]
    uvw = [frame[1], frame[2], cross(frame[1], frame[2])]
    uvw = asarray(uvw).T
    xyz = asarray(xyz).T - asarray(origin).reshape((-1, 1))
    rst = solve(uvw, xyz)
    return rst.T


@deprecated("compas.geometry.local_to_world_coordinates_numpy is deprecated. Use compas.linalg.local_to_world_coordinates(..., use_numpy=True).")
def local_to_world_coordinates_numpy(frame: ArrayLike, rst: ArrayLike) -> NDArray[Any]:
    """Convert local coordinates to world coordinates and return a NumPy array."""
    frame = asarray(frame)
    origin = frame[0]
    uvw = [frame[1], frame[2], cross(frame[1], frame[2])]

    uvw = asarray(uvw).T
    rst = asarray(rst).T
    xyz = uvw.dot(rst) + asarray(origin).reshape((-1, 1))
    return xyz.T
