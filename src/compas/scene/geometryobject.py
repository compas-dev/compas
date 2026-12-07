"""Common authored display channels for Core geometry occurrences."""

from math import isfinite
from typing import Any
from typing import Union
from typing import cast

from compas.colors import Color
from compas.geometry import Geometry

from .descriptors.color import ColorAttribute
from .sceneobject import SceneObject
from .sceneobject import SceneStateField


def _reference_display_size(value: float) -> float:
    """Validate the length used to display finite reference geometry.

    Parameters
    ----------
    value
        The display size in scene units.

    Returns
    -------
    float
        The finite, nonnegative size.

    Examples
    --------
    >>> _reference_display_size(0)
    0.0

    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError("Size should be a number.")
    if not isfinite(value) or value < 0:
        raise ValueError("Size should be a finite, nonnegative number.")
    return float(value)


class GeometryObject(SceneObject):
    """Base class for scene objects for geometry objects."""

    pointcolor = ColorAttribute()
    linecolor = ColorAttribute()
    surfacecolor = ColorAttribute()
    __scene_state_namespace__ = "compas.scene.GeometryObject"
    __scene_state_fields__ = (
        SceneStateField("show_points", bool, default=False, required=False, editable=True),
        SceneStateField("show_lines", bool, default=True, required=False, editable=True),
        SceneStateField("show_surfaces", bool, default=True, required=False, editable=True),
        SceneStateField("pointcolor", (Color, type(None)), default=None, required=False, editable=True),
        SceneStateField("linecolor", (Color, type(None)), default=None, required=False, editable=True),
        SceneStateField("surfacecolor", (Color, type(None)), default=None, required=False, editable=True),
        SceneStateField("linewidth", (int, float), default=1.0, required=False, editable=True),
        SceneStateField("pointsize", (int, float), default=1.0, required=False, editable=True),
    )

    # ==========================================================================
    # Dunder methods
    # ==========================================================================

    def __init__(
        self,
        pointcolor: Union[Color, None] = None,
        linecolor: Union[Color, None] = None,
        surfacecolor: Union[Color, None] = None,
        pointsize: float = 1.0,
        linewidth: float = 1.0,
        show_points: bool = False,
        show_lines: bool = True,
        show_surfaces: bool = True,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self.pointcolor = pointcolor or self.color
        self.linecolor = linecolor or self.color
        self.surfacecolor = surfacecolor or self.color
        self.pointsize = pointsize
        self.linewidth = linewidth
        self.show_points = show_points
        self.show_lines = show_lines
        self.show_surfaces = show_surfaces

    # ==========================================================================
    # Properties
    # ==========================================================================

    @property
    def geometry(self) -> Geometry:
        """The geometry represented by this scene object."""
        return cast(Geometry, self.item)
