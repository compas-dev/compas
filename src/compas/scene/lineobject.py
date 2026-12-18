"""Scene settings for a bounded line segment."""

from typing import Any
from typing import Union

from compas.geometry import Line

from ._strokeobject import _StrokeObject
from .sceneobject import SceneStateField
from .sceneobject import _positive_display_size


class LineObject(_StrokeObject):
    """Hold the authored display settings for a Core line segment.

    Parameters
    ----------
    item
        The represented line, when it is already bound.
    stroke_width
        Width of the stroke in logical pixels.
    kwargs
        Shared scene-object settings such as color and visibility.

    Examples
    --------
    >>> from compas.scene import Scene
    >>> line = Line([0, 0, 0], [1, 0, 0])
    >>> occurrence = Scene().add(line, stroke_width=2)
    >>> occurrence.item is line
    True
    >>> occurrence.stroke_width
    2.0

    """

    __scene_state_namespace__ = "compas.scene.LineObject"
    __scene_state_fields__ = (SceneStateField("stroke_width", (int, float), default=1.0, required=False, editable=True),)

    def __init__(self, item: Union[Line, None] = None, *, stroke_width: float = 1.0, **kwargs: Any) -> None:
        """Create a line occurrence with a validated stroke width.

        Parameters
        ----------
        item
            The represented line, when it is already bound.
        stroke_width
            Width of the stroke in logical pixels.
        kwargs
            Shared scene-object settings forwarded to the base class.

        Examples
        --------
        >>> occurrence = LineObject(Line([0, 0, 0], [1, 0, 0]), show=False)
        >>> occurrence.show
        False

        """
        if item is not None and not isinstance(item, Line):
            raise TypeError(f"LineObject requires a Line item. Received {type(item).__name__}.")
        super().__init__(item=item, **kwargs)
        self.stroke_width = stroke_width

    @property
    def line(self) -> Line:
        """Return the line bound to this occurrence.

        Returns
        -------
        Line
            The original Core item, with both endpoints in item coordinates.

        Examples
        --------
        >>> line = Line([0, 0, 0], [1, 0, 0])
        >>> LineObject(line).line is line
        True

        """
        line = self.item
        if not isinstance(line, Line):
            raise TypeError(f"LineObject {self.name!r} requires a Line binding. Received {type(line).__name__}.")
        return line

    @property
    def stroke_width(self) -> float:
        """Return the configured stroke width.

        Returns
        -------
        float
            The positive width in logical pixels.

        Examples
        --------
        >>> LineObject(stroke_width=2).stroke_width
        2.0

        """
        return self._stroke_width

    @stroke_width.setter
    def stroke_width(self, value: float) -> None:
        """Set the stroke width without changing the bound line.

        Parameters
        ----------
        value
            The positive, finite width in logical pixels.

        Examples
        --------
        >>> occurrence = LineObject()
        >>> occurrence.stroke_width = 3
        >>> occurrence.stroke_width
        3.0

        """
        self._stroke_width = _positive_display_size(value, "Stroke width")
