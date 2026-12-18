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
    stroke_width
        Width of the stroke in logical pixels.
    kwargs
        Shared scene-object settings such as color and visibility.

    Examples
    --------
    >>> from compas.scene import Scene
    >>> path = Polyline([[0, 0, 0], [1, 0, 0], [1, 1, 0]])
    >>> occurrence = Scene().add(path, stroke_width=2)
    >>> occurrence.polyline is path
    True
    >>> occurrence.stroke_width
    2.0

    """

    __scene_state_namespace__ = "compas.scene.PolylineObject"
    __scene_state_fields__ = (SceneStateField("stroke_width", (int, float), default=1.0, required=False, editable=True),)

    def __init__(self, item: Union[Polyline, None] = None, *, stroke_width: float = 1.0, **kwargs: Any) -> None:
        """Create a polyline occurrence with a validated stroke width.

        Parameters
        ----------
        item
            The represented polyline, when it is already bound.
        stroke_width
            The positive stroke width in logical pixels.
        kwargs
            Shared scene-object settings forwarded to the base class.

        Examples
        --------
        >>> occurrence = PolylineObject(stroke_width=2, show=False)
        >>> occurrence.show, occurrence.stroke_width
        (False, 2.0)

        """
        if item is not None and not isinstance(item, Polyline):
            raise TypeError(f"PolylineObject requires a Polyline item. Received {type(item).__name__}.")
        super().__init__(item=item, **kwargs)
        self.stroke_width = stroke_width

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
    def stroke_width(self) -> float:
        """Return the stroke width in logical pixels.

        Returns
        -------
        float
            The positive width of the stroke.

        Examples
        --------
        >>> PolylineObject(stroke_width=3).stroke_width
        3.0

        """
        return self._stroke_width

    @stroke_width.setter
    def stroke_width(self, value: float) -> None:
        """Set the stroke width without changing the path.

        Parameters
        ----------
        value
            The positive, finite width in logical pixels.

        Examples
        --------
        >>> occurrence = PolylineObject()
        >>> occurrence.stroke_width = 3
        >>> occurrence.stroke_width
        3.0

        """
        self._stroke_width = _positive_display_size(value, "Stroke width")
