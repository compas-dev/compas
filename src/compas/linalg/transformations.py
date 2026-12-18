from collections.abc import Iterable
from collections.abc import Sequence
from typing import TYPE_CHECKING
from typing import Literal
from typing import Union
from typing import cast
from typing import overload

import numpy as np
from typing_extensions import TypeAlias

from compas.typing import IndexedBufferProtocol
from compas.typing import RealNumber
from compas.typing import RealSequence
from compas.typing import RealSequences

from . import matrices
from . import matrices4x4
from ._matrix_compat import _deprecated_matrix_member
from .matrices4x4 import translation_from_matrix
from .vectors import cross_vectors
from .vectors import dot_vectors

if TYPE_CHECKING:
    from compas.typing import FloatingArray
    from compas.typing import RealArray

    from .matrices import identity_matrix
    from .matrices4x4 import axis_and_angle_from_matrix
    from .matrices4x4 import axis_angle_vector_from_matrix
    from .matrices4x4 import basis_vectors_from_matrix
    from .matrices4x4 import compose_matrix
    from .matrices4x4 import decompose_matrix
    from .matrices4x4 import euler_angles_from_matrix
    from .matrices4x4 import matrix_from_axis_and_angle
    from .matrices4x4 import matrix_from_axis_angle_vector
    from .matrices4x4 import matrix_from_basis_vectors
    from .matrices4x4 import matrix_from_change_of_basis
    from .matrices4x4 import matrix_from_euler_angles
    from .matrices4x4 import matrix_from_frame
    from .matrices4x4 import matrix_from_frame_to_frame
    from .matrices4x4 import matrix_from_orthogonal_projection
    from .matrices4x4 import matrix_from_parallel_projection
    from .matrices4x4 import matrix_from_perspective_entries
    from .matrices4x4 import matrix_from_perspective_projection
    from .matrices4x4 import matrix_from_quaternion
    from .matrices4x4 import matrix_from_scale_factors
    from .matrices4x4 import matrix_from_shear
    from .matrices4x4 import matrix_from_shear_entries
    from .matrices4x4 import matrix_from_translation
    from .matrices4x4 import quaternion_from_matrix

__all__ = [
    "dehomogenize",
    "homogenize",
    "local_to_world_coordinates",
    "transform_frames",
    "transform_points",
    "transform_vectors",
    "world_to_local_coordinates",
    # Deprecated matrix functions released at this import path.
    "axis_and_angle_from_matrix",
    "axis_angle_vector_from_matrix",
    "basis_vectors_from_matrix",
    "compose_matrix",
    "decompose_matrix",
    "euler_angles_from_matrix",
    "identity_matrix",
    "matrix_from_axis_and_angle",
    "matrix_from_axis_angle_vector",
    "matrix_from_basis_vectors",
    "matrix_from_change_of_basis",
    "matrix_from_euler_angles",
    "matrix_from_frame",
    "matrix_from_frame_to_frame",
    "matrix_from_orthogonal_projection",
    "matrix_from_parallel_projection",
    "matrix_from_perspective_entries",
    "matrix_from_perspective_projection",
    "matrix_from_quaternion",
    "matrix_from_scale_factors",
    "matrix_from_shear",
    "matrix_from_shear_entries",
    "matrix_from_translation",
    "quaternion_from_matrix",
    "translation_from_matrix",
]

_MatrixRows: TypeAlias = Union[Iterable[Iterable[RealNumber]], "RealArray"]
_CoordinateRows: TypeAlias = Union[IndexedBufferProtocol[RealSequence], Sequence[RealSequence]]

# Include the cost of converting Python inputs and results at the crossover.
_ARRAY_TRANSFORM_MIN = 256
_ARRAY_FRAME_MIN = 64
_ARRAY_WORLD_TO_LOCAL_MIN = 8


def _batch_array(data: object, minimum: int, *, frames: bool = False) -> "Union[RealArray, None]":
    if isinstance(data, np.ndarray):
        return data
    if not isinstance(data, (list, tuple)) or len(data) < minimum:
        return None
    first = data[0]
    if not isinstance(first, (list, tuple)) or (frames and (not first or not isinstance(first[0], (list, tuple)))):
        return None
    try:
        array = np.asarray(data)
    except (TypeError, ValueError):
        return None
    if array.dtype.kind not in "iuf" or array.shape[1:] != ((3, 3) if frames else (3,)):
        return None
    return cast("RealArray", array)


def _numeric_rows(data: "RealArray", shape: tuple[int, ...]) -> "FloatingArray":
    if data.shape == (0,):
        return np.empty((0, *shape))
    if data.shape[1:] != shape:
        raise ValueError(f"Expected batch data with shape (N, {', '.join(map(str, shape))}).")
    return np.asarray(data, dtype=np.result_type(data.dtype, np.float64))


def _dehomogenize_array(xyzw: "FloatingArray") -> "FloatingArray":
    xyz = xyzw[..., :3].copy()
    weights = xyzw[..., 3:4]
    np.divide(xyz, weights, out=xyz, where=weights != 0)
    return xyz


@overload
def homogenize(xyz: "RealArray", w: float = 1.0, *, use_numpy: bool = False) -> "FloatingArray": ...


@overload
def homogenize(xyz: RealSequences, w: float = 1.0, *, use_numpy: Literal[True]) -> "FloatingArray": ...


@overload
def homogenize(xyz: _CoordinateRows, w: float = 1.0, *, use_numpy: Literal[False] = False) -> list[list[RealNumber]]: ...


@overload
def homogenize(xyz: RealSequences, w: float = 1.0, *, use_numpy: bool) -> "Union[FloatingArray, list[list[RealNumber]]]": ...


def homogenize(xyz: RealSequences, w: float = 1.0, *, use_numpy: bool = False) -> "Union[FloatingArray, list[list[RealNumber]]]":
    """Encode XYZ coordinates as homogeneous rows.

    Parameters
    ----------
    xyz
        Points or vectors with three components per row.
    w
        Homogeneous weight. Use zero for a direction.

    use_numpy
        Use NumPy and return an array even for a sequence input.

    Returns
    -------
    list[list[float]]
        Homogeneous rows for a sequence input with `use_numpy=False`.
    numpy.ndarray
        Homogeneous rows of shape `(N, 4)` for an array input or with `use_numpy=True`.

    Notes
    -----
    At a nonzero weight the row is `[w*x, w*y, w*z, w]`. At zero
    weight the row is `[x, y, z, 0]`.

    """
    if use_numpy:
        xyz = np.asarray(xyz)
    if isinstance(xyz, np.ndarray):
        coordinates = _numeric_rows(xyz, (3,))
        xyzw = np.empty((len(coordinates), 4), dtype=coordinates.dtype)
        xyzw[:, :3] = coordinates * w if w else coordinates
        xyzw[:, 3] = w
        return xyzw
    if w:
        return [[x * w, y * w, z * w, w] for x, y, z in xyz]
    return [[x, y, z, 0.0] for x, y, z in xyz]


@overload
def dehomogenize(xyzw: "RealArray", *, use_numpy: bool = False) -> "FloatingArray": ...


@overload
def dehomogenize(xyzw: RealSequences, *, use_numpy: Literal[True]) -> "FloatingArray": ...


@overload
def dehomogenize(xyzw: _CoordinateRows, *, use_numpy: Literal[False] = False) -> list[list[RealNumber]]: ...


@overload
def dehomogenize(xyzw: RealSequences, *, use_numpy: bool) -> "Union[FloatingArray, list[list[RealNumber]]]": ...


def dehomogenize(xyzw: RealSequences, *, use_numpy: bool = False) -> "Union[FloatingArray, list[list[RealNumber]]]":
    """Decode homogeneous rows to XYZ coordinates.

    Parameters
    ----------
    xyzw
        Homogeneous rows with four components per row.

    use_numpy
        Use NumPy and return an array even for a sequence input.

    Returns
    -------
    list[list[float]]
        XYZ rows for a sequence input with `use_numpy=False`.
    numpy.ndarray
        XYZ rows of shape `(N, 3)` for an array input or with `use_numpy=True`.

    Notes
    -----
    The first three components are divided by the fourth when it is
    nonzero. Zero-weight rows retain their first three components.

    """
    if use_numpy:
        xyzw = np.asarray(xyzw)
    if isinstance(xyzw, np.ndarray):
        return _dehomogenize_array(_numeric_rows(xyzw, (4,)))
    return [[x / w, y / w, z / w] if w else [x, y, z] for x, y, z, w in xyzw]


def _matrix_rows(T: _MatrixRows) -> list[tuple[RealNumber, ...]]:
    rows = [tuple(row) for row in T]
    if len(rows) != 4 or any(len(row) != 4 for row in rows):
        raise ValueError("Expected a 4x4 transformation matrix.")
    return rows


def _matrix_array(T: _MatrixRows) -> "FloatingArray":
    matrix = np.asarray(T if isinstance(T, np.ndarray) else _matrix_rows(T))
    if matrix.shape != (4, 4):
        raise ValueError("Expected a 4x4 transformation matrix.")
    return np.asarray(matrix, dtype=np.result_type(matrix.dtype, np.float64))


def _apply_matrix(xyz: Iterable[RealSequence], T: Sequence[Sequence[RealNumber]], w: float) -> list[list[RealNumber]]:
    a, b, c, d = T
    affine = tuple(d) == (0, 0, 0, 1)
    result = []
    for x, y, z in xyz:
        X = a[0] * x + a[1] * y + a[2] * z + a[3] * w
        Y = b[0] * x + b[1] * y + b[2] * z + b[3] * w
        Z = c[0] * x + c[1] * y + c[2] * z + c[3] * w
        weight = 0 if affine else d[0] * x + d[1] * y + d[2] * z + d[3] * w
        result.append([X / weight, Y / weight, Z / weight] if weight else [X, Y, Z])
    return result


def _apply_matrix_array(xyz: "FloatingArray", T: "FloatingArray", weights: "Union[float, FloatingArray]") -> "FloatingArray":
    if tuple(T[3]) == (0, 0, 0, 1):
        result = xyz @ T[:3, :3].T
        if isinstance(weights, np.ndarray) or weights:
            result += weights * T[:3, 3]
        return result

    xyzw = np.empty((*xyz.shape[:-1], 4), dtype=xyz.dtype)
    xyzw[..., :3] = xyz
    xyzw[..., 3:4] = weights
    return _dehomogenize_array(xyzw @ T.T)


def _transform_rows(xyz: RealSequences, T: _MatrixRows, w: float, use_numpy: bool) -> "Union[FloatingArray, list[list[RealNumber]]]":
    if use_numpy:
        xyz = np.asarray(xyz)
    data = _batch_array(xyz, _ARRAY_TRANSFORM_MIN)
    if data is not None:
        points = _numeric_rows(data, (3,))
        result = _apply_matrix_array(points, _matrix_array(T), w)
        return result if isinstance(xyz, np.ndarray) else result.tolist()
    return _apply_matrix(xyz, _matrix_rows(T), w)


@overload
def transform_points(points: "RealArray", T: _MatrixRows, *, use_numpy: bool = False) -> "FloatingArray": ...


@overload
def transform_points(points: RealSequences, T: _MatrixRows, *, use_numpy: Literal[True]) -> "FloatingArray": ...


@overload
def transform_points(points: _CoordinateRows, T: _MatrixRows, *, use_numpy: Literal[False] = False) -> list[list[RealNumber]]: ...


@overload
def transform_points(points: RealSequences, T: _MatrixRows, *, use_numpy: bool) -> "Union[FloatingArray, list[list[RealNumber]]]": ...


def transform_points(points: RealSequences, T: _MatrixRows, *, use_numpy: bool = False) -> "Union[FloatingArray, list[list[RealNumber]]]":
    """Transform a batch of points with a 4x4 matrix.

    Parameters
    ----------
    points
        The XYZ rows of the points.
    T
        The 4x4 transformation matrix.

    use_numpy
        Use NumPy and return an array even for a sequence input.

    Returns
    -------
    list[list[float]]
        The transformed points for a sequence input with `use_numpy=False`.
    numpy.ndarray
        The transformed points of shape `(N, 3)` for an array input or with `use_numpy=True`.

    """
    return _transform_rows(points, T, 1.0, use_numpy)


@overload
def transform_vectors(vectors: "RealArray", T: _MatrixRows, *, use_numpy: bool = False) -> "FloatingArray": ...


@overload
def transform_vectors(vectors: RealSequences, T: _MatrixRows, *, use_numpy: Literal[True]) -> "FloatingArray": ...


@overload
def transform_vectors(vectors: _CoordinateRows, T: _MatrixRows, *, use_numpy: Literal[False] = False) -> list[list[RealNumber]]: ...


@overload
def transform_vectors(vectors: RealSequences, T: _MatrixRows, *, use_numpy: bool) -> "Union[FloatingArray, list[list[RealNumber]]]": ...


def transform_vectors(vectors: RealSequences, T: _MatrixRows, *, use_numpy: bool = False) -> "Union[FloatingArray, list[list[RealNumber]]]":
    """Transform a batch of direction vectors with a 4x4 matrix.

    Parameters
    ----------
    vectors
        The XYZ rows of the direction vectors.
    T
        The 4x4 transformation matrix.

    use_numpy
        Use NumPy and return an array even for a sequence input.

    Returns
    -------
    list[list[float]]
        The transformed direction vectors for a sequence input with `use_numpy=False`.
    numpy.ndarray
        The transformed direction vectors of shape `(N, 3)` for an array input or with `use_numpy=True`.

    """
    return _transform_rows(vectors, T, 0.0, use_numpy)


@overload
def transform_frames(frames: "RealArray", T: _MatrixRows, *, use_numpy: bool = False) -> "FloatingArray": ...


@overload
def transform_frames(frames: "Union[Sequence[RealSequences], RealArray]", T: _MatrixRows, *, use_numpy: Literal[True]) -> "FloatingArray": ...


@overload
def transform_frames(frames: Sequence[RealSequences], T: _MatrixRows, *, use_numpy: Literal[False] = False) -> list[list[list[RealNumber]]]: ...


@overload
def transform_frames(frames: "Union[Sequence[RealSequences], RealArray]", T: _MatrixRows, *, use_numpy: bool) -> "Union[FloatingArray, list[list[list[RealNumber]]]]": ...


def transform_frames(frames: "Union[Sequence[RealSequences], RealArray]", T: _MatrixRows, *, use_numpy: bool = False) -> "Union[FloatingArray, list[list[list[RealNumber]]]]":
    """Transform a batch of frame origins and axes with a 4x4 matrix.

    Parameters
    ----------
    frames
        Frames stored as a point followed by two direction vectors.
    T
        The 4x4 transformation matrix.

    use_numpy
        Use NumPy and return an array even for a sequence input.

    Returns
    -------
    list[list[list[float]]]
        The transformed frame rows for a sequence input with `use_numpy=False`.
    numpy.ndarray
        The transformed frame rows of shape `(N, 3, 3)` for an array input or with `use_numpy=True`.

    """
    if use_numpy:
        frames = np.asarray(frames)
    data = _batch_array(frames, _ARRAY_FRAME_MIN, frames=True)
    if data is not None:
        coordinates = _numeric_rows(data, (3, 3))
        weights = np.array([[1.0], [0.0], [0.0]])
        result = _apply_matrix_array(coordinates, _matrix_array(T), weights)
        return result if isinstance(frames, np.ndarray) else result.tolist()
    rows = _matrix_rows(T)
    return [_apply_matrix([frame[0]], rows, 1.0) + _apply_matrix([frame[1], frame[2]], rows, 0.0) for frame in frames]


def _frame_basis(frame: "Union[_CoordinateRows, RealArray]") -> tuple[RealSequence, RealSequence, RealSequence, list[RealNumber]]:
    if isinstance(frame, np.ndarray):
        frame = frame.astype(float, copy=False)
    origin, xaxis, yaxis = frame
    return origin, xaxis, yaxis, cross_vectors(xaxis, yaxis)


@overload
def world_to_local_coordinates(frame: RealSequences, xyz: "RealArray", *, use_numpy: bool = False) -> "FloatingArray": ...


@overload
def world_to_local_coordinates(frame: RealSequences, xyz: RealSequences, *, use_numpy: Literal[True]) -> "FloatingArray": ...


@overload
def world_to_local_coordinates(frame: RealSequences, xyz: _CoordinateRows, *, use_numpy: Literal[False] = False) -> list[list[RealNumber]]: ...


@overload
def world_to_local_coordinates(frame: RealSequences, xyz: RealSequences, *, use_numpy: bool) -> "Union[FloatingArray, list[list[RealNumber]]]": ...


def world_to_local_coordinates(frame: RealSequences, xyz: RealSequences, *, use_numpy: bool = False) -> "Union[FloatingArray, list[list[RealNumber]]]":
    """Convert a batch of coordinates from world to local coordinates.

    Parameters
    ----------
    frame
        Origin, x-axis, and y-axis of the local coordinate system. The
        z-axis is their cross product.
    xyz
        The points in world coordinates.

    use_numpy
        Use NumPy and return an array even for a sequence input.

    Returns
    -------
    list[list[float]]
        The local coordinates for a sequence input with `use_numpy=False`.
    numpy.ndarray
        The local coordinates of shape `(N, 3)` for an array input or with `use_numpy=True`.

    Raises
    ------
    ValueError
        If the frame basis is singular.

    """
    origin, xaxis, yaxis, zaxis = _frame_basis(frame)
    u = cross_vectors(yaxis, zaxis)
    v = cross_vectors(zaxis, xaxis)
    determinant = dot_vectors(zaxis, zaxis)
    if determinant == 0:
        raise ValueError("The frame basis is singular.")
    basis = [[component / determinant for component in axis] for axis in (u, v, zaxis)]
    if use_numpy:
        xyz = np.asarray(xyz)
    data = _batch_array(xyz, _ARRAY_WORLD_TO_LOCAL_MIN)
    if data is not None:
        centered = _numeric_rows(data, (3,)) - np.asarray(list(origin))
        result = centered @ np.asarray(basis).T
        return result if isinstance(xyz, np.ndarray) else result.tolist()
    ox, oy, oz = origin
    centered_rows = ((x - ox, y - oy, z - oz) for x, y, z in xyz)
    return [[dot_vectors(row, point) for row in basis] for point in centered_rows]


@overload
def local_to_world_coordinates(frame: RealSequences, rst: "RealArray", *, use_numpy: bool = False) -> "FloatingArray": ...


@overload
def local_to_world_coordinates(frame: RealSequences, rst: RealSequences, *, use_numpy: Literal[True]) -> "FloatingArray": ...


@overload
def local_to_world_coordinates(frame: RealSequences, rst: _CoordinateRows, *, use_numpy: Literal[False] = False) -> list[list[RealNumber]]: ...


@overload
def local_to_world_coordinates(frame: RealSequences, rst: RealSequences, *, use_numpy: bool) -> "Union[FloatingArray, list[list[RealNumber]]]": ...


def local_to_world_coordinates(frame: RealSequences, rst: RealSequences, *, use_numpy: bool = False) -> "Union[FloatingArray, list[list[RealNumber]]]":
    """Convert a batch of coordinates from local to world coordinates.

    Parameters
    ----------
    frame
        Origin, x-axis, and y-axis of the local coordinate system. The
        z-axis is their cross product.
    rst
        The points in local coordinates.

    use_numpy
        Use NumPy and return an array even for a sequence input.

    Returns
    -------
    list[list[float]]
        The world coordinates for a sequence input with `use_numpy=False`.
    numpy.ndarray
        The world coordinates of shape `(N, 3)` for an array input or with `use_numpy=True`.

    """
    origin, xaxis, yaxis, zaxis = _frame_basis(frame)
    matrix = [[x, y, z, p] for x, y, z, p in zip(xaxis, yaxis, zaxis, origin)]
    return _transform_rows(rst, [*matrix, [0.0, 0.0, 0.0, 1.0]], 1.0, use_numpy)


def __getattr__(name: str) -> object:
    """Resolve a deprecated matrix function at its old import path."""
    if name not in __all__:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    source = matrices if name == "identity_matrix" else matrices4x4
    return _deprecated_matrix_member(__name__, name, source)


def __dir__() -> list[str]:
    """Include the deprecated names in module introspection."""
    return sorted({*globals(), *__all__})
