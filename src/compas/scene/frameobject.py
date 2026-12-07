"""Scene display settings for a Core frame."""

from typing import Any
from typing import Union

from compas.colors import Color
from compas.geometry import Frame

from .descriptors.color import ColorAttribute
from .geometryobject import GeometryObject
from .geometryobject import _reference_display_size
from .sceneobject import SceneStateField


class FrameObject(GeometryObject):
    """Represent a frame with a finite display size.

    Parameters
    ----------
    axis_length
        Length of each axis in scene units.
    axis_width
        Width of the axis strokes in logical pixels.
    show_origin
        Whether to display the origin marker.
    origin_color
        Color of the origin marker. Defaults to the base color.
    origin_size
        Size of the origin marker in logical pixels.
    kwargs
        The bound item and shared scene-object settings.

    Examples
    --------
    >>> from compas.scene import Scene
    >>> occurrence = Scene().add(Frame.worldXY(), axis_length=2)
    >>> occurrence.axis_length
    2.0

    """

    origin_color = ColorAttribute()

    __scene_state_namespace__ = "compas.scene.FrameObject"
    __scene_state_fields__ = (
        SceneStateField("axis_length", (int, float), default=1.0, required=False, editable=True),
        SceneStateField("axis_width", (int, float), default=1.0, required=False, editable=True),
        SceneStateField("show_origin", bool, default=False, required=False, editable=True),
        SceneStateField("origin_color", (Color, type(None)), default=None, required=False, editable=True),
        SceneStateField("origin_size", (int, float), default=1.0, required=False, editable=True),
    )

    def __init__(
        self,
        axis_length: float = 1.0,
        axis_width: float = 1.0,
        show_origin: bool = False,
        origin_color: Union[Color, None] = None,
        origin_size: float = 1.0,
        **kwargs: Any,
    ) -> None:
        """Configure the displayed frame in the scene.

        Parameters
        ----------
        axis_length
            Length of each axis in scene units.
        axis_width
            Width of the axis strokes in logical pixels.
        show_origin
            Whether to display the origin marker.
        origin_color
            Color of the origin marker. Defaults to the base color.
        origin_size
            Size of the origin marker in logical pixels.
        kwargs
            The bound item and shared scene-object settings.

        Examples
        --------
        >>> FrameObject(axis_length=3).axis_length
        3.0

        """
        super().__init__(**kwargs)
        self.axis_length = axis_length
        self.axis_width = axis_width
        self.show_origin = show_origin
        self.origin_color = origin_color or self.color
        self.origin_size = origin_size

    @property
    def geometry(self) -> Frame:
        """Return the frame bound to the occurrence.

        Returns
        -------
        Frame
            The bound frame in item coordinates.

        Examples
        --------
        >>> item = Frame.worldXY()
        >>> FrameObject(item=item).geometry is item
        True

        """
        item = self.item
        if not isinstance(item, Frame):
            raise TypeError(f"FrameObject {self.name!r} requires a Frame binding. Received {type(item).__name__}.")
        return item

    @property
    def axis_length(self) -> float:
        """Return the length of each displayed axis.

        Returns
        -------
        float
            The length of each axis in scene units.

        Examples
        --------
        >>> FrameObject().axis_length
        1.0

        """
        return self._axis_length

    @axis_length.setter
    def axis_length(self, value: float) -> None:
        """Set the axis length in scene units. Zero shows only the optional origin marker.

        Parameters
        ----------
        value
            The finite, nonnegative axis length.

        Examples
        --------
        >>> occurrence = FrameObject()
        >>> occurrence.axis_length = 2.5
        >>> occurrence.axis_length
        2.5

        """
        self._axis_length = _reference_display_size(value)

    @property
    def show_origin(self) -> bool:
        """Return whether to draw the origin marker.

        Returns
        -------
        bool
            The authored visibility of the origin marker.

        Examples
        --------
        >>> FrameObject(show_origin=True).show_origin
        True

        """
        return self._show_origin

    @show_origin.setter
    def show_origin(self, show: bool) -> None:
        """Set the origin marker visibility.

        Parameters
        ----------
        show
            Whether the marker is visible.

        Examples
        --------
        >>> occurrence = FrameObject()
        >>> occurrence.show_origin = True
        >>> occurrence.show_origin
        True

        """
        if not isinstance(show, bool):
            raise TypeError("Origin visibility should be a boolean.")
        self._show_origin = show
