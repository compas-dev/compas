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

LineLike: TypeAlias = Union[Line, RealSequences]
PlaneLike: TypeAlias = Union[Plane, RealSequences]
PolygonLike: TypeAlias = Union[Polygon, RealSequences]
PolylineLike: TypeAlias = Union[Polyline, RealSequences]
CircleData: TypeAlias = tuple[PlaneLike, RealNumber]
QuaternionLike: TypeAlias = Union[Quaternion, RealSequence]
TransformationLike: TypeAlias = Union[Transformation, Sequence[Sequence[RealNumber]], RealArray]

QuadDiagonal: TypeAlias = Literal["shortest", "02", "13"]
