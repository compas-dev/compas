"""Scene settings for points."""

from typing import Any
from typing import Union

from compas.geometry import Point

from .sceneobject import SceneObject
from .sceneobject import SceneStateField
from .sceneobject import _positive_display_size

_DEFAULT_POINT_SIZE = 6.0


class PointObject(SceneObject):
    """Scene object for a single point marker.

    Parameters
    ----------
    item
        The represented point, when it is already bound.
    pointsize
        The marker size in logical pixels.

    """

    __scene_state_namespace__ = "compas.scene.PointObject"
    __scene_state_fields__ = (SceneStateField("pointsize", (int, float), default=_DEFAULT_POINT_SIZE, required=False, editable=True),)

    def __init__(self, item: Union[Point, None] = None, *, pointsize: float = _DEFAULT_POINT_SIZE, **kwargs: Any) -> None:
        if item is not None and not isinstance(item, Point):
            raise TypeError(f"PointObject requires a Point item. Received {type(item).__name__}.")
        super().__init__(item=item, **kwargs)
        self.pointsize = pointsize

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
