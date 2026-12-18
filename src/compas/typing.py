"""Public scalar and structural buffer types for COMPAS APIs."""

from collections.abc import Iterator
from collections.abc import Sequence
from os import PathLike
from typing import TYPE_CHECKING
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

if TYPE_CHECKING:
    from ._typing_compat import CoordinateProtocol as CoordinateProtocol
    from ._typing_compat import FloatSequenceLike as FloatSequenceLike
    from ._typing_compat import IndexGroupsLike as IndexGroupsLike
    from ._typing_compat import IndexGroupsProtocol as IndexGroupsProtocol
    from ._typing_compat import IndicesLike as IndicesLike
    from ._typing_compat import IndicesProtocol as IndicesProtocol
    from ._typing_compat import IntegralInput as IntegralInput
    from ._typing_compat import NumericArray as NumericArray
    from ._typing_compat import PointGroupsLike as PointGroupsLike
    from ._typing_compat import PointGroupsProtocol as PointGroupsProtocol
    from ._typing_compat import PointLike as PointLike
    from ._typing_compat import PointsLike as PointsLike
    from ._typing_compat import PointsProtocol as PointsProtocol
    from ._typing_compat import RealInput as RealInput
    from ._typing_compat import VectorLike as VectorLike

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
    # Deprecated names from COMPAS 3.0.0.
    "CoordinateProtocol",
    "FloatSequenceLike",
    "IndexGroupsLike",
    "IndexGroupsProtocol",
    "IndicesLike",
    "IndicesProtocol",
    "IntegralInput",
    "NumericArray",
    "PointGroupsLike",
    "PointGroupsProtocol",
    "PointLike",
    "PointsLike",
    "PointsProtocol",
    "RealInput",
    "VectorLike",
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

_DEPRECATED_TYPES = {
    "CoordinateProtocol": "SliceableBufferProtocol",
    "FloatSequenceLike": "RealSequence",
    "IndexGroupsLike": "IndexSequences",
    "IndexGroupsProtocol": "IndexedBufferProtocol[IndexSequence]",
    "IndicesLike": "IndexSequence",
    "IndicesProtocol": "IndexedBufferProtocol[typing.SupportsIndex]",
    "IntegralInput": "IntegralNumber",
    "NumericArray": "RealArray",
    "PointGroupsLike": "RealSequenceGroups",
    "PointGroupsProtocol": "IndexedBufferProtocol[RealSequences]",
    "PointLike": "RealSequence",
    "PointsLike": "RealSequences",
    "PointsProtocol": "IndexedBufferProtocol[RealSequence]",
    "RealInput": "RealNumber",
    "VectorLike": "RealSequence",
}


def __getattr__(name: str) -> object:
    """Resolve a deprecated type when a caller accesses its old name."""
    if name not in _DEPRECATED_TYPES:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

    from . import _typing_compat

    return _typing_compat._deprecated_type(__name__, name, f"compas.typing.{_DEPRECATED_TYPES[name]}", getattr(_typing_compat, name))


def __dir__() -> list[str]:
    """Include deprecated types in module introspection."""
    return sorted(globals().keys() | _DEPRECATED_TYPES.keys())
