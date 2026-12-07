"""Scene display settings for a Core frame."""

from typing import Any

from compas.geometry import Frame

from .geometryobject import GeometryObject
from .geometryobject import _reference_display_size
from .sceneobject import SceneStateField


class FrameObject(GeometryObject):
    """Represent a frame with a finite display size.

    Parameters
    ----------
    size
        The length of each axis in scene units.
    show_origin
        Whether to display the origin marker. Defaults to the inherited point visibility.
    kwargs
        The bound frame and shared scene-object settings.

    Examples
    --------
    >>> from compas.scene import Scene
    >>> occurrence = Scene().add(Frame.worldXY(), size=2)
    >>> occurrence.size
    2.0

    """

    __editable_attributes__ = {"show_origin": None}
    _inactive_display_attributes = frozenset({"linecolor", "show_lines", "show_points", "show_surfaces", "surfacecolor"})
    __scene_state_namespace__ = "compas.scene.FrameObject"
    __scene_state_fields__ = (SceneStateField("size", (int, float), default=1.0, required=False, editable=True),)

    def __init__(self, size: float = 1.0, *, show_origin: bool | None = None, **kwargs: Any) -> None:
        """Create an occurrence with an authored display size.

        Parameters
        ----------
        size
            The length of each axis in scene units.
        show_origin
            Whether to display the origin marker. Defaults to the inherited point visibility.
        kwargs
            The bound frame and shared scene-object settings.

        Examples
        --------
        >>> FrameObject(size=3).size
        3.0

        """
        super().__init__(**kwargs)
        if show_origin is not None:
            self.show_origin = show_origin
        self.size = size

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
        """Return the configured display size.

        Returns
        -------
        float
            The length of each axis in scene units.

        Examples
        --------
        >>> FrameObject().size
        1.0

        """
        return self._size

    @size.setter
    def size(self, value: float) -> None:
        """Set the display size in scene units. A size of zero shows only the optional origin marker.

        Parameters
        ----------
        value
            The finite, nonnegative display size.

        Examples
        --------
        >>> occurrence = FrameObject()
        >>> occurrence.size = 2.5
        >>> occurrence.size
        2.5

        """
        self._size = _reference_display_size(value)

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
        return self.show_points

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
        self.show_points = show
