"""Scene display settings for an anchored Core vector."""

from math import isfinite
from typing import Any
from typing import Union

from compas.colors import Color
from compas.geometry import Point
from compas.geometry import Vector

from .descriptors.color import ColorAttribute
from .geometryobject import GeometryObject
from .geometryobject import _accept_legacy_display_channels
from .geometryobject import _LegacyDisplayChannel
from .sceneobject import SceneStateField


class VectorObject(GeometryObject):
    """Represent an anchored vector in the scene.

    Parameters
    ----------
    anchor
        Start of the displayed vector in item coordinates. Defaults to the origin.
    linewidth
        Width of the vector shaft in logical pixels.
    show_anchor
        Whether to display the anchor marker.
    anchorcolor
        Color of the anchor marker. Defaults to the base color.
    anchorsize
        Size of the anchor marker in logical pixels.
    kwargs
        The bound item and shared scene-object settings.

    Examples
    --------
    >>> from compas.scene import Scene
    >>> occurrence = Scene().add(Vector(0, 1, 0), anchor=Point(2, 0, 0))
    >>> tuple(occurrence.anchor)
    (2.0, 0.0, 0.0)

    """

    anchorcolor = ColorAttribute()

    show_points = _LegacyDisplayChannel("show_anchor")
    pointcolor = _LegacyDisplayChannel("anchorcolor")
    pointsize = _LegacyDisplayChannel("anchorsize")
    linecolor = _LegacyDisplayChannel("color")

    _uses_generic_display_channels = False
    __scene_state_namespace__ = "compas.scene.VectorObject"
    __scene_state_fields__ = (
        SceneStateField("anchor", Point, editable=True),
        SceneStateField("linewidth", (int, float), default=1.0, required=False, editable=True),
        SceneStateField("show_anchor", bool, default=False, required=False, editable=True),
        SceneStateField("anchorcolor", (Color, type(None)), default=None, required=False, editable=True),
        SceneStateField("anchorsize", (int, float), default=1.0, required=False, editable=True),
    )

    @_accept_legacy_display_channels
    def __init__(
        self,
        anchor: Union[Point, None] = None,
        linewidth: float = 1.0,
        show_anchor: bool = False,
        anchorcolor: Union[Color, None] = None,
        anchorsize: float = 1.0,
        **kwargs: Any,
    ) -> None:
        """Configure the displayed vector in the scene.

        Parameters
        ----------
        anchor
            Start of the displayed vector in item coordinates. Defaults to the origin.
        linewidth
            Width of the vector shaft in logical pixels.
        show_anchor
            Whether to display the anchor marker.
        anchorcolor
            Color of the anchor marker. Defaults to the base color.
        anchorsize
            Size of the anchor marker in logical pixels.
        kwargs
            The bound item and shared scene-object settings.

        Examples
        --------
        >>> VectorObject(item=Vector(1, 0, 0)).anchor == Point(0, 0, 0)
        True

        """
        super().__init__(**kwargs)
        self.anchor = anchor if anchor is not None else Point(0, 0, 0)
        self.linewidth = linewidth
        self.show_anchor = show_anchor
        self.anchorcolor = anchorcolor or self.color
        self.anchorsize = anchorsize

    @property
    def vector(self) -> Vector:
        """Return the vector bound to the occurrence.

        Returns
        -------
        Vector
            The bound vector in item coordinates.

        Examples
        --------
        >>> vector = Vector(0, 1, 0)
        >>> VectorObject(item=vector).vector is vector
        True

        """
        item = self.item
        if not isinstance(item, Vector):
            raise TypeError(f"VectorObject {self.name!r} requires a Vector binding. Received {type(item).__name__}.")
        return item

    @property
    def anchor(self) -> Point:
        """Return the display anchor in item coordinates.

        Returns
        -------
        Point
            The start of the displayed vector.

        Examples
        --------
        >>> VectorObject(anchor=Point(1, 2, 3)).anchor == Point(1, 2, 3)
        True

        """
        return self._anchor

    @anchor.setter
    def anchor(self, point: Point) -> None:
        """Set the point used as the start of the displayed vector.

        Parameters
        ----------
        point
            The point in item coordinates.

        Examples
        --------
        >>> occurrence = VectorObject()
        >>> occurrence.anchor = Point(2, 0, 0)
        >>> occurrence.anchor == Point(2, 0, 0)
        True

        """
        if not isinstance(point, Point):
            raise TypeError("The vector anchor should be a Point.")
        if not all(isfinite(coordinate) for coordinate in point):
            raise ValueError("The vector anchor should have finite coordinates.")
        self._anchor = point

    @property
    def show_anchor(self) -> bool:
        """Return whether to draw the anchor marker.

        Returns
        -------
        bool
            The authored visibility of the anchor marker.

        Examples
        --------
        >>> VectorObject(show_anchor=True).show_anchor
        True

        """
        return self._show_anchor

    @show_anchor.setter
    def show_anchor(self, show: bool) -> None:
        """Set the anchor marker visibility.

        Parameters
        ----------
        show
            Whether the marker is visible.

        Examples
        --------
        >>> occurrence = VectorObject()
        >>> occurrence.show_anchor = True
        >>> occurrence.show_anchor
        True

        """
        if not isinstance(show, bool):
            raise TypeError("Anchor visibility should be a boolean.")
        self._show_anchor = show
