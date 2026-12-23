"""Scene settings for a piecewise linear path."""

from typing import Any
from typing import Union

from compas.geometry import Polyline

from ._strokeobject import _StrokeObject
from .sceneobject import SceneStateField
from .sceneobject import _positive_display_size


class PolylineObject(_StrokeObject):
    """Hold the authored settings for a polyline stroke.

    Parameters
    ----------
    item
        The represented polyline, when it is already bound.
    linewidth
        Width of the stroke in logical pixels.
    kwargs
        Shared scene-object settings such as color and visibility.

    Examples
    --------
    >>> from compas.scene import Scene
    >>> path = Polyline([[0, 0, 0], [1, 0, 0], [1, 1, 0]])
    >>> occurrence = Scene().add(path, linewidth=2)
    >>> occurrence.polyline is path
    True
    >>> occurrence.linewidth
    2.0

    """

    __scene_state_namespace__ = "compas.scene.PolylineObject"
    __scene_state_fields__ = (SceneStateField("linewidth", (int, float), default=1.0, required=False, editable=True),)

    def __init__(self, item: Union[Polyline, None] = None, *, linewidth: float = 1.0, **kwargs: Any) -> None:
        """Create a polyline occurrence with a validated line width.

        Parameters
        ----------
        item
            The represented polyline, when it is already bound.
        linewidth
            The positive line width in logical pixels.
        kwargs
            Shared scene-object settings forwarded to the base class.

        Examples
        --------
        >>> occurrence = PolylineObject(linewidth=2, show=False)
        >>> occurrence.show, occurrence.linewidth
        (False, 2.0)

        """
        if item is not None and not isinstance(item, Polyline):
            raise TypeError(f"PolylineObject requires a Polyline item. Received {type(item).__name__}.")
        super().__init__(item=item, **kwargs)
        self.linewidth = linewidth

    @property
    def polyline(self) -> Polyline:
        """Return the original polyline bound to the occurrence.

        Returns
        -------
        Polyline
            The bound path in item coordinates.

        Examples
        --------
        >>> path = Polyline([[0, 0, 0], [1, 0, 0]])
        >>> PolylineObject(path).polyline is path
        True

        """
        polyline = self.item
        if not isinstance(polyline, Polyline):
            raise TypeError(f"PolylineObject {self.name!r} requires a Polyline binding. Received {type(polyline).__name__}.")
        return polyline

    @property
    def linewidth(self) -> float:
        """Return the line width in logical pixels.

        Returns
        -------
        float
            The positive width of the stroke.

        Examples
        --------
        >>> PolylineObject(linewidth=3).linewidth
        3.0

        """
        return self._linewidth

    @linewidth.setter
    def linewidth(self, value: float) -> None:
        """Set the line width without changing the path.

        Parameters
        ----------
        value
            The positive, finite width in logical pixels.

        Examples
        --------
        >>> occurrence = PolylineObject()
        >>> occurrence.linewidth = 3
        >>> occurrence.linewidth
        3.0

        """
        self._linewidth = _positive_display_size(value, "Line width")
