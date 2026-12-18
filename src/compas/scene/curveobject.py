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
    show_stroke
        Whether to display the curve stroke.
    stroke_width
        Width of the curve stroke in logical pixels.
    show_endpoints
        Whether to display markers at the ends of the curve's domain.
    endpoint_color
        Marker color, defaulting to the scene object's base color.
    endpoint_size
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

    endpoint_color = ColorAttribute(inherit="vertex_contrast_color")
    __scene_state_namespace__ = "compas.scene.CurveObject"
    __scene_state_fields__ = (
        SceneStateField("resolution", int, default=128, required=False, editable=True),
        SceneStateField("show_stroke", bool, default=True, required=False, editable=True, update=lambda obj, value: setattr(obj, "show_stroke", _visibility(value))),
        SceneStateField("stroke_width", (int, float), default=1.0, required=False, editable=True),
        SceneStateField("show_endpoints", bool, default=False, required=False, editable=True, update=lambda obj, value: setattr(obj, "show_endpoints", _visibility(value))),
        SceneStateField("endpoint_color", (Color, type(None)), default=None, required=False, editable=True),
        SceneStateField("endpoint_size", (int, float), default=6.0, required=False, editable=True),
    )

    def __init__(
        self,
        item: Union[Curve, None] = None,
        *,
        resolution: int = 128,
        show_stroke: bool = True,
        stroke_width: float = 1.0,
        show_endpoints: bool = False,
        endpoint_color: Union[Color, None] = None,
        endpoint_size: float = 6.0,
        **kwargs: Any,
    ) -> None:
        """Configure a curve occurrence without changing its geometry.

        Parameters
        ----------
        item
            The bounded analytic curve, when already bound.
        resolution
            Number of segments sampled over the curve's native domain.
        show_stroke, show_endpoints
            Independent visibility of the stroke and endpoint markers.
        stroke_width, endpoint_size
            Stroke width and marker size in logical pixels.
        endpoint_color
            Marker color, defaulting to the scene object's base color.
        kwargs
            Shared scene-object settings such as color and visibility.

        Examples
        --------
        >>> CurveObject(show_stroke=False, show_endpoints=True).show_endpoints
        True

        """
        if item is not None and not isinstance(item, Curve):
            raise TypeError(f"CurveObject requires a Curve item. Received {type(item).__name__}.")
        super().__init__(item=item, **kwargs)
        self.resolution = resolution
        self.show_stroke = _visibility(show_stroke)
        self.stroke_width = stroke_width
        self.show_endpoints = _visibility(show_endpoints)
        self.endpoint_color = endpoint_color
        self.endpoint_size = endpoint_size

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
            try:
                curve = self.item
            except SceneItemNotBoundError:
                curve = None
            if isinstance(curve, Curve):
                curve.to_polyline(n=int(value))
        self._resolution = int(value)

    @property
    def stroke_width(self) -> float:
        """Return the width of the curve stroke.

        Returns
        -------
        float
            Positive width in logical pixels.

        Examples
        --------
        >>> CurveObject(stroke_width=2).stroke_width
        2.0

        """
        return self._stroke_width

    @stroke_width.setter
    def stroke_width(self, value: float) -> None:
        """Set the width of the curve stroke.

        Parameters
        ----------
        value
            Positive, finite width in logical pixels.

        Examples
        --------
        >>> occurrence = CurveObject()
        >>> occurrence.stroke_width = 2
        >>> occurrence.stroke_width
        2.0

        """
        self._stroke_width = _positive_display_size(value, "Stroke width")

    @property
    def endpoint_size(self) -> float:
        """Return the size of the endpoint markers.

        Returns
        -------
        float
            Positive marker size in logical pixels.

        Examples
        --------
        >>> CurveObject(endpoint_size=8).endpoint_size
        8.0

        """
        return self._endpoint_size

    @endpoint_size.setter
    def endpoint_size(self, value: float) -> None:
        """Set the size of the endpoint markers.

        Parameters
        ----------
        value
            Positive, finite size in logical pixels.

        Examples
        --------
        >>> occurrence = CurveObject()
        >>> occurrence.endpoint_size = 8
        >>> occurrence.endpoint_size
        8.0

        """
        self._endpoint_size = _positive_display_size(value, "Endpoint size")
