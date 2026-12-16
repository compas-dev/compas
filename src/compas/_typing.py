"""Scalar and structural buffer types shared by COMPAS modules."""

from collections.abc import Iterator
from collections.abc import Sequence
from os import PathLike
from typing import Any
from typing import Protocol
from typing import SupportsIndex
from typing import TypeVar
from typing import Union
from typing import overload
from typing import runtime_checkable

import numpy as np
from numpy.typing import NDArray
from typing_extensions import TypeAlias

FilePath: TypeAlias = Union[str, PathLike[str]]

RealInput: TypeAlias = Union[int, float, np.integer[Any], np.floating[Any]]
IntegralInput: TypeAlias = Union[int, np.integer[Any]]

NumericArray: TypeAlias = NDArray[Union[np.integer[Any], np.floating[Any]]]
FloatingArray: TypeAlias = NDArray[np.floating[Any]]
IntegerArray: TypeAlias = NDArray[np.integer[Any]]
Float64Array: TypeAlias = NDArray[np.float64]
Int32Array: TypeAlias = NDArray[np.int32]

_BufferItem = TypeVar("_BufferItem", covariant=True)
T_co = TypeVar("T_co", bound=RealInput, covariant=True)


class _IndexedBuffer(Protocol[_BufferItem]):
    def __len__(self) -> int: ...

    def __iter__(self) -> Iterator[_BufferItem]: ...

    def __getitem__(self, key: int) -> _BufferItem: ...


@runtime_checkable
class CoordinateProtocol(_IndexedBuffer[T_co], Protocol[T_co]):
    """An indexed numeric sequence with slicing."""

    @overload
    def __getitem__(self, key: int) -> T_co: ...

    @overload
    def __getitem__(self, key: slice) -> Sequence[T_co]: ...


FloatSequenceLike: TypeAlias = Union[CoordinateProtocol[RealInput], Sequence[RealInput], NumericArray]
PointLike: TypeAlias = FloatSequenceLike
VectorLike: TypeAlias = FloatSequenceLike


@runtime_checkable
class PointsProtocol(_IndexedBuffer[PointLike], Protocol):
    """An indexed collection of point coordinates."""


PointsLike: TypeAlias = Union[PointsProtocol, Sequence[PointLike], NumericArray]


class PointGroupsProtocol(_IndexedBuffer[PointsLike], Protocol):
    """An indexed collection of point groups."""


PointGroupsLike: TypeAlias = Union[PointGroupsProtocol, Sequence[PointsLike], NumericArray]


class IndicesProtocol(_IndexedBuffer[SupportsIndex], Protocol):
    """An indexed collection of integer indices."""


IndicesLike: TypeAlias = Union[IndicesProtocol, Sequence[SupportsIndex], IntegerArray]


class IndexGroupsProtocol(_IndexedBuffer[IndicesLike], Protocol):
    """An indexed collection of index groups."""


IndexGroupsLike: TypeAlias = Union[IndexGroupsProtocol, Sequence[IndicesLike], IntegerArray]

VerticesFaces: TypeAlias = tuple[PointsLike, IndexGroupsLike]
SphereData: TypeAlias = tuple[PointLike, RealInput]
RayData: TypeAlias = tuple[PointLike, VectorLike]
RayMeshHit: TypeAlias = tuple[int, float, float, float]
