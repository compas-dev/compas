"""Scene settings for points."""

from typing import Any
from typing import Union
from warnings import warn

from compas.geometry import Point

from .geometryobject import GeometryObject
from .geometryobject import _LegacyDisplayChannel
from .sceneobject import SceneStateField
from .sceneobject import _positive_display_size

_DEFAULT_POINT_SIZE = 6.0


class PointObject(GeometryObject):
    """Scene object for a single point marker.

    Parameters
    ----------
    item
        The represented point, when it is already bound.
    pointsize
        The marker size in logical pixels.
    kwargs
        Shared scene settings. Legacy point channel options are accepted for
        backends that still supply them.

    """

    pointcolor = _LegacyDisplayChannel("color")
    _uses_generic_display_channels = False
    __scene_state_namespace__ = "compas.scene.PointObject"
    __scene_state_fields__ = (SceneStateField("pointsize", (int, float), default=_DEFAULT_POINT_SIZE, required=False, editable=True),)

    def __init__(self, item: Union[Point, None] = None, *, pointsize: float = _DEFAULT_POINT_SIZE, **kwargs: Any) -> None:
        if item is not None and not isinstance(item, Point):
            raise TypeError(f"PointObject requires a Point item. Received {type(item).__name__}.")
        pointcolor = kwargs.pop("pointcolor", None)
        if pointcolor is not None:
            warn("pointcolor is deprecated. Use color instead.", DeprecationWarning, stacklevel=2)
            kwargs["color"] = pointcolor
        if kwargs.get("show_points") is False:
            kwargs["show"] = False
        kwargs.setdefault("show_points", True)
        super().__init__(item=item, pointsize=pointsize, **kwargs)

    @property
    def point(self) -> Point:
        """Return the point bound to this scene object."""
        point = self.item
        if not isinstance(point, Point):
            raise TypeError(f"PointObject {self.name!r} requires a Point binding. Received {type(point).__name__}.")
        return point

    @property
    def pointsize(self) -> float:
        """Return the marker size in logical pixels."""
        return self._pointsize

    @pointsize.setter
    def pointsize(self, value: float) -> None:
        self._pointsize = _positive_display_size(value, "Point size")
