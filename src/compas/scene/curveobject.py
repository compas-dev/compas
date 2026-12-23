"""Scene display settings for bounded parametric curves."""

from numbers import Integral
from typing import Any
from typing import Union

from compas.colors import Color
from compas.geometry import Curve

from ._strokeobject import _StrokeObject
from .descriptors.color import ColorAttribute
from .exceptions import SceneItemNotBoundError
from .sceneobject import SceneStateField
from .sceneobject import _positive_display_size
from .sceneobject import _visibility


class CurveObject(_StrokeObject):
    """Display a bounded curve with a sampled stroke and optional endpoints.

    Parameters
    ----------
    item
        The bounded analytic curve, when already bound.
    resolution
        Number of segments sampled over the curve's native domain.
    show_lines
        Whether to display the curve stroke.
    linewidth
        Width of the curve stroke in logical pixels.
    show_endpoints
        Whether to display markers at the ends of the curve's domain.
    endpointcolor
        Marker color, defaulting to the scene object's base color.
    endpointsize
        Marker size in logical pixels.
    kwargs
        Shared scene-object settings such as color and visibility.

    Examples
    --------
    >>> from compas.geometry import Bezier
    >>> from compas.scene import Scene
    >>> curve = Bezier([[0, 0, 0], [1, 2, 0], [2, 0, 0]])
    >>> occurrence = Scene().add(curve, resolution=24, show_endpoints=True)
    >>> occurrence.curve is curve and occurrence.resolution == 24
    True

    """

    endpointcolor = ColorAttribute(inherit="vertexcontrastcolor")
    __scene_state_namespace__ = "compas.scene.CurveObject"
    __scene_state_fields__ = (
        SceneStateField("resolution", int, default=128, required=False, editable=True),
        SceneStateField("show_lines", bool, default=True, required=False, editable=True, update=lambda obj, value: setattr(obj, "show_lines", _visibility(value))),
        SceneStateField("linewidth", (int, float), default=1.0, required=False, editable=True),
        SceneStateField("show_endpoints", bool, default=False, required=False, editable=True, update=lambda obj, value: setattr(obj, "show_endpoints", _visibility(value))),
        SceneStateField("endpointcolor", (Color, type(None)), default=None, required=False, editable=True),
        SceneStateField("endpointsize", (int, float), default=6.0, required=False, editable=True),
    )

    def __init__(
        self,
        item: Union[Curve, None] = None,
        *,
        resolution: int = 128,
        show_lines: bool = True,
        linewidth: float = 1.0,
        show_endpoints: bool = False,
        endpointcolor: Union[Color, None] = None,
        endpointsize: float = 6.0,
        **kwargs: Any,
    ) -> None:
        """Configure a curve occurrence without changing its geometry.

        Parameters
        ----------
        item
            The bounded analytic curve, when already bound.
        resolution
            Number of segments sampled over the curve's native domain.
        show_lines, show_endpoints
            Independent visibility of the stroke and endpoint markers.
        linewidth, endpointsize
            Line width and marker size in logical pixels.
        endpointcolor
            Marker color, defaulting to the scene object's base color.
        kwargs
            Shared scene-object settings such as color and visibility.

        Examples
        --------
        >>> CurveObject(show_lines=False, show_endpoints=True).show_endpoints
        True

        """
        if item is not None and not isinstance(item, Curve):
            raise TypeError(f"CurveObject requires a Curve item. Received {type(item).__name__}.")
        super().__init__(item=item, **kwargs)
        self.resolution = resolution
        self.show_lines = _visibility(show_lines)
        self.linewidth = linewidth
        self.show_endpoints = _visibility(show_endpoints)
        self.endpointcolor = endpointcolor
        self.endpointsize = endpointsize

    @property
    def curve(self) -> Curve:
        """Return the original curve in item coordinates.

        Returns
        -------
        Curve
            The curve bound to the occurrence.

        Examples
        --------
        >>> from compas.geometry import LineCurve
        >>> curve = LineCurve([0, 0, 0], [1, 0, 0])
        >>> CurveObject(curve).curve is curve
        True

        """
        curve = self.item
        if not isinstance(curve, Curve):
            raise TypeError(f"CurveObject {self.name!r} requires a Curve binding. Received {type(curve).__name__}.")
        return curve

    @property
    def resolution(self) -> int:
        """Return the number of segments used to draw the stroke.

        Returns
        -------
        int
            The authored segment count.

        Examples
        --------
        >>> CurveObject(resolution=12).resolution
        12

        """
        return self._resolution

    @resolution.setter
    def resolution(self, value: int) -> None:
        """Set a segment count accepted by the bound curve.

        Parameters
        ----------
        value
            Positive integer. The curve can require more segments for a
            complete loop.

        Examples
        --------
        >>> from compas.geometry import LineCurve
        >>> occurrence = CurveObject(LineCurve([0, 0, 0], [1, 0, 0]))
        >>> occurrence.resolution = 1
        >>> occurrence.resolution
        1

        """
        if isinstance(value, bool) or not isinstance(value, Integral):
            raise TypeError("Curve resolution should be an integer.")
        if value < 1:
            raise ValueError("Curve resolution should be at least one segment.")
        if value < 3:
            # A complete loop needs at least three segments. Use the curve's
            # sampling rules to check this before replacing the current resolution.
            try:
                curve = self.item
            except SceneItemNotBoundError:
                curve = None
            if isinstance(curve, Curve):
                curve.to_polyline(n=int(value))
        self._resolution = int(value)

    @property
    def linewidth(self) -> float:
        """Return the width of the curve stroke.

        Returns
        -------
        float
            Positive width in logical pixels.

        Examples
        --------
        >>> CurveObject(linewidth=2).linewidth
        2.0

        """
        return self._linewidth

    @linewidth.setter
    def linewidth(self, value: float) -> None:
        """Set the width of the curve stroke.

        Parameters
        ----------
        value
            Positive, finite width in logical pixels.

        Examples
        --------
        >>> occurrence = CurveObject()
        >>> occurrence.linewidth = 2
        >>> occurrence.linewidth
        2.0

        """
        self._linewidth = _positive_display_size(value, "Line width")

    @property
    def endpointsize(self) -> float:
        """Return the size of the endpoint markers.

        Returns
        -------
        float
            Positive marker size in logical pixels.

        Examples
        --------
        >>> CurveObject(endpointsize=8).endpointsize
        8.0

        """
        return self._endpointsize

    @endpointsize.setter
    def endpointsize(self, value: float) -> None:
        """Set the size of the endpoint markers.

        Parameters
        ----------
        value
            Positive, finite size in logical pixels.

        Examples
        --------
        >>> occurrence = CurveObject()
        >>> occurrence.endpointsize = 8
        >>> occurrence.endpointsize
        8.0

        """
        self._endpointsize = _positive_display_size(value, "Endpoint size")
