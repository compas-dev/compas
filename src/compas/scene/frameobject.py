"""Scene display settings for a Core frame."""

from typing import Any
from typing import Union
from warnings import warn

from compas.colors import Color
from compas.geometry import Frame

from .descriptors.color import ColorAttribute
from .geometryobject import GeometryObject
from .geometryobject import _accept_legacy_display_channels
from .geometryobject import _LegacyDisplayChannel
from .geometryobject import _reference_display_size
from .geometryobject import _resolve_renamed_setting
from .sceneobject import SceneStateField


class FrameObject(GeometryObject):
    """Represent a frame with a finite display size.

    Parameters
    ----------
    size
        Deprecated alias for `axislength`.
    axislength
        Length of each axis in scene units.
    axiswidth
        Width of the axis strokes in logical pixels.
    show_origin
        Whether to display the origin marker.
    origincolor
        Color of the origin marker. Defaults to the base color.
    originsize
        Size of the origin marker in logical pixels.
    kwargs
        The bound item and shared scene-object settings.

    Examples
    --------
    >>> from compas.scene import Scene
    >>> occurrence = Scene().add(Frame.worldXY(), axislength=2)
    >>> occurrence.axislength
    2.0

    """

    origincolor = ColorAttribute()

    show_points = _LegacyDisplayChannel("show_origin")
    pointcolor = _LegacyDisplayChannel("origincolor")
    pointsize = _LegacyDisplayChannel("originsize")
    linewidth = _LegacyDisplayChannel("axiswidth")

    _uses_generic_display_channels = False
    __scene_state_namespace__ = "compas.scene.FrameObject"
    __scene_state_fields__ = (
        SceneStateField("axislength", (int, float), default=1.0, required=False, editable=True),
        SceneStateField("axiswidth", (int, float), default=1.0, required=False, editable=True),
        SceneStateField("show_origin", bool, default=False, required=False, editable=True),
        SceneStateField("origincolor", (Color, type(None)), default=None, required=False, editable=True),
        SceneStateField("originsize", (int, float), default=1.0, required=False, editable=True),
    )

    @_accept_legacy_display_channels
    def __init__(
        self,
        size: Union[float, None] = None,
        axiswidth: float = 1.0,
        show_origin: bool = False,
        origincolor: Union[Color, None] = None,
        originsize: float = 1.0,
        *,
        axislength: Union[float, None] = None,
        **kwargs: Any,
    ) -> None:
        """Configure the displayed frame in the scene.

        Parameters
        ----------
        size
            Deprecated alias for `axislength`.
        axislength
            Length of each axis in scene units. Takes precedence over `size`.
        axiswidth
            Width of the axis strokes in logical pixels.
        show_origin
            Whether to display the origin marker.
        origincolor
            Color of the origin marker. Defaults to the base color.
        originsize
            Size of the origin marker in logical pixels.
        kwargs
            The bound item and shared scene-object settings.

        Examples
        --------
        >>> FrameObject(axislength=3).axislength
        3.0

        """
        super().__init__(**kwargs)
        self.axislength = _resolve_renamed_setting("size", size, "axislength", axislength, 1.0)
        self.axiswidth = axiswidth
        self.show_origin = show_origin
        self.origincolor = origincolor or self.color
        self.originsize = originsize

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
    def size(self) -> float:
        """Return the axis length. Use `axislength` instead."""
        warn("size is deprecated. Use axislength instead.", DeprecationWarning, stacklevel=2)
        return self.axislength

    @size.setter
    def size(self, value: float) -> None:
        warn("size is deprecated. Use axislength instead.", DeprecationWarning, stacklevel=2)
        self.axislength = value

    @property
    def axislength(self) -> float:
        """Return the length of each displayed axis.

        Returns
        -------
        float
            The length of each axis in scene units.

        Examples
        --------
        >>> FrameObject().axislength
        1.0

        """
        return self._axislength

    @axislength.setter
    def axislength(self, value: float) -> None:
        """Set the axis length in scene units. Zero shows only the optional origin marker.

        Parameters
        ----------
        value
            The finite, nonnegative axis length.

        Examples
        --------
        >>> occurrence = FrameObject()
        >>> occurrence.axislength = 2.5
        >>> occurrence.axislength
        2.5

        """
        self._axislength = _reference_display_size(value)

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
