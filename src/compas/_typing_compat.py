"""Compatibility types for names released in COMPAS 3.0.0."""

from collections.abc import Iterator
from typing import Protocol
from typing import SupportsIndex
from typing import TypeVar
from typing import runtime_checkable
from warnings import warn

from typing_extensions import TypeAlias

from compas.typing import IndexedBufferProtocol
from compas.typing import IndexSequence
from compas.typing import IndexSequences
from compas.typing import IntegralNumber
from compas.typing import RealArray
from compas.typing import RealNumber
from compas.typing import RealSequence
from compas.typing import RealSequenceGroups
from compas.typing import RealSequences
from compas.typing import SliceableBufferProtocol

RealInput: TypeAlias = RealNumber
IntegralInput: TypeAlias = IntegralNumber
NumericArray: TypeAlias = RealArray
FloatSequenceLike: TypeAlias = RealSequence
PointLike: TypeAlias = RealSequence
VectorLike: TypeAlias = RealSequence
PointsLike: TypeAlias = RealSequences
PointGroupsLike: TypeAlias = RealSequenceGroups
IndicesLike: TypeAlias = IndexSequence
IndexGroupsLike: TypeAlias = IndexSequences

_Coordinate = TypeVar("_Coordinate", bound=RealNumber, covariant=True)


@runtime_checkable
class CoordinateProtocol(SliceableBufferProtocol[_Coordinate], Protocol[_Coordinate]):
    """Deprecated coordinate protocol with a real-number type parameter."""


@runtime_checkable
class PointsProtocol(IndexedBufferProtocol[RealSequence], Protocol):
    """Deprecated point buffer protocol that supports `isinstance()`."""


class IndicesProtocol(Protocol):
    """Deprecated static protocol for buffers of indices."""

    def __len__(self) -> int: ...

    def __iter__(self) -> Iterator[SupportsIndex]: ...

    def __getitem__(self, key: int) -> SupportsIndex: ...


class IndexGroupsProtocol(Protocol):
    """Deprecated static protocol for buffers of index sequences."""

    def __len__(self) -> int: ...

    def __iter__(self) -> Iterator[IndexSequence]: ...

    def __getitem__(self, key: int) -> IndexSequence: ...


class PointGroupsProtocol(Protocol):
    """Deprecated static protocol for buffers of point sequences."""

    def __len__(self) -> int: ...

    def __iter__(self) -> Iterator[RealSequences]: ...

    def __getitem__(self, key: int) -> RealSequences: ...


def _deprecated_type(module: str, name: str, replacement: str, value: object) -> object:
    """Return a compatibility type and direct the caller to its replacement."""
    warn(f"{module}.{name} is deprecated. Use {replacement} instead.", DeprecationWarning, stacklevel=3)
    return value
