"""Scene settings for an analytic circular arc."""

from typing import Any
from typing import Union

from compas.colors import Color
from compas.geometry import Arc

from ._strokeobject import _StrokeObject
from .descriptors.color import ColorAttribute
from .sceneobject import SceneStateField
from .sceneobject import _positive_display_size


class ArcObject(_StrokeObject):
    """Hold the authored stroke and endpoint settings for an analytic circular arc.

    Parameters
    ----------
    item
        The represented arc, when it is already bound.
    linewidth
        Width of the stroke in logical pixels.
    show_endpoints
        Whether to display markers at the start and end of the arc.
    endpointcolor
        Color of the endpoint markers. Defaults to the base color.
    endpointsize
        Size of the endpoint markers in logical pixels.
    kwargs
        Shared scene-object settings such as color and visibility.

    Examples
    --------
    >>> from compas.scene import Scene
    >>> arc = Arc(1, 0, 1)
    >>> occurrence = Scene().add(arc, linewidth=2)
    >>> occurrence.arc is arc
    True
    >>> occurrence.linewidth
    2.0

    """

    endpointcolor = ColorAttribute(inherit="vertexcontrastcolor")

    __scene_state_namespace__ = "compas.scene.ArcObject"
    __scene_state_fields__ = (
        SceneStateField("linewidth", (int, float), default=1.0, required=False, editable=True),
        SceneStateField("show_endpoints", bool, default=False, required=False, editable=True),
        SceneStateField("endpointcolor", (Color, type(None)), default=None, required=False, editable=True),
        SceneStateField("endpointsize", (int, float), default=6.0, required=False, editable=True),
    )

    def __init__(
        self,
        item: Union[Arc, None] = None,
        *,
        linewidth: float = 1.0,
        show_endpoints: bool = False,
        endpointcolor: Union[Color, None] = None,
        endpointsize: float = 6.0,
        **kwargs: Any,
    ) -> None:
        """Create an arc occurrence with a stroke and optional endpoint markers.

        Parameters
        ----------
        item
            The represented arc, when it is already bound.
        linewidth
            The positive line width in logical pixels.
        show_endpoints
            Whether to display endpoint markers.
        endpointcolor
            Color of the endpoint markers. Defaults to the base color.
        endpointsize
            The positive endpoint marker size in logical pixels.
        kwargs
            Shared scene-object settings forwarded to the base class.

        Examples
        --------
        >>> occurrence = ArcObject(Arc(1, 0, 1), show_endpoints=True, endpointsize=8)
        >>> occurrence.show_endpoints, occurrence.endpointsize
        (True, 8.0)

        """
        if item is not None and not isinstance(item, Arc):
            raise TypeError(f"ArcObject requires an Arc item. Received {type(item).__name__}.")
        if not isinstance(show_endpoints, bool):
            raise TypeError("Arc endpoint visibility requires a boolean.")
        super().__init__(item=item, **kwargs)
        self.linewidth = linewidth
        self.show_endpoints = show_endpoints
        self.endpointcolor = endpointcolor
        self.endpointsize = endpointsize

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
    def linewidth(self) -> float:
        """Return the line width in logical pixels.

        Returns
        -------
        float
            The positive width of the stroke.

        Examples
        --------
        >>> ArcObject(linewidth=3).linewidth
        3.0

        """
        return self._linewidth

    @linewidth.setter
    def linewidth(self, value: float) -> None:
        """Set the line width without changing the arc.

        Parameters
        ----------
        value
            The positive, finite width in logical pixels.

        Examples
        --------
        >>> occurrence = ArcObject()
        >>> occurrence.linewidth = 3
        >>> occurrence.linewidth
        3.0

        """
        self._linewidth = _positive_display_size(value, "Line width")

    @property
    def endpointsize(self) -> float:
        """Return the size of the endpoint markers in logical pixels.

        Returns
        -------
        float
            The positive size of each marker.

        Examples
        --------
        >>> ArcObject(endpointsize=8).endpointsize
        8.0

        """
        return self._endpointsize

    @endpointsize.setter
    def endpointsize(self, value: float) -> None:
        """Set the endpoint marker size without changing the arc.

        Parameters
        ----------
        value
            The positive, finite size in logical pixels.

        Examples
        --------
        >>> occurrence = ArcObject(show_endpoints=True)
        >>> occurrence.endpointsize = 10
        >>> occurrence.endpointsize
        10.0

        """
        self._endpointsize = _positive_display_size(value, "Endpoint size")
