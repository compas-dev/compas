"""Shared scene settings for finite display spans of unbounded conics."""

from math import isfinite
from typing import Any
from typing import Generic
from typing import TypeVar
from typing import Union

from compas.colors import Color
from compas.geometry import Hyperbola
from compas.geometry import Parabola

from ._strokeobject import _StrokeObject
from .descriptors.color import ColorAttribute
from .exceptions import SceneItemNotBoundError
from .sceneobject import SceneStateField
from .sceneobject import _positive_display_size

_START_PARAMETER = -1.0
_END_PARAMETER = 1.0
_UNBOUNDED_CONIC_STATE_FIELDS = (
    SceneStateField("start_parameter", (int, float), default=_START_PARAMETER, required=False, editable=True),
    SceneStateField("end_parameter", (int, float), default=_END_PARAMETER, required=False, editable=True),
    SceneStateField("stroke_width", (int, float), default=1.0, required=False, editable=True),
    SceneStateField("show_endpoints", bool, default=False, required=False, editable=True),
    SceneStateField("endpoint_color", (Color, type(None)), default=None, required=False, editable=True),
    SceneStateField("endpoint_size", (int, float), default=6.0, required=False, editable=True),
)


ConicT = TypeVar("ConicT", Hyperbola, Parabola)


class _UnboundedConicObject(_StrokeObject, Generic[ConicT]):
    """Hold the authored display span, stroke, and markers of an unbounded conic.

    Parameters
    ----------
    item
        The represented conic, when it is already bound.
    start_parameter
        The finite native parameter at the start of the display span.
    end_parameter
        The finite native parameter at the end of the display span.
    stroke_width
        The positive stroke width in logical pixels.
    show_endpoints
        Whether to display markers at the ends of the span.
    endpoint_color
        Color of the endpoint markers. Defaults to the base color.
    endpoint_size
        The positive endpoint marker size in logical pixels.
    kwargs
        Shared scene-object settings, including color and visibility.

    Examples
    --------
    >>> from compas.scene import ParabolaObject
    >>> occurrence = ParabolaObject(Parabola(1), start_parameter=-2, show_endpoints=True)
    >>> occurrence.display_domain, occurrence.show_endpoints
    ((-2.0, 1.0), True)

    """

    endpoint_color = ColorAttribute(inherit="vertex_contrast_color")

    _conic_type: type[ConicT]

    def __init__(
        self,
        item: Union[ConicT, None] = None,
        *,
        start_parameter: float = _START_PARAMETER,
        end_parameter: float = _END_PARAMETER,
        stroke_width: float = 1.0,
        show_endpoints: bool = False,
        endpoint_color: Union[Color, None] = None,
        endpoint_size: float = 6.0,
        **kwargs: Any,
    ) -> None:
        """Create an occurrence with a finite display span.

        Parameters
        ----------
        item
            The represented conic, when it is already bound.
        start_parameter
            The finite native parameter at the start of the display span.
        end_parameter
            The finite native parameter at the end of the display span.
        stroke_width
            The positive stroke width in logical pixels.
        show_endpoints
            Whether to display markers at the ends of the span.
        endpoint_color
            Color of the endpoint markers. Defaults to the base color.
        endpoint_size
            The positive endpoint marker size in logical pixels.
        kwargs
            Shared scene-object settings, including color and visibility.

        Examples
        --------
        >>> from compas.scene import HyperbolaObject
        >>> HyperbolaObject(Hyperbola(2, 1), start_parameter=2, end_parameter=-2).display_domain
        (2.0, -2.0)

        """
        if item is not None and not isinstance(item, self._conic_type):
            raise TypeError(f"{type(self).__name__} requires an item of type {self._conic_type.__name__}.")
        if not isinstance(show_endpoints, bool):
            raise TypeError("Endpoint visibility requires a boolean.")
        super().__init__(item=item, **kwargs)
        self._set_display_domain(start_parameter, end_parameter)
        self.stroke_width = stroke_width
        self.show_endpoints = show_endpoints
        self.endpoint_color = endpoint_color
        self.endpoint_size = endpoint_size

    @property
    def display_domain(self) -> tuple[float, float]:
        """Return the ordered parameters used to sample the visible span.

        Returns
        -------
        tuple[float, float]
            The start and end native parameters. A descending span reverses traversal.

        Examples
        --------
        >>> from compas.scene import ParabolaObject
        >>> occurrence = ParabolaObject(Parabola(1), start_parameter=-2, end_parameter=3)
        >>> occurrence.display_domain
        (-2.0, 3.0)

        """
        return self._display_domain

    @property
    def start_parameter(self) -> float:
        """Return the native parameter where the displayed span starts.

        Returns
        -------
        float
            The finite start parameter, distinct from the end parameter.

        Examples
        --------
        >>> from compas.scene import ParabolaObject
        >>> ParabolaObject().start_parameter
        -1.0

        """
        return self._display_domain[0]

    @start_parameter.setter
    def start_parameter(self, value: float) -> None:
        """Set the start of the displayed span.

        Parameters
        ----------
        value
            The finite start parameter, distinct from the end parameter.

        Examples
        --------
        >>> from compas.scene import ParabolaObject
        >>> occurrence = ParabolaObject()
        >>> occurrence.start_parameter = -3
        >>> occurrence.display_domain
        (-3.0, 1.0)

        """
        self._set_display_domain(value, self.end_parameter)

    @property
    def end_parameter(self) -> float:
        """Return the native parameter where the displayed span ends.

        Returns
        -------
        float
            The finite end parameter, distinct from the start parameter.

        Examples
        --------
        >>> from compas.scene import HyperbolaObject
        >>> HyperbolaObject().end_parameter
        1.0

        """
        return self._display_domain[1]

    @end_parameter.setter
    def end_parameter(self, value: float) -> None:
        """Set the end of the displayed span.

        Parameters
        ----------
        value
            The finite end parameter, distinct from the start parameter.

        Examples
        --------
        >>> from compas.scene import HyperbolaObject
        >>> occurrence = HyperbolaObject()
        >>> occurrence.end_parameter = 2
        >>> occurrence.display_domain
        (-1.0, 2.0)

        """
        self._set_display_domain(self.start_parameter, value)

    @property
    def stroke_width(self) -> float:
        """Return the stroke width in logical pixels.

        Returns
        -------
        float
            The positive stroke width.

        Examples
        --------
        >>> from compas.scene import HyperbolaObject
        >>> HyperbolaObject(stroke_width=3).stroke_width
        3.0

        """
        return self._stroke_width

    @stroke_width.setter
    def stroke_width(self, value: float) -> None:
        """Set the stroke width in logical pixels.

        Parameters
        ----------
        value
            The positive, finite stroke width.

        Examples
        --------
        >>> from compas.scene import ParabolaObject
        >>> occurrence = ParabolaObject()
        >>> occurrence.stroke_width = 4
        >>> occurrence.stroke_width
        4.0

        """
        self._stroke_width = _positive_display_size(value, "Stroke width")

    @property
    def endpoint_size(self) -> float:
        """Return the endpoint marker size in logical pixels.

        Returns
        -------
        float
            The positive size of the endpoint markers.

        Examples
        --------
        >>> from compas.scene import HyperbolaObject
        >>> HyperbolaObject(endpoint_size=8).endpoint_size
        8.0

        """
        return self._endpoint_size

    @endpoint_size.setter
    def endpoint_size(self, value: float) -> None:
        """Set the endpoint marker size in logical pixels.

        Parameters
        ----------
        value
            The positive, finite endpoint marker size.

        Examples
        --------
        >>> from compas.scene import HyperbolaObject
        >>> occurrence = HyperbolaObject(show_endpoints=True)
        >>> occurrence.endpoint_size = 10
        >>> occurrence.endpoint_size
        10.0

        """
        self._endpoint_size = _positive_display_size(value, "Endpoint size")

    def _set_display_domain(self, start: float, end: float) -> None:
        """Validate and assign both parameters of the displayed span.

        Parameters
        ----------
        start
            The finite initial parameter.
        end
            The finite final parameter, distinct from `start`.

        Examples
        --------
        >>> from compas.scene import HyperbolaObject
        >>> occurrence = HyperbolaObject(Hyperbola(2, 1))
        >>> occurrence._set_display_domain(-2, 1.5)
        >>> occurrence.display_domain
        (-2.0, 1.5)

        """
        if any(isinstance(value, bool) or not isinstance(value, (int, float)) for value in (start, end)):
            raise TypeError("Display parameters should be numbers.")
        try:
            bounds = float(start), float(end)
        except OverflowError as error:
            raise ValueError("Display parameters should be finite.") from error
        if not all(isfinite(value) for value in bounds):
            raise ValueError("Display parameters should be finite.")
        if bounds[0] == bounds[1]:
            raise ValueError("Display parameters should be distinct.")
        try:
            conic = self.item
        except SceneItemNotBoundError:
            conic = None
        if isinstance(conic, self._conic_type):
            try:
                finite = all(isfinite(coord) for parameter in bounds for coord in conic.point_at(parameter, world=False))
            except OverflowError:
                finite = False
            if not finite:
                raise ValueError("Display parameters should produce finite curve points.")
        self._display_domain = bounds

    def _bound_conic(self) -> ConicT:
        """Return the analytic item declared by this occurrence.

        Returns
        -------
        Union[Hyperbola, Parabola]
            The bound conic in item coordinates.

        Examples
        --------
        >>> from compas.scene import ParabolaObject
        >>> parabola = Parabola(1)
        >>> ParabolaObject(parabola)._bound_conic() is parabola
        True

        """
        item = self.item
        if not isinstance(item, self._conic_type):
            raise TypeError(f"{type(self).__name__} {self.name!r} requires a binding of type {self._conic_type.__name__}.")
        return item
