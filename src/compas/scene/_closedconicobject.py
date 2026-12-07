"""Shared scene settings for closed analytic conics."""

from typing import Any
from typing import Generic
from typing import TypeVar
from typing import Union

from compas.colors import Color
from compas.geometry import Circle
from compas.geometry import Ellipse

from .descriptors.color import ColorAttribute
from .sceneobject import SceneObject
from .sceneobject import SceneStateField
from .sceneobject import _positive_display_size

_CLOSED_CONIC_STATE_FIELDS = (
    SceneStateField("show_stroke", bool, default=True, required=False, editable=True),
    SceneStateField("stroke_width", (int, float), default=1.0, required=False, editable=True),
    SceneStateField("show_center", bool, default=False, required=False, editable=True),
    SceneStateField("center_color", Color, required=False, editable=True),
    SceneStateField("center_size", (int, float), default=6.0, required=False, editable=True),
)


ConicT = TypeVar("ConicT", Circle, Ellipse)


class _ClosedConicObject(SceneObject, Generic[ConicT]):
    """Hold the authored stroke and center marker settings of a closed conic.

    Parameters
    ----------
    item
        The represented conic, when it is already bound.
    show_stroke
        Whether to display the stroke in the base color.
    stroke_width
        The positive stroke width in logical pixels.
    show_center
        Whether to display the center marker.
    center_color
        Color of the center marker. Defaults to the initial base color.
    center_size
        The positive marker size in logical pixels.
    kwargs
        Shared scene-object settings, including color and visibility.

    Examples
    --------
    >>> from compas.scene import CircleObject
    >>> occurrence = CircleObject(Circle(2), show_center=True, center_size=8)
    >>> occurrence.show_stroke, occurrence.show_center, occurrence.center_size
    (True, True, 8.0)

    """

    _conic_type: type[ConicT]
    center_color = ColorAttribute()

    def __init__(
        self,
        item: Union[ConicT, None] = None,
        *,
        show_stroke: bool = True,
        stroke_width: float = 1.0,
        show_center: bool = False,
        center_color: Union[Color, None] = None,
        center_size: float = 6.0,
        **kwargs: Any,
    ) -> None:
        """Initialize an occurrence with independent stroke and marker settings.

        Parameters
        ----------
        item
            The represented conic, when it is already bound.
        show_stroke
            Whether to display the stroke in the base color.
        stroke_width
            The positive stroke width in logical pixels.
        show_center
            Whether to display the center marker.
        center_color
            Color of the center marker. Defaults to the initial base color.
        center_size
            The positive marker size in logical pixels.
        kwargs
            Shared scene-object settings forwarded to the base class.

        Examples
        --------
        >>> from compas.scene import EllipseObject
        >>> EllipseObject(Ellipse(2, 1), stroke_width=3).stroke_width
        3.0

        """
        conic_name = self._conic_type.__name__
        if item is not None and not isinstance(item, self._conic_type):
            raise TypeError(f"{conic_name}Object requires an item of type {conic_name}. Received {type(item).__name__}.")
        if not isinstance(show_stroke, bool) or not isinstance(show_center, bool):
            raise TypeError(f"{conic_name} channel visibility requires booleans.")
        super().__init__(item=item, **kwargs)
        self.show_stroke = show_stroke
        self.stroke_width = stroke_width
        self.show_center = show_center
        self.center_color = center_color if center_color is not None else self.color
        self.center_size = center_size

    @property
    def stroke_width(self) -> float:
        """Return the stroke width in logical pixels.

        Returns
        -------
        float
            The positive width of the stroke.

        Examples
        --------
        >>> from compas.scene import CircleObject
        >>> CircleObject(stroke_width=3).stroke_width
        3.0

        """
        return self._stroke_width

    @stroke_width.setter
    def stroke_width(self, value: float) -> None:
        """Set the stroke width in logical pixels.

        Parameters
        ----------
        value
            The positive, finite width of the stroke.

        Examples
        --------
        >>> from compas.scene import CircleObject
        >>> occurrence = CircleObject()
        >>> occurrence.stroke_width = 4
        >>> occurrence.stroke_width
        4.0

        """
        self._stroke_width = _positive_display_size(value, "Stroke width")

    @property
    def center_size(self) -> float:
        """Return the center marker size in logical pixels.

        Returns
        -------
        float
            The positive size of the marker.

        Examples
        --------
        >>> from compas.scene import EllipseObject
        >>> EllipseObject(center_size=8).center_size
        8.0

        """
        return self._center_size

    @center_size.setter
    def center_size(self, value: float) -> None:
        """Set the center marker size in logical pixels.

        Parameters
        ----------
        value
            The positive, finite size of the marker.

        Examples
        --------
        >>> from compas.scene import EllipseObject
        >>> occurrence = EllipseObject(show_center=True)
        >>> occurrence.center_size = 10
        >>> occurrence.center_size
        10.0

        """
        self._center_size = _positive_display_size(value, "Center size")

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
