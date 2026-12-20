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
    >>> occurrence.update_editable_attribute("uresolution", 24)
    >>> occurrence.uresolution
    24

    """
    sceneobject.uresolution = _validate_resolution(value, "U")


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
    >>> occurrence.update_editable_attribute("vresolution", 24)
    >>> occurrence.vresolution
    24

    """
    sceneobject.vresolution = _validate_resolution(value, "V")


class SurfaceObject(GeometryObject):
    """Scene object for a parametric surface.

    Parameters
    ----------
    show_fill
        Whether to draw the shaded surface.
    show_boundary
        Whether to draw the geometric boundary.
    boundarycolor
        Boundary color. None derives it from the current base color.
    boundarywidth
        Boundary width in logical pixels.
    show_isocurves
        Whether to draw the parametric grid.
    isocurvecolor
        Grid curve color. None derives it from the current base color.
    isocurvewidth
        Grid curve width in logical pixels.
    uresolution
        Number of discretization intervals in the first parameter direction.
    vresolution
        Number of discretization intervals in the second parameter direction.
    kwargs
        The bound item and shared scene-object settings.

    Examples
    --------
    >>> SurfaceObject(show_isocurves=True).show_isocurves
    True

    """

    boundarycolor = ColorAttribute(inherit="contrastcolor")
    isocurvecolor = ColorAttribute(inherit="contrastcolor")

    __scene_state_namespace__ = "compas.scene.SurfaceObject"
    __scene_state_fields__ = (
        SceneStateField("show_fill", bool, default=True, required=False, editable=True),
        SceneStateField("show_boundary", bool, default=True, required=False, editable=True),
        SceneStateField("boundarycolor", (Color, type(None)), default=None, required=False, editable=True),
        SceneStateField("boundarywidth", (int, float), default=1.0, required=False, editable=True),
        SceneStateField("show_isocurves", bool, default=False, required=False, editable=True),
        SceneStateField("isocurvecolor", (Color, type(None)), default=None, required=False, editable=True),
        SceneStateField("isocurvewidth", (int, float), default=1.0, required=False, editable=True),
        SceneStateField("uresolution", int, default=16, required=False, editable=True, update=_update_u_resolution),
        SceneStateField("vresolution", int, default=16, required=False, editable=True, update=_update_v_resolution),
    )

    def __init__(
        self,
        *,
        show_fill: bool = True,
        show_boundary: bool = True,
        boundarycolor: Union[Color, None] = None,
        boundarywidth: float = 1.0,
        show_isocurves: bool = False,
        isocurvecolor: Union[Color, None] = None,
        isocurvewidth: float = 1.0,
        uresolution: int = 16,
        vresolution: int = 16,
        **kwargs: Any,
    ) -> None:
        """Configure the display of a surface occurrence.

        Parameters
        ----------
        show_fill
            Whether to draw the shaded surface.
        show_boundary
            Whether to draw the geometric boundary.
        boundarycolor
            Boundary color. None derives it from the current base color.
        boundarywidth
            Boundary width in logical pixels.
        show_isocurves
            Whether to draw the parametric grid.
        isocurvecolor
            Grid curve color. None derives it from the current base color.
        isocurvewidth
            Grid curve width in logical pixels.
        uresolution
            Number of discretization intervals in the first parameter direction.
        vresolution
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
        self.boundarycolor = boundarycolor
        self.boundarywidth = boundarywidth
        self.show_isocurves = show_isocurves
        self.isocurvecolor = isocurvecolor
        self.isocurvewidth = isocurvewidth
        self.uresolution = uresolution
        self.vresolution = vresolution

    @property
    def surface(self) -> Surface:
        """The parametric surface represented by this scene object."""
        return cast(Surface, self.item)
