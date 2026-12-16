"""Scene display settings for a Core plane."""

from typing import Any
from typing import Union

from compas.colors import Color
from compas.geometry import Plane

from .descriptors.color import ColorAttribute
from .geometryobject import GeometryObject
from .geometryobject import _reference_display_size
from .sceneobject import SceneStateField


class PlaneObject(GeometryObject):
    """Represent a plane with a finite display size.

    Parameters
    ----------
    base_size
        Side length of the displayed square patch in scene units.
    show_base
        Whether to display the patch, perimeter, and base point.
    boundary_color
        Color of the patch perimeter. Defaults to the base color.
    boundary_width
        Width of the patch perimeter in logical pixels.
    base_point_color
        Color of the base point marker. Defaults to the base color.
    base_point_size
        Size of the base point marker in logical pixels.
    show_normal
        Whether to display the normal arrow from the base point.
    normal_color
        Color of the normal arrow. Defaults to the base color.
    normal_width
        Width of the normal arrow shaft in logical pixels.
    kwargs
        The bound item and shared scene-object settings.

    Examples
    --------
    >>> from compas.scene import Scene
    >>> occurrence = Scene().add(Plane.worldXY(), base_size=2)
    >>> occurrence.base_size
    2.0

    """

    boundary_color = ColorAttribute(inherit="contrast_color")
    base_point_color = ColorAttribute()
    normal_color = ColorAttribute()

    __scene_state_namespace__ = "compas.scene.PlaneObject"
    __scene_state_fields__ = (
        SceneStateField("base_size", (int, float), default=1.0, required=False, editable=True),
        SceneStateField("show_base", bool, default=True, required=False, editable=True),
        SceneStateField("boundary_color", (Color, type(None)), default=None, required=False, editable=True),
        SceneStateField("boundary_width", (int, float), default=1.0, required=False, editable=True),
        SceneStateField("base_point_color", (Color, type(None)), default=None, required=False, editable=True),
        SceneStateField("base_point_size", (int, float), default=6.0, required=False, editable=True),
        SceneStateField("show_normal", bool, default=False, required=False, editable=True),
        SceneStateField("normal_color", (Color, type(None)), default=None, required=False, editable=True),
        SceneStateField("normal_width", (int, float), default=1.0, required=False, editable=True),
    )

    def __init__(
        self,
        base_size: float = 1.0,
        show_base: bool = True,
        boundary_color: Union[Color, None] = None,
        boundary_width: float = 1.0,
        base_point_color: Union[Color, None] = None,
        base_point_size: float = 6.0,
        show_normal: bool = False,
        normal_color: Union[Color, None] = None,
        normal_width: float = 1.0,
        **kwargs: Any,
    ) -> None:
        """Configure the displayed plane in the scene.

        Parameters
        ----------
        base_size
            Side length of the displayed square patch in scene units.
        show_base
            Whether to display the patch, perimeter, and base point.
        boundary_color
            Color of the patch perimeter. Defaults to the base color.
        boundary_width
            Width of the patch perimeter in logical pixels.
        base_point_color
            Color of the base point marker. Defaults to the base color.
        base_point_size
            Size of the base point marker in logical pixels.
        show_normal
            Whether to display the normal arrow from the base point.
        normal_color
            Color of the normal arrow. Defaults to the base color.
        normal_width
            Width of the normal arrow shaft in logical pixels.
        kwargs
            The bound item and shared scene-object settings.

        Examples
        --------
        >>> PlaneObject(base_size=3).base_size
        3.0

        """
        super().__init__(**kwargs)
        self.base_size = base_size
        self.show_base = show_base
        self.boundary_color = boundary_color
        self.boundary_width = boundary_width
        self.base_point_color = base_point_color or self.color
        self.base_point_size = base_point_size
        self.show_normal = show_normal
        self.normal_color = normal_color or self.color
        self.normal_width = normal_width

    @property
    def plane(self) -> Plane:
        """Return the plane bound to the occurrence.

        Returns
        -------
        Plane
            The bound plane in item coordinates.

        Examples
        --------
        >>> item = Plane.worldXY()
        >>> PlaneObject(item=item).plane is item
        True

        """
        item = self.item
        if not isinstance(item, Plane):
            raise TypeError(f"PlaneObject {self.name!r} requires a Plane binding. Received {type(item).__name__}.")
        return item

    @property
    def base_size(self) -> float:
        """Return the side length of the displayed patch.

        Returns
        -------
        float
            The side length of the square patch in scene units.

        Examples
        --------
        >>> PlaneObject().base_size
        1.0

        """
        return self._base_size

    @base_size.setter
    def base_size(self, value: float) -> None:
        """Set the base size in scene units. Zero collapses the patch and its normal.

        Parameters
        ----------
        value
            The finite, nonnegative display size.

        Examples
        --------
        >>> occurrence = PlaneObject()
        >>> occurrence.base_size = 2.5
        >>> occurrence.base_size
        2.5

        """
        self._base_size = _reference_display_size(value)

    @property
    def show_base(self) -> bool:
        """Return whether to draw the patch, perimeter, and base point.

        Returns
        -------
        bool
            The authored visibility of the complete plane base.

        Examples
        --------
        >>> PlaneObject(show_base=True).show_base
        True

        """
        return self._show_base

    @show_base.setter
    def show_base(self, show: bool) -> None:
        """Set the visibility of the patch, perimeter, and base point.

        Parameters
        ----------
        show
            Whether the complete plane base is visible.

        Examples
        --------
        >>> occurrence = PlaneObject()
        >>> occurrence.show_base = True
        >>> occurrence.show_base
        True

        """
        if not isinstance(show, bool):
            raise TypeError("Plane base visibility should be a boolean.")
        self._show_base = show

    @property
    def show_normal(self) -> bool:
        """Return whether to draw the normal arrow.

        Returns
        -------
        bool
            The authored visibility of the normal arrow.

        Examples
        --------
        >>> PlaneObject(show_normal=True).show_normal
        True

        """
        return self._show_normal

    @show_normal.setter
    def show_normal(self, show: bool) -> None:
        """Set the visibility of the normal arrow.

        Parameters
        ----------
        show
            Whether the normal arrow is visible.

        Examples
        --------
        >>> occurrence = PlaneObject()
        >>> occurrence.show_normal = True
        >>> occurrence.show_normal
        True

        """
        if not isinstance(show, bool):
            raise TypeError("Plane normal visibility should be a boolean.")
        self._show_normal = show
