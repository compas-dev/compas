"""Scene settings for parametric surfaces."""

from __future__ import annotations

from numbers import Integral
from typing import Any
from typing import Union
from typing import cast

from compas.colors import Color
from compas.geometry import Surface

from .descriptors.color import ColorAttribute
from .geometryobject import GeometryObject
from .sceneobject import SceneStateField


def _validate_resolution(value: object, name: str) -> int:
    """Validate the discretization interval count.

    Parameters
    ----------
    value
        The proposed interval count.
    name
        The label of the parameter direction.

    Returns
    -------
    int
        The validated count.

    Examples
    --------
    >>> _validate_resolution(8, "U")
    8

    """
    if not isinstance(value, Integral) or isinstance(value, bool):
        raise TypeError(f"Surface-object {name} resolution should be an integer.")
    value = int(value)
    if value < 1:
        raise ValueError(f"Surface-object {name} resolution should be at least 1.")
    return value


def _update_u_resolution(sceneobject: SurfaceObject, value: object) -> None:
    """Set the U resolution for the represented surface.

    Parameters
    ----------
    sceneobject
        The occurrence holding the discretization settings.
    value
        The proposed interval count.

    Examples
    --------
    >>> occurrence = SurfaceObject()
    >>> occurrence.update_editable_attribute("u_resolution", 24)
    >>> occurrence.u_resolution
    24

    """
    sceneobject.u_resolution = _validate_resolution(value, "U")


def _update_v_resolution(sceneobject: SurfaceObject, value: object) -> None:
    """Set the V resolution for the represented surface.

    Parameters
    ----------
    sceneobject
        The occurrence holding the discretization settings.
    value
        The proposed interval count.

    Examples
    --------
    >>> occurrence = SurfaceObject()
    >>> occurrence.update_editable_attribute("v_resolution", 24)
    >>> occurrence.v_resolution
    24

    """
    sceneobject.v_resolution = _validate_resolution(value, "V")


class SurfaceObject(GeometryObject):
    """Scene object for a parametric surface.

    Parameters
    ----------
    show_fill
        Whether to draw the shaded surface.
    show_boundary
        Whether to draw the geometric boundary.
    boundary_color
        Boundary color. None derives it from the current base color.
    boundary_width
        Boundary width in logical pixels.
    show_isocurves
        Whether to draw the parametric grid.
    isocurve_color
        Grid curve color. None derives it from the current base color.
    isocurve_width
        Grid curve width in logical pixels.
    u_resolution
        Number of discretization intervals in the first parameter direction.
    v_resolution
        Number of discretization intervals in the second parameter direction.
    kwargs
        The bound item and shared scene-object settings.

    Examples
    --------
    >>> SurfaceObject(show_isocurves=True).show_isocurves
    True

    """

    boundary_color = ColorAttribute(inherit="contrast_color")
    isocurve_color = ColorAttribute(inherit="contrast_color")

    __scene_state_namespace__ = "compas.scene.SurfaceObject"
    __scene_state_fields__ = (
        SceneStateField("show_fill", bool, default=True, required=False, editable=True),
        SceneStateField("show_boundary", bool, default=True, required=False, editable=True),
        SceneStateField("boundary_color", (Color, type(None)), default=None, required=False, editable=True),
        SceneStateField("boundary_width", (int, float), default=1.0, required=False, editable=True),
        SceneStateField("show_isocurves", bool, default=False, required=False, editable=True),
        SceneStateField("isocurve_color", (Color, type(None)), default=None, required=False, editable=True),
        SceneStateField("isocurve_width", (int, float), default=1.0, required=False, editable=True),
        SceneStateField("u_resolution", int, default=16, required=False, editable=True, update=_update_u_resolution),
        SceneStateField("v_resolution", int, default=16, required=False, editable=True, update=_update_v_resolution),
    )

    def __init__(
        self,
        *,
        show_fill: bool = True,
        show_boundary: bool = True,
        boundary_color: Union[Color, None] = None,
        boundary_width: float = 1.0,
        show_isocurves: bool = False,
        isocurve_color: Union[Color, None] = None,
        isocurve_width: float = 1.0,
        u_resolution: int = 16,
        v_resolution: int = 16,
        **kwargs: Any,
    ) -> None:
        """Configure the display of a surface occurrence.

        Parameters
        ----------
        show_fill
            Whether to draw the shaded surface.
        show_boundary
            Whether to draw the geometric boundary.
        boundary_color
            Boundary color. None derives it from the current base color.
        boundary_width
            Boundary width in logical pixels.
        show_isocurves
            Whether to draw the parametric grid.
        isocurve_color
            Grid curve color. None derives it from the current base color.
        isocurve_width
            Grid curve width in logical pixels.
        u_resolution
            Number of discretization intervals in the first parameter direction.
        v_resolution
            Number of discretization intervals in the second parameter direction.
        kwargs
            The bound item and shared scene-object settings.

        Examples
        --------
        >>> SurfaceObject(show_isocurves=True).show_isocurves
        True

        """
        super().__init__(**kwargs)
        self.show_fill = show_fill
        self.show_boundary = show_boundary
        self.boundary_color = boundary_color
        self.boundary_width = boundary_width
        self.show_isocurves = show_isocurves
        self.isocurve_color = isocurve_color
        self.isocurve_width = isocurve_width
        self.u_resolution = u_resolution
        self.v_resolution = v_resolution

    @property
    def surface(self) -> Surface:
        """The parametric surface represented by this scene object."""
        return cast(Surface, self.item)
