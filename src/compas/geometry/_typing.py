"""Input types for geometry objects and their numerical representations."""

from collections.abc import Sequence
from typing import TYPE_CHECKING
from typing import ForwardRef
from typing import Literal
from typing import Union

from typing_extensions import TypeAlias

from compas.typing import RealArray
from compas.typing import RealNumber
from compas.typing import RealSequence
from compas.typing import RealSequences

if TYPE_CHECKING:
    from compas.geometry import Circle
    from compas.geometry import Line
    from compas.geometry import Plane
    from compas.geometry import Polygon
    from compas.geometry import Polyline
    from compas.geometry import Quaternion
    from compas.geometry import Transformation
else:
    import compas as compas

    # Resolve the qualified names after geometry has finished importing.
    Circle = ForwardRef("compas.geometry.Circle", module=__name__)
    Line = ForwardRef("compas.geometry.Line", module=__name__)
    Plane = ForwardRef("compas.geometry.Plane", module=__name__)
    Polygon = ForwardRef("compas.geometry.Polygon", module=__name__)
    Polyline = ForwardRef("compas.geometry.Polyline", module=__name__)
    Quaternion = ForwardRef("compas.geometry.Quaternion", module=__name__)
    Transformation = ForwardRef("compas.geometry.Transformation", module=__name__)

LineLike: TypeAlias = Union[Line, RealSequences]
PlaneLike: TypeAlias = Union[Plane, RealSequences]
PolygonLike: TypeAlias = Union[Polygon, RealSequences]
PolylineLike: TypeAlias = Union[Polyline, RealSequences]

# CircleData is the (plane, radius) pair the intersection functions unpack.
# They accept CircleLike and read the plane and radius properties of a Circle.
CircleData: TypeAlias = tuple[PlaneLike, RealNumber]
CircleLike: TypeAlias = Union[Circle, CircleData]

QuaternionLike: TypeAlias = Union[Quaternion, RealSequence]
TransformationLike: TypeAlias = Union[Transformation, Sequence[Sequence[RealNumber]], RealArray]

QuadDiagonal: TypeAlias = Literal["shortest", "02", "13"]

__all__ = [
    "CircleData",
    "CircleLike",
    "LineLike",
    "PlaneLike",
    "PolygonLike",
    "PolylineLike",
    "QuadDiagonal",
    "QuaternionLike",
    "TransformationLike",
    # Deprecated names from COMPAS 3.0.0.
    "CircleType",
    "LineType",
    "PlaneType",
    "PolygonType",
    "PolylineType",
    "QuaternionType",
    "TransformationType",
    "TriangleType",
]

if TYPE_CHECKING:
    CircleType: TypeAlias = CircleData
    LineType: TypeAlias = LineLike
    PlaneType: TypeAlias = PlaneLike
    PolygonType: TypeAlias = PolygonLike
    PolylineType: TypeAlias = PolylineLike
    QuaternionType: TypeAlias = QuaternionLike
    TransformationType: TypeAlias = TransformationLike
    TriangleType: TypeAlias = PolygonLike

_DEPRECATED_TYPES = {
    "CircleType": "CircleData",
    "LineType": "LineLike",
    "PlaneType": "PlaneLike",
    "PolygonType": "PolygonLike",
    "PolylineType": "PolylineLike",
    "QuaternionType": "QuaternionLike",
    "TransformationType": "TransformationLike",
    "TriangleType": "PolygonLike",
}


def __getattr__(name: str) -> object:
    """Resolve a deprecated geometry type when a caller accesses its old name."""
    if name not in _DEPRECATED_TYPES:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

    from compas._typing_compat import _deprecated_type

    replacement = _DEPRECATED_TYPES[name]
    return _deprecated_type(__name__, name, f"compas.geometry._typing.{replacement}", globals()[replacement])


def __dir__() -> list[str]:
    """Include deprecated types in module introspection."""
    return sorted(globals().keys() | _DEPRECATED_TYPES.keys())
