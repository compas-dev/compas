from typing import Any

from compas.colors import Color
from compas.geometry import Circle

from .descriptors.color import ColorAttribute
from .sceneobject import SceneObject
from .sceneobject import SceneStateField
from .sceneobject import _positive_display_size


class CircleObject(SceneObject):
    """Scene object for an analytic circle with a stroke and a center marker.

    Parameters
    ----------
    item
        The represented circle, when it is already bound.
    show_stroke
        Whether to display the circle stroke. The shared ``color`` sets its color.
    stroke_width
        Width of the stroke in logical pixels.
    show_center
        Whether to display the center marker.
    center_color
        Color of the center marker. Defaults to the initial stroke color.
    center_size
        Size of the center marker in logical pixels.

    """

    center_color = ColorAttribute()
    __scene_state_namespace__ = "compas.scene.CircleObject"
    __scene_state_fields__ = (
        SceneStateField("show_stroke", bool, default=True, required=False, editable=True),
        SceneStateField("stroke_width", (int, float), default=1.0, required=False, editable=True),
        SceneStateField("show_center", bool, default=False, required=False, editable=True),
        SceneStateField("center_color", Color, required=False, editable=True),
        SceneStateField("center_size", (int, float), default=6.0, required=False, editable=True),
    )

    def __init__(
        self,
        item: Circle | None = None,
        *,
        show_stroke: bool = True,
        stroke_width: float = 1.0,
        show_center: bool = False,
        center_color: Color | None = None,
        center_size: float = 6.0,
        **kwargs: Any,
    ) -> None:
        if item is not None and not isinstance(item, Circle):
            raise TypeError(f"CircleObject requires a Circle item. Received {type(item).__name__}.")
        if not isinstance(show_stroke, bool) or not isinstance(show_center, bool):
            raise TypeError("Circle channel visibility requires booleans.")
        super().__init__(item=item, **kwargs)
        self.show_stroke = show_stroke
        self.stroke_width = stroke_width
        self.show_center = show_center
        self.center_color = center_color if center_color is not None else self.color
        self.center_size = center_size

    @property
    def circle(self) -> Circle:
        """Return the analytic circle bound to this scene object."""
        circle = self.item
        if not isinstance(circle, Circle):
            raise TypeError(f"CircleObject {self.name!r} requires a Circle binding. Received {type(circle).__name__}.")
        return circle

    @property
    def stroke_width(self) -> float:
        """Return the stroke width in logical pixels."""
        return self._stroke_width

    @stroke_width.setter
    def stroke_width(self, value: float) -> None:
        self._stroke_width = _positive_display_size(value, "Stroke width")

    @property
    def center_size(self) -> float:
        """Return the center marker size in logical pixels."""
        return self._center_size

    @center_size.setter
    def center_size(self, value: float) -> None:
        self._center_size = _positive_display_size(value, "Center size")
