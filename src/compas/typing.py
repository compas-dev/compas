"""Public scalar and structural buffer types for COMPAS APIs."""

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

__all__ = [
    "FilePath",
    "Float64Array",
    "FloatingArray",
    "IndexSequence",
    "IndexSequences",
    "IndexedBufferProtocol",
    "Int32Array",
    "IntegerArray",
    "IntegralNumber",
    "RayData",
    "RayMeshHit",
    "RealArray",
    "RealNumber",
    "RealSequence",
    "RealSequenceGroups",
    "RealSequences",
    "SliceableBufferProtocol",
    "SphereData",
    "VerticesFaces",
]

FilePath: TypeAlias = Union[str, PathLike[str]]

RealNumber: TypeAlias = Union[int, float, np.integer[Any], np.floating[Any]]
IntegralNumber: TypeAlias = Union[int, np.integer[Any]]

RealArray: TypeAlias = NDArray[Union[np.integer[Any], np.floating[Any]]]
FloatingArray: TypeAlias = NDArray[np.floating[Any]]
IntegerArray: TypeAlias = NDArray[np.integer[Any]]
Float64Array: TypeAlias = NDArray[np.float64]
Int32Array: TypeAlias = NDArray[np.int32]

_Item = TypeVar("_Item", covariant=True)


@runtime_checkable
class IndexedBufferProtocol(Protocol[_Item]):
    """A buffer with a length, iteration, and integer indexing."""

    def __len__(self) -> int: ...

    def __iter__(self) -> Iterator[_Item]: ...

    def __getitem__(self, key: int) -> _Item: ...


@runtime_checkable
class SliceableBufferProtocol(IndexedBufferProtocol[_Item], Protocol[_Item]):
    """An indexed buffer that also supports slicing."""

    @overload
    def __getitem__(self, key: int) -> _Item: ...

    @overload
    def __getitem__(self, key: slice) -> Sequence[_Item]: ...


RealSequence: TypeAlias = Union[SliceableBufferProtocol[RealNumber], Sequence[RealNumber], RealArray]

RealSequences: TypeAlias = Union[IndexedBufferProtocol[RealSequence], Sequence[RealSequence], RealArray]
RealSequenceGroups: TypeAlias = Union[IndexedBufferProtocol[RealSequences], Sequence[RealSequences], RealArray]

IndexSequence: TypeAlias = Union[IndexedBufferProtocol[SupportsIndex], Sequence[SupportsIndex], IntegerArray]
IndexSequences: TypeAlias = Union[IndexedBufferProtocol[IndexSequence], Sequence[IndexSequence], IntegerArray]

VerticesFaces: TypeAlias = tuple[RealSequences, IndexSequences]
SphereData: TypeAlias = tuple[RealSequence, RealNumber]
RayData: TypeAlias = tuple[RealSequence, RealSequence]
RayMeshHit: TypeAlias = tuple[int, float, float, float]
