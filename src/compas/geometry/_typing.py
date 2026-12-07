from collections.abc import Sequence
from typing import TYPE_CHECKING
from typing import ForwardRef
from typing import Literal
from typing import Union

from typing_extensions import TypeAlias

import compas.geometry
from compas.typing import FloatSequenceLike
from compas.typing import NumericArray
from compas.typing import PointsLike
from compas.typing import RealInput

if TYPE_CHECKING:
    Line: TypeAlias = compas.geometry.Line
    Plane: TypeAlias = compas.geometry.Plane
    Polygon: TypeAlias = compas.geometry.Polygon
    Polyline: TypeAlias = compas.geometry.Polyline
    Quaternion: TypeAlias = compas.geometry.Quaternion
    Transformation: TypeAlias = compas.geometry.Transformation
else:
    # The geometry classes are not defined yet when this module is imported.
    # Bind the forward references to this module, so that `typing.get_type_hints`
    # resolves them in any module that uses these aliases.
    Line = ForwardRef("compas.geometry.Line", module=__name__)
    Plane = ForwardRef("compas.geometry.Plane", module=__name__)
    Polygon = ForwardRef("compas.geometry.Polygon", module=__name__)
    Polyline = ForwardRef("compas.geometry.Polyline", module=__name__)
    Quaternion = ForwardRef("compas.geometry.Quaternion", module=__name__)
    Transformation = ForwardRef("compas.geometry.Transformation", module=__name__)

LineType: TypeAlias = Union[Line, PointsLike]
PlaneType: TypeAlias = Union[Plane, PointsLike]
CircleType: TypeAlias = tuple[PlaneType, RealInput]
PolygonType: TypeAlias = Union[Polygon, PointsLike]
PolylineType: TypeAlias = Union[Polyline, PointsLike]
QuaternionType: TypeAlias = Union[Quaternion, FloatSequenceLike]
QuadDiagonal: TypeAlias = Literal["shortest", "02", "13"]
TriangleType: TypeAlias = Union[Polygon, PointsLike]
TransformationType: TypeAlias = Union[Transformation, Sequence[Sequence[RealInput]], NumericArray]
