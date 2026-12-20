"""Shared scene settings for closed analytic conics."""

from typing import Any
from typing import Generic
from typing import TypeVar
from typing import Union

from compas.colors import Color
from compas.geometry import Circle
from compas.geometry import Ellipse

from ._strokeobject import _StrokeObject
from .descriptors.color import ColorAttribute
from .sceneobject import SceneStateField
from .sceneobject import _positive_display_size

_CLOSED_CONIC_STATE_FIELDS = (
    SceneStateField("show_lines", bool, default=True, required=False, editable=True),
    SceneStateField("linewidth", (int, float), default=1.0, required=False, editable=True),
    SceneStateField("show_center", bool, default=False, required=False, editable=True),
    SceneStateField("centercolor", Color, required=False, editable=True),
    SceneStateField("centersize", (int, float), default=6.0, required=False, editable=True),
)


ConicT = TypeVar("ConicT", Circle, Ellipse)


class _ClosedConicObject(_StrokeObject, Generic[ConicT]):
    """Hold the authored stroke and center marker settings of a closed conic.

    Parameters
    ----------
    item
        The represented conic, when it is already bound.
    show_lines
        Whether to display the stroke.
    linewidth
        The positive line width in logical pixels.
    show_center
        Whether to display the center marker.
    centercolor
        Color of the center marker. Defaults to the initial base color.
    centersize
        The positive marker size in logical pixels.
    kwargs
        Shared scene-object settings, including color and visibility.

    Examples
    --------
    >>> from compas.scene import CircleObject
    >>> occurrence = CircleObject(Circle(2), show_center=True, centersize=8)
    >>> occurrence.show_lines, occurrence.show_center, occurrence.centersize
    (True, True, 8.0)

    """

    _conic_type: type[ConicT]
    centercolor = ColorAttribute()

    def __init__(
        self,
        item: Union[ConicT, None] = None,
        *,
        show_lines: bool = True,
        linewidth: float = 1.0,
        show_center: bool = False,
        centercolor: Union[Color, None] = None,
        centersize: float = 6.0,
        **kwargs: Any,
    ) -> None:
        """Initialize an occurrence with independent stroke and marker settings.

        Parameters
        ----------
        item
            The represented conic, when it is already bound.
        show_lines
            Whether to display the stroke.
        linewidth
            The positive line width in logical pixels.
        show_center
            Whether to display the center marker.
        centercolor
            Color of the center marker. Defaults to the initial base color.
        centersize
            The positive marker size in logical pixels.
        kwargs
            Shared scene-object settings forwarded to the base class.

        Examples
        --------
        >>> from compas.scene import EllipseObject
        >>> EllipseObject(Ellipse(2, 1), linewidth=3).linewidth
        3.0

        """
        conic_name = self._conic_type.__name__
        if item is not None and not isinstance(item, self._conic_type):
            raise TypeError(f"{conic_name}Object requires an item of type {conic_name}. Received {type(item).__name__}.")
        if not isinstance(show_lines, bool) or not isinstance(show_center, bool):
            raise TypeError(f"{conic_name} channel visibility requires booleans.")
        super().__init__(item=item, **kwargs)
        self.show_lines = show_lines
        self.linewidth = linewidth
        self.show_center = show_center
        self.centercolor = centercolor if centercolor is not None else self.color
        self.centersize = centersize

    @property
    def linewidth(self) -> float:
        """Return the line width in logical pixels.

        Returns
        -------
        float
            The positive width of the stroke.

        Examples
        --------
        >>> from compas.scene import CircleObject
        >>> CircleObject(linewidth=3).linewidth
        3.0

        """
        return self._linewidth

    @linewidth.setter
    def linewidth(self, value: float) -> None:
        """Set the line width in logical pixels.

        Parameters
        ----------
        value
            The positive, finite width of the stroke.

        Examples
        --------
        >>> from compas.scene import CircleObject
        >>> occurrence = CircleObject()
        >>> occurrence.linewidth = 4
        >>> occurrence.linewidth
        4.0

        """
        self._linewidth = _positive_display_size(value, "Line width")

    @property
    def centersize(self) -> float:
        """Return the center marker size in logical pixels.

        Returns
        -------
        float
            The positive size of the marker.

        Examples
        --------
        >>> from compas.scene import EllipseObject
        >>> EllipseObject(centersize=8).centersize
        8.0

        """
        return self._centersize

    @centersize.setter
    def centersize(self, value: float) -> None:
        """Set the center marker size in logical pixels.

        Parameters
        ----------
        value
            The positive, finite size of the marker.

        Examples
        --------
        >>> from compas.scene import EllipseObject
        >>> occurrence = EllipseObject(show_center=True)
        >>> occurrence.centersize = 10
        >>> occurrence.centersize
        10.0

        """
        self._centersize = _positive_display_size(value, "Center size")

    def _bound_conic(self) -> ConicT:
        """Return the analytic item declared by this occurrence.

        Returns
        -------
        Union[Circle, Ellipse]
            The bound conic in item coordinates.

        Examples
        --------
        >>> from compas.scene import CircleObject
        >>> circle = Circle(2)
        >>> CircleObject(circle)._bound_conic() is circle
        True

        """
        item = self.item
        if not isinstance(item, self._conic_type):
            name = self._conic_type.__name__
            raise TypeError(f"{name}Object {self.name!r} requires a binding of type {name}. Received {type(item).__name__}.")
        return item
