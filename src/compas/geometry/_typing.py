"""Input types for geometry objects and their numerical representations."""

from collections.abc import Sequence
from typing import TYPE_CHECKING
from typing import ForwardRef
from typing import Literal
from typing import Union

from typing_extensions import TypeAlias

from compas._typing import FloatSequenceLike
from compas._typing import NumericArray
from compas._typing import PointsLike
from compas._typing import RealInput

if TYPE_CHECKING:
    from compas.geometry import Line
    from compas.geometry import Plane
    from compas.geometry import Polygon
    from compas.geometry import Polyline
    from compas.geometry import Quaternion
    from compas.geometry import Transformation
else:
    import compas as compas

    # Resolve the qualified names after geometry has finished importing.
    Line = ForwardRef("compas.geometry.Line", module=__name__)
    Plane = ForwardRef("compas.geometry.Plane", module=__name__)
    Polygon = ForwardRef("compas.geometry.Polygon", module=__name__)
    Polyline = ForwardRef("compas.geometry.Polyline", module=__name__)
    Quaternion = ForwardRef("compas.geometry.Quaternion", module=__name__)
    Transformation = ForwardRef("compas.geometry.Transformation", module=__name__)

LineType: TypeAlias = Union[Line, PointsLike]
PlaneType: TypeAlias = Union[Plane, PointsLike]
PolygonType: TypeAlias = Union[Polygon, PointsLike]
PolylineType: TypeAlias = Union[Polyline, PointsLike]
TriangleType: TypeAlias = PolygonType
CircleType: TypeAlias = tuple[PlaneType, RealInput]
QuaternionType: TypeAlias = Union[Quaternion, FloatSequenceLike]
TransformationType: TypeAlias = Union[Transformation, Sequence[Sequence[RealInput]], NumericArray]

QuadDiagonal: TypeAlias = Literal["shortest", "02", "13"]
