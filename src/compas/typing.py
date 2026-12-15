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

from typing_extensions import TypeAlias

if TYPE_CHECKING:
    import numpy as np
    from numpy.typing import NDArray

__all__ = [
    "CoordinateProtocol",
    "FilePath",
    "Float64Array",
    "FloatingArray",
    "FloatSequenceLike",
    "IndexGroupsLike",
    "IndexGroupsProtocol",
    "IndicesLike",
    "IndicesProtocol",
    "Int32Array",
    "IntegerArray",
    "IntegralInput",
    "NumericArray",
    "PointGroupsLike",
    "PointGroupsProtocol",
    "PointLike",
    "PointsLike",
    "PointsProtocol",
    "RayData",
    "RayMeshHit",
    "RealInput",
    "SphereData",
    "VectorLike",
    "VerticesFaces",
]


FilePath: TypeAlias = Union[str, PathLike[str]]

RealInput: TypeAlias = Union[int, float, "np.integer[Any]", "np.floating[Any]"]
IntegralInput: TypeAlias = Union[int, "np.integer[Any]"]

NumericArray: TypeAlias = "NDArray[Union[np.integer[Any], np.floating[Any]]]"
FloatingArray: TypeAlias = "NDArray[np.floating[Any]]"
IntegerArray: TypeAlias = "NDArray[np.integer[Any]]"
Float64Array: TypeAlias = "NDArray[np.float64]"
Int32Array: TypeAlias = "NDArray[np.int32]"


T_co = TypeVar("T_co", bound=RealInput, covariant=True)


@runtime_checkable
class CoordinateProtocol(Protocol[T_co]):
    def __len__(self) -> int: ...

    def __iter__(self) -> Iterator[T_co]: ...

    @overload
    def __getitem__(self, key: int) -> T_co: ...

    @overload
    def __getitem__(self, key: slice) -> Sequence[T_co]: ...


FloatSequenceLike: TypeAlias = Union[CoordinateProtocol[RealInput], Sequence[RealInput], NumericArray]
PointLike: TypeAlias = FloatSequenceLike
VectorLike: TypeAlias = FloatSequenceLike


@runtime_checkable
class PointsProtocol(Protocol):
    def __len__(self) -> int: ...

    def __iter__(self) -> Iterator[PointLike]: ...

    def __getitem__(self, key: int) -> PointLike: ...


class IndicesProtocol(Protocol):
    def __len__(self) -> int: ...

    def __iter__(self) -> Iterator[SupportsIndex]: ...

    def __getitem__(self, key: int) -> SupportsIndex: ...


PointsLike: TypeAlias = Union[PointsProtocol, Sequence[PointLike], NumericArray]
IndicesLike: TypeAlias = Union[IndicesProtocol, Sequence[SupportsIndex], IntegerArray]


class IndexGroupsProtocol(Protocol):
    def __len__(self) -> int: ...

    def __iter__(self) -> Iterator[IndicesLike]: ...

    def __getitem__(self, key: int) -> IndicesLike: ...


class PointGroupsProtocol(Protocol):
    def __len__(self) -> int: ...

    def __iter__(self) -> Iterator[PointsLike]: ...

    def __getitem__(self, key: int) -> PointsLike: ...


IndexGroupsLike: TypeAlias = Union[IndexGroupsProtocol, Sequence[IndicesLike], IntegerArray]
PointGroupsLike: TypeAlias = Union[PointGroupsProtocol, Sequence[PointsLike], NumericArray]

VerticesFaces: TypeAlias = tuple[PointsLike, IndexGroupsLike]
SphereData: TypeAlias = tuple[PointLike, RealInput]
RayData: TypeAlias = tuple[PointLike, VectorLike]
RayMeshHit: TypeAlias = tuple[int, float, float, float]
