"""Scene settings for a single polygon face and its boundary."""

from typing import Any
from typing import Union

from compas.colors import Color
from compas.geometry import Polygon

from .descriptors.color import ColorAttribute
from .sceneobject import SceneObject
from .sceneobject import SceneStateField
from .sceneobject import _positive_display_size


class PolygonObject(SceneObject):
    """Hold independent display settings for a polygon fill and boundary.

    Parameters
    ----------
    item
        The represented polygon, when it is already bound.
    show_fill
        Whether to display the fill in the shared base color.
    show_boundary
        Whether to display the polygon perimeter.
    boundary_color
        Perimeter color. Defaults to the initial base color.
    boundary_width
        Width of the perimeter stroke in logical pixels.
    kwargs
        Shared scene-object settings such as color and visibility.

    Examples
    --------
    >>> from compas.scene import Scene
    >>> polygon = Polygon([[0, 0, 0], [1, 0, 0], [0, 1, 0]])
    >>> occurrence = Scene().add(polygon, show_fill=False, boundary_color=Color.blue())
    >>> occurrence.polygon is polygon
    True
    >>> occurrence.show_fill, occurrence.show_boundary
    (False, True)

    """

    boundary_color = ColorAttribute()
    __scene_state_namespace__ = "compas.scene.PolygonObject"
    __scene_state_fields__ = (
        SceneStateField("show_fill", bool, default=True, required=False, editable=True),
        SceneStateField("show_boundary", bool, default=True, required=False, editable=True),
        SceneStateField("boundary_color", Color, required=False, editable=True),
        SceneStateField("boundary_width", (int, float), default=1.0, required=False, editable=True),
    )

    def __init__(
        self,
        item: Union[Polygon, None] = None,
        *,
        show_fill: bool = True,
        show_boundary: bool = True,
        boundary_color: Union[Color, None] = None,
        boundary_width: float = 1.0,
        **kwargs: Any,
    ) -> None:
        """Create a polygon occurrence with independently configured channels.

        Parameters
        ----------
        item
            The represented polygon, when it is already bound.
        show_fill
            Whether to display the polygon fill.
        show_boundary
            Whether to display the polygon perimeter.
        boundary_color
            Perimeter color. Defaults to the initial base color.
        boundary_width
            The positive width of the perimeter in logical pixels.
        kwargs
            Shared scene-object settings forwarded to the base class.

        Examples
        --------
        >>> occurrence = PolygonObject(color=Color.blue(), show_boundary=False)
        >>> occurrence.boundary_color == Color.blue()
        True
        >>> occurrence.show_boundary
        False

        """
        if item is not None and not isinstance(item, Polygon):
            raise TypeError(f"PolygonObject requires a Polygon item. Received {type(item).__name__}.")
        if not isinstance(show_fill, bool) or not isinstance(show_boundary, bool):
            raise TypeError("Polygon channel visibility requires booleans.")
        super().__init__(item=item, **kwargs)
        self.show_fill = show_fill
        self.show_boundary = show_boundary
        self.boundary_color = self.color if boundary_color is None else boundary_color
        self.boundary_width = boundary_width

    @property
    def polygon(self) -> Polygon:
        """Return the original polygon bound to the occurrence.

        Returns
        -------
        Polygon
            The bound polygon in item coordinates.

        Examples
        --------
        >>> polygon = Polygon([[0, 0, 0], [1, 0, 0], [0, 1, 0]])
        >>> PolygonObject(polygon).polygon is polygon
        True

        """
        polygon = self.item
        if not isinstance(polygon, Polygon):
            raise TypeError(f"PolygonObject {self.name!r} requires a Polygon binding. Received {type(polygon).__name__}.")
        return polygon

    @property
    def boundary_width(self) -> float:
        """Return the perimeter stroke width in logical pixels.

        Returns
        -------
        float
            The positive width of the boundary stroke.

        Examples
        --------
        >>> PolygonObject(boundary_width=3).boundary_width
        3.0

        """
        return self._boundary_width

    @boundary_width.setter
    def boundary_width(self, value: float) -> None:
        """Set the perimeter stroke width without changing the polygon.

        Parameters
        ----------
        value
            The positive, finite width in logical pixels.

        Examples
        --------
        >>> occurrence = PolygonObject()
        >>> occurrence.boundary_width = 3
        >>> occurrence.boundary_width
        3.0

        """
        self._boundary_width = _positive_display_size(value, "Boundary width")
