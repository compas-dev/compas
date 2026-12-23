"""Scene display settings for a Core plane."""

from typing import Any
from typing import Union
from warnings import warn

from compas.colors import Color
from compas.geometry import Plane

from .descriptors.color import ColorAttribute
from .geometryobject import GeometryObject
from .geometryobject import _accept_legacy_display_channels
from .geometryobject import _LegacyDisplayChannel
from .geometryobject import _reference_display_size
from .geometryobject import _resolve_renamed_setting
from .sceneobject import SceneStateField


class PlaneObject(GeometryObject):
    """Represent a plane with a finite display size.

    Parameters
    ----------
    size
        Deprecated alias for `basesize`.
    basesize
        Side length of the displayed square patch in scene units.
    show_base
        Whether to display the patch, perimeter, and base point.
    boundarycolor
        Color of the patch perimeter. Defaults to the base color.
    boundarywidth
        Width of the patch perimeter in logical pixels.
    basepointcolor
        Color of the base point marker. Defaults to the base color.
    basepointsize
        Size of the base point marker in logical pixels.
    show_normal
        Whether to display the normal arrow from the base point.
    normalcolor
        Color of the normal arrow. Defaults to the base color.
    normalwidth
        Width of the normal arrow shaft in logical pixels.
    kwargs
        The bound item and shared scene-object settings.

    Examples
    --------
    >>> from compas.scene import Scene
    >>> occurrence = Scene().add(Plane.worldXY(), basesize=2)
    >>> occurrence.basesize
    2.0

    """

    boundarycolor = ColorAttribute(inherit="contrastcolor")
    basepointcolor = ColorAttribute()
    normalcolor = ColorAttribute()

    surfacecolor = _LegacyDisplayChannel("color")
    linecolor = _LegacyDisplayChannel("boundarycolor", "normalcolor")
    linewidth = _LegacyDisplayChannel("boundarywidth", "normalwidth")
    pointcolor = _LegacyDisplayChannel("basepointcolor")
    pointsize = _LegacyDisplayChannel("basepointsize")

    _uses_generic_display_channels = False
    __scene_state_namespace__ = "compas.scene.PlaneObject"
    __scene_state_fields__ = (
        SceneStateField("basesize", (int, float), default=1.0, required=False, editable=True),
        SceneStateField("show_base", bool, default=True, required=False, editable=True),
        SceneStateField("boundarycolor", (Color, type(None)), default=None, required=False, editable=True),
        SceneStateField("boundarywidth", (int, float), default=1.0, required=False, editable=True),
        SceneStateField("basepointcolor", (Color, type(None)), default=None, required=False, editable=True),
        SceneStateField("basepointsize", (int, float), default=6.0, required=False, editable=True),
        SceneStateField("show_normal", bool, default=False, required=False, editable=True),
        SceneStateField("normalcolor", (Color, type(None)), default=None, required=False, editable=True),
        SceneStateField("normalwidth", (int, float), default=1.0, required=False, editable=True),
    )

    @_accept_legacy_display_channels
    def __init__(
        self,
        size: Union[float, None] = None,
        show_base: bool = True,
        boundarycolor: Union[Color, None] = None,
        boundarywidth: float = 1.0,
        basepointcolor: Union[Color, None] = None,
        basepointsize: float = 6.0,
        show_normal: bool = False,
        normalcolor: Union[Color, None] = None,
        normalwidth: float = 1.0,
        *,
        basesize: Union[float, None] = None,
        **kwargs: Any,
    ) -> None:
        """Configure the displayed plane in the scene.

        Parameters
        ----------
        size
            Deprecated alias for `basesize`.
        basesize
            Side length of the displayed square patch in scene units. Takes precedence over `size`.
        show_base
            Whether to display the patch, perimeter, and base point.
        boundarycolor
            Color of the patch perimeter. Defaults to the base color.
        boundarywidth
            Width of the patch perimeter in logical pixels.
        basepointcolor
            Color of the base point marker. Defaults to the base color.
        basepointsize
            Size of the base point marker in logical pixels.
        show_normal
            Whether to display the normal arrow from the base point.
        normalcolor
            Color of the normal arrow. Defaults to the base color.
        normalwidth
            Width of the normal arrow shaft in logical pixels.
        kwargs
            The bound item and shared scene-object settings.

        Examples
        --------
        >>> PlaneObject(basesize=3).basesize
        3.0

        """
        super().__init__(**kwargs)
        self.basesize = _resolve_renamed_setting("size", size, "basesize", basesize, 1.0)
        self.show_base = show_base
        self.boundarycolor = boundarycolor
        self.boundarywidth = boundarywidth
        self.basepointcolor = basepointcolor or self.color
        self.basepointsize = basepointsize
        self.show_normal = show_normal
        self.normalcolor = normalcolor or self.color
        self.normalwidth = normalwidth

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
    def size(self) -> float:
        """Return the base size. Use `basesize` instead."""
        warn("size is deprecated. Use basesize instead.", DeprecationWarning, stacklevel=2)
        return self.basesize

    @size.setter
    def size(self, value: float) -> None:
        warn("size is deprecated. Use basesize instead.", DeprecationWarning, stacklevel=2)
        self.basesize = value

    @property
    def basesize(self) -> float:
        """Return the side length of the displayed patch.

        Returns
        -------
        float
            The side length of the square patch in scene units.

        Examples
        --------
        >>> PlaneObject().basesize
        1.0

        """
        return self._basesize

    @basesize.setter
    def basesize(self, value: float) -> None:
        """Set the base size in scene units. Zero collapses the patch and its normal.

        Parameters
        ----------
        value
            The finite, nonnegative display size.

        Examples
        --------
        >>> occurrence = PlaneObject()
        >>> occurrence.basesize = 2.5
        >>> occurrence.basesize
        2.5

        """
        self._basesize = _reference_display_size(value)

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
