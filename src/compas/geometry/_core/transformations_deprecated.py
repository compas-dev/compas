"""Deprecated NumPy transformation functions exposed by compas.geometry."""

from collections.abc import Iterable
from collections.abc import Sequence
from typing import TYPE_CHECKING
from typing import Union
from warnings import warn

from compas import linalg
from compas.typing import PointsLike
from compas.typing import RealInput

if TYPE_CHECKING:
    from compas.typing import FloatingArray
    from compas.typing import NumericArray


def transform_points_numpy(points: PointsLike, T: "Union[Iterable[Iterable[RealInput]], NumericArray]") -> "FloatingArray":
    """Transform points with NumPy.

    Deprecated. Use `compas.linalg.transform_points` with `use_numpy=True`.

    Parameters
    ----------
    points
        The XYZ coordinates of the points.
    T
        The 4x4 transformation matrix.

    Returns
    -------
    numpy.ndarray
        The transformed points with shape `(N, 3)`.

    See Also
    --------
    [`transform_points`][compas.linalg.transform_points]

    """
    warn(
        "compas.geometry.transform_points_numpy is deprecated. Use compas.linalg.transform_points(..., use_numpy=True).",
        DeprecationWarning,
        stacklevel=2,
    )
    return linalg.transform_points(points, T, use_numpy=True)


def transform_vectors_numpy(vectors: PointsLike, T: "Union[Iterable[Iterable[RealInput]], NumericArray]") -> "FloatingArray":
    """Transform direction vectors with NumPy.

    Deprecated. Use `compas.linalg.transform_vectors` with `use_numpy=True`.

    Parameters
    ----------
    vectors
        The XYZ components of the vectors.
    T
        The 4x4 transformation matrix.

    Returns
    -------
    numpy.ndarray
        The transformed vectors with shape `(N, 3)`.

    See Also
    --------
    [`transform_vectors`][compas.linalg.transform_vectors]

    """
    warn(
        "compas.geometry.transform_vectors_numpy is deprecated. Use compas.linalg.transform_vectors(..., use_numpy=True).",
        DeprecationWarning,
        stacklevel=2,
    )
    return linalg.transform_vectors(vectors, T, use_numpy=True)


def transform_frames_numpy(frames: "Union[Sequence[PointsLike], NumericArray]", T: "Union[Iterable[Iterable[RealInput]], NumericArray]") -> "FloatingArray":
    """Transform frame origins and axes with NumPy.

    Deprecated. Use `compas.linalg.transform_frames` with `use_numpy=True`.

    Parameters
    ----------
    frames
        Frames stored as a point followed by two direction vectors.
    T
        The 4x4 transformation matrix.

    Returns
    -------
    numpy.ndarray
        The transformed frame rows with shape `(N, 3, 3)`.

    See Also
    --------
    [`transform_frames`][compas.linalg.transform_frames]

    """
    warn(
        "compas.geometry.transform_frames_numpy is deprecated. Use compas.linalg.transform_frames(..., use_numpy=True).",
        DeprecationWarning,
        stacklevel=2,
    )
    return linalg.transform_frames(frames, T, use_numpy=True)


def world_to_local_coordinates_numpy(frame: PointsLike, xyz: PointsLike) -> "FloatingArray":
    """Convert world coordinates to local coordinates with NumPy.

    Deprecated. Use `compas.linalg.world_to_local_coordinates` with `use_numpy=True`.

    Parameters
    ----------
    frame
        The origin, x-axis, and y-axis of the local coordinate system.
    xyz
        The points in world coordinates.

    Returns
    -------
    numpy.ndarray
        The local coordinates with shape `(N, 3)`.

    See Also
    --------
    [`world_to_local_coordinates`][compas.linalg.world_to_local_coordinates]

    """
    warn(
        "compas.geometry.world_to_local_coordinates_numpy is deprecated. Use compas.linalg.world_to_local_coordinates(..., use_numpy=True).",
        DeprecationWarning,
        stacklevel=2,
    )
    return linalg.world_to_local_coordinates(frame, xyz, use_numpy=True)


def local_to_world_coordinates_numpy(frame: PointsLike, rst: PointsLike) -> "FloatingArray":
    """Convert local coordinates to world coordinates with NumPy.

    Deprecated. Use `compas.linalg.local_to_world_coordinates` with `use_numpy=True`.

    Parameters
    ----------
    frame
        The origin, x-axis, and y-axis of the local coordinate system.
    rst
        The points in local coordinates.

    Returns
    -------
    numpy.ndarray
        The world coordinates with shape `(N, 3)`.

    See Also
    --------
    [`local_to_world_coordinates`][compas.linalg.local_to_world_coordinates]

    """
    warn(
        "compas.geometry.local_to_world_coordinates_numpy is deprecated. Use compas.linalg.local_to_world_coordinates(..., use_numpy=True).",
        DeprecationWarning,
        stacklevel=2,
    )
    return linalg.local_to_world_coordinates(frame, rst, use_numpy=True)
