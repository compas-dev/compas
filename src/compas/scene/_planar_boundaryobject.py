"""Display settings shared by filled planar regions and polygons."""

from typing import Any
from typing import Generic
from typing import TypeVar
from typing import Union
from typing import cast

from compas.colors import Color
from compas.geometry import PlanarRegion
from compas.geometry import Polygon

from .descriptors.color import ColorAttribute
from .sceneobject import SceneObject
from .sceneobject import SceneStateField
from .sceneobject import _positive_display_size

_Item = TypeVar("_Item", Polygon, PlanarRegion)

_PLANAR_BOUNDARY_STATE_FIELDS = (
    SceneStateField("show_fill", bool, default=True, required=False, editable=True),
    SceneStateField("show_boundary", bool, default=True, required=False, editable=True),
    SceneStateField("boundarycolor", (Color, type(None)), default=None, required=False, editable=True),
    SceneStateField("boundarywidth", (int, float), default=1.0, required=False, editable=True),
)


class _PlanarBoundaryObject(SceneObject, Generic[_Item]):
    """Hold independent fill and perimeter settings.

    Examples
    --------
    >>> from compas.scene import PolygonObject
    >>> PolygonObject(show_fill=False).show_fill
    False

    """

    _item_type: type[_Item]
    boundarycolor = ColorAttribute(inherit="contrastcolor")

    def __init__(
        self,
        item: Union[_Item, None] = None,
        *,
        show_fill: bool = True,
        show_boundary: bool = True,
        boundarycolor: Union[Color, None] = None,
        boundarywidth: float = 1.0,
        **kwargs: Any,
    ) -> None:
        """Create a planar occurrence with independently configured channels.

        Parameters
        ----------
        item
            The represented planar item, when it is already bound.
        show_fill
            Whether to display the fill.
        show_boundary
            Whether to display the perimeter.
        boundarycolor
            Perimeter color. None derives it from the current base color.
        boundarywidth
            The positive width of the perimeter in logical pixels.
        kwargs
            Shared scene-object settings forwarded to the base class.

        Examples
        --------
        >>> from compas.scene import PolygonObject
        >>> occurrence = PolygonObject(color=Color.blue(), show_boundary=False)
        >>> occurrence.automatic_color("boundarycolor") == occurrence.contrastcolor
        True
        >>> occurrence.show_boundary
        False

        """
        if item is not None and not isinstance(item, self._item_type):
            raise TypeError(f"{type(self).__name__} requires a {self._item_type.__name__} item. Received {type(item).__name__}.")
        if not isinstance(show_fill, bool) or not isinstance(show_boundary, bool):
            raise TypeError(f"{self._item_type.__name__} channel visibility requires booleans.")
        super().__init__(item=item, **kwargs)
        self.show_fill = show_fill
        self.show_boundary = show_boundary
        self.boundarycolor = boundarycolor
        self.boundarywidth = boundarywidth

    @property
    def geometry(self) -> _Item:
        """Return the represented planar geometry in item coordinates."""
        return cast(_Item, self.item)

    @property
    def boundarywidth(self) -> float:
        """Return the perimeter stroke width in logical pixels.

        Returns
        -------
        float
            The positive width of the boundary stroke.

        Examples
        --------
        >>> from compas.scene import PolygonObject
        >>> PolygonObject(boundarywidth=3).boundarywidth
        3.0

        """
        return self._boundarywidth

    @boundarywidth.setter
    def boundarywidth(self, value: float) -> None:
        """Set the perimeter stroke width without changing the geometry.

        Parameters
        ----------
        value
            The positive, finite width in logical pixels.

        Examples
        --------
        >>> from compas.scene import PolygonObject
        >>> occurrence = PolygonObject()
        >>> occurrence.boundarywidth = 3
        >>> occurrence.boundarywidth
        3.0

        """
        self._boundarywidth = _positive_display_size(value, "Boundary width")
