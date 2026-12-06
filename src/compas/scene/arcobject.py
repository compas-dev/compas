"""Scene settings for an analytic circular arc."""

from typing import Any

from compas.geometry import Arc

from .sceneobject import SceneObject
from .sceneobject import SceneStateField
from .sceneobject import _positive_display_size


class ArcObject(SceneObject):
    """Hold the authored stroke and endpoint settings for an analytic circular arc.

    Parameters
    ----------
    item
        The represented arc, when it is already bound.
    stroke_width
        Width of the stroke in logical pixels.
    show_points
        Whether to display markers at the start and end of the arc.
    pointsize
        Size of the endpoint markers in logical pixels.
    kwargs
        Shared scene-object settings such as color and visibility.

    Examples
    --------
    >>> from compas.scene import Scene
    >>> arc = Arc(1, 0, 1)
    >>> occurrence = Scene().add(arc, stroke_width=2)
    >>> occurrence.arc is arc
    True
    >>> occurrence.stroke_width
    2.0

    """

    __scene_state_namespace__ = "compas.scene.ArcObject"
    __scene_state_fields__ = (
        SceneStateField("stroke_width", (int, float), default=1.0, required=False, editable=True),
        SceneStateField("show_points", bool, default=False, required=False, editable=True),
        SceneStateField("pointsize", (int, float), default=6.0, required=False, editable=True),
    )

    def __init__(self, item: Arc | None = None, *, stroke_width: float = 1.0, show_points: bool = False, pointsize: float = 6.0, **kwargs: Any) -> None:
        """Create an arc occurrence with a stroke and optional endpoint markers.

        Parameters
        ----------
        item
            The represented arc, when it is already bound.
        stroke_width
            The positive stroke width in logical pixels.
        show_points
            Whether to display endpoint markers in the base color.
        pointsize
            The positive endpoint marker size in logical pixels.
        kwargs
            Shared scene-object settings forwarded to the base class.

        Examples
        --------
        >>> occurrence = ArcObject(Arc(1, 0, 1), show_points=True, pointsize=8)
        >>> occurrence.show_points, occurrence.pointsize
        (True, 8.0)

        """
        if item is not None and not isinstance(item, Arc):
            raise TypeError(f"ArcObject requires an Arc item. Received {type(item).__name__}.")
        if not isinstance(show_points, bool):
            raise TypeError("Arc endpoint visibility requires a boolean.")
        super().__init__(item=item, **kwargs)
        self.stroke_width = stroke_width
        self.show_points = show_points
        self.pointsize = pointsize

    @property
    def arc(self) -> Arc:
        """Return the original analytic arc bound to the occurrence.

        Returns
        -------
        Arc
            The bound arc in item coordinates.

        Examples
        --------
        >>> arc = Arc(1, 0, 1)
        >>> ArcObject(arc).arc is arc
        True

        """
        arc = self.item
        if not isinstance(arc, Arc):
            raise TypeError(f"ArcObject {self.name!r} requires an Arc binding. Received {type(arc).__name__}.")
        return arc

    @property
    def stroke_width(self) -> float:
        """Return the stroke width in logical pixels.

        Returns
        -------
        float
            The positive width of the stroke.

        Examples
        --------
        >>> ArcObject(stroke_width=3).stroke_width
        3.0

        """
        return self._stroke_width

    @stroke_width.setter
    def stroke_width(self, value: float) -> None:
        """Set the stroke width without changing the arc.

        Parameters
        ----------
        value
            The positive, finite width in logical pixels.

        Examples
        --------
        >>> occurrence = ArcObject()
        >>> occurrence.stroke_width = 3
        >>> occurrence.stroke_width
        3.0

        """
        self._stroke_width = _positive_display_size(value, "Stroke width")

    @property
    def pointsize(self) -> float:
        """Return the size of the endpoint markers in logical pixels.

        Returns
        -------
        float
            The positive size of each marker.

        Examples
        --------
        >>> ArcObject(pointsize=8).pointsize
        8.0

        """
        return self._pointsize

    @pointsize.setter
    def pointsize(self, value: float) -> None:
        """Set the endpoint marker size without changing the arc.

        Parameters
        ----------
        value
            The positive, finite size in logical pixels.

        Examples
        --------
        >>> occurrence = ArcObject(show_points=True)
        >>> occurrence.pointsize = 10
        >>> occurrence.pointsize
        10.0

        """
        self._pointsize = _positive_display_size(value, "Point size")
