"""Scene settings for analytic shapes."""

from __future__ import annotations

from numbers import Integral
from typing import Any
from typing import Union
from typing import cast
from warnings import warn

from compas.colors import Color
from compas.geometry import Capsule
from compas.geometry import Cone
from compas.geometry import Cylinder
from compas.geometry import Shape
from compas.geometry import Sphere
from compas.geometry import Torus

from .descriptors.color import ColorAttribute
from .geometryobject import GeometryObject
from .geometryobject import _accept_legacy_display_channels
from .geometryobject import _LegacyDisplayChannel
from .geometryobject import _resolve_renamed_setting
from .sceneobject import SceneStateField

_SHAPE_DISPLAY_FIELDS = (
    SceneStateField("show_fill", bool, default=True, required=False, editable=True),
    SceneStateField("show_edges", bool, default=True, required=False, editable=True),
    SceneStateField("edgecolor", (Color, type(None)), default=None, required=False, editable=True),
    SceneStateField("edgewidth", (int, float), default=1.0, required=False, editable=True),
)


def _validate_resolution(value: object, name: str, minimum: int) -> int:
    """Validate the discretization interval count.

    Parameters
    ----------
    value
        The proposed interval count.
    name
        The label of the parameter direction.
    minimum
        Lowest resolution accepted in this direction.

    Returns
    -------
    int
        The validated count.

    Examples
    --------
    >>> _validate_resolution(8, "U", 3)
    8

    """
    if not isinstance(value, Integral) or isinstance(value, bool):
        raise TypeError(f"Shape-object {name} resolution should be an integer.")
    value = int(value)
    if value < minimum:
        raise ValueError(f"Shape-object {name} resolution should be at least {minimum}.")
    return value


def _update_u_resolution(sceneobject: ShapeObject, value: object) -> None:
    """Set the U resolution for the represented shape.

    Parameters
    ----------
    sceneobject
        The occurrence holding the discretization settings.
    value
        The proposed interval count.

    Examples
    --------
    >>> occurrence = ShapeObject(item=Sphere(1))
    >>> occurrence.update_editable_attribute("uresolution", 24)
    >>> occurrence.uresolution
    24

    """
    if not isinstance(sceneobject.item, (Cone, Cylinder, Sphere, Torus, Capsule)):
        raise ValueError("The represented shape does not use U resolution.")
    sceneobject.uresolution = _validate_resolution(value, "U", 3)


def _update_v_resolution(sceneobject: ShapeObject, value: object) -> None:
    """Set the V resolution for the represented shape.

    Parameters
    ----------
    sceneobject
        The occurrence holding the discretization settings.
    value
        The proposed interval count.

    Examples
    --------
    >>> occurrence = ShapeObject(item=Sphere(1))
    >>> occurrence.update_editable_attribute("vresolution", 24)
    >>> occurrence.vresolution
    24

    """
    if not isinstance(sceneobject.item, (Sphere, Torus, Capsule)):
        raise ValueError("The represented shape does not use V resolution.")
    minimum = 4 if isinstance(sceneobject.item, Capsule) else 3
    resolution = _validate_resolution(value, "V", minimum)
    if isinstance(sceneobject.item, Capsule) and resolution % 2:
        raise ValueError("Capsule V resolution should be even.")
    sceneobject.vresolution = resolution


class ShapeObject(GeometryObject):
    """Scene object for an analytic shape.

    Parameters
    ----------
    u, v
        Deprecated aliases for `uresolution` and `vresolution`.
    show_fill
        Whether to draw the shaded exterior.
    show_edges
        Whether to draw the geometric edges.
    edgecolor
        Color of geometric edges. Defaults to the base color.
    edgewidth
        Width of geometric edges in logical pixels.
    uresolution
        Number of discretization intervals in the first parameter direction.
    vresolution
        Number of discretization intervals in the second parameter direction.
    kwargs
        The bound item and shared scene-object settings.

    Examples
    --------
    >>> ShapeObject(item=Sphere(1), uresolution=24).uresolution
    24

    """

    edgecolor = ColorAttribute(inherit="contrastcolor")

    show_surfaces = _LegacyDisplayChannel("show_fill")
    show_lines = _LegacyDisplayChannel("show_edges")
    surfacecolor = _LegacyDisplayChannel("color")
    linecolor = _LegacyDisplayChannel("edgecolor")
    linewidth = _LegacyDisplayChannel("edgewidth")

    _uses_generic_display_channels = False
    __scene_state_namespace__ = "compas.scene.ShapeObject"
    __scene_state_fields__ = (
        *_SHAPE_DISPLAY_FIELDS,
        SceneStateField("uresolution", int, default=16, required=False, editable=True, update=_update_u_resolution),
        SceneStateField("vresolution", int, default=16, required=False, editable=True, update=_update_v_resolution),
    )

    @_accept_legacy_display_channels
    def __init__(
        self,
        u: Union[int, None] = None,
        v: Union[int, None] = None,
        *,
        show_fill: bool = True,
        show_edges: bool = True,
        edgecolor: Union[Color, None] = None,
        edgewidth: float = 1.0,
        uresolution: Union[int, None] = None,
        vresolution: Union[int, None] = None,
        **kwargs: Any,
    ) -> None:
        """Configure the display of a shape occurrence.

        Parameters
        ----------
        u, v
            Deprecated aliases for `uresolution` and `vresolution`.
        show_fill
            Whether to draw the shaded exterior.
        show_edges
            Whether to draw the geometric edges.
        edgecolor
            Color of geometric edges. Defaults to the base color.
        edgewidth
            Width of geometric edges in logical pixels.
        uresolution
            Number of discretization intervals in the first parameter direction. Takes precedence over `u`.
        vresolution
            Number of discretization intervals in the second parameter direction. Takes precedence over `v`.
        kwargs
            The bound item and shared scene-object settings.

        Examples
        --------
        >>> ShapeObject(item=Sphere(1), uresolution=24).uresolution
        24

        """
        super().__init__(**kwargs)
        self.show_fill = show_fill
        self.show_edges = show_edges
        self.edgecolor = edgecolor
        self.edgewidth = edgewidth
        self.uresolution = _resolve_renamed_setting("u", u, "uresolution", uresolution, 16)
        self.vresolution = _resolve_renamed_setting("v", v, "vresolution", vresolution, 16)

    @property
    def shape(self) -> Shape:
        """The analytic shape represented by this scene object."""
        return cast(Shape, self.item)

    @property
    def u(self) -> int:
        """Return the first parameter direction resolution. Use `uresolution` instead."""
        warn("u is deprecated. Use uresolution instead.", DeprecationWarning, stacklevel=2)
        return self.uresolution

    @u.setter
    def u(self, value: int) -> None:
        warn("u is deprecated. Use uresolution instead.", DeprecationWarning, stacklevel=2)
        self.uresolution = value

    @property
    def v(self) -> int:
        """Return the second parameter direction resolution. Use `vresolution` instead."""
        warn("v is deprecated. Use vresolution instead.", DeprecationWarning, stacklevel=2)
        return self.vresolution

    @v.setter
    def v(self, value: int) -> None:
        warn("v is deprecated. Use vresolution instead.", DeprecationWarning, stacklevel=2)
        self.vresolution = value
