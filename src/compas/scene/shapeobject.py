"""Scene settings for analytic shapes."""

from __future__ import annotations

from numbers import Integral
from typing import Any
from typing import Union
from typing import cast

from compas.colors import Color
from compas.geometry import Capsule
from compas.geometry import Cone
from compas.geometry import Cylinder
from compas.geometry import Shape
from compas.geometry import Sphere
from compas.geometry import Torus

from .descriptors.color import ColorAttribute
from .geometryobject import GeometryObject
from .sceneobject import SceneStateField

_SHAPE_DISPLAY_FIELDS = (
    SceneStateField("show_fill", bool, default=True, required=False, editable=True),
    SceneStateField("show_edges", bool, default=True, required=False, editable=True),
    SceneStateField("edge_color", (Color, type(None)), default=None, required=False, editable=True),
    SceneStateField("edge_width", (int, float), default=1.0, required=False, editable=True),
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
    >>> occurrence.update_editable_attribute("u_resolution", 24)
    >>> occurrence.u_resolution
    24

    """
    if not isinstance(sceneobject.item, (Cone, Cylinder, Sphere, Torus, Capsule)):
        raise ValueError("The represented shape does not use U resolution.")
    sceneobject.u_resolution = _validate_resolution(value, "U", 3)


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
    >>> occurrence.update_editable_attribute("v_resolution", 24)
    >>> occurrence.v_resolution
    24

    """
    if not isinstance(sceneobject.item, (Sphere, Torus, Capsule)):
        raise ValueError("The represented shape does not use V resolution.")
    minimum = 4 if isinstance(sceneobject.item, Capsule) else 3
    resolution = _validate_resolution(value, "V", minimum)
    if isinstance(sceneobject.item, Capsule) and resolution % 2:
        raise ValueError("Capsule V resolution should be even.")
    sceneobject.v_resolution = resolution


class ShapeObject(GeometryObject):
    """Scene object for an analytic shape.

    Parameters
    ----------
    show_fill
        Whether to draw the shaded exterior.
    show_edges
        Whether to draw the geometric edges.
    edge_color
        Color of geometric edges. Defaults to the base color.
    edge_width
        Width of geometric edges in logical pixels.
    u_resolution
        Number of discretization intervals in the first parameter direction.
    v_resolution
        Number of discretization intervals in the second parameter direction.
    kwargs
        The bound item and shared scene-object settings.

    Examples
    --------
    >>> ShapeObject(item=Sphere(1), u_resolution=24).u_resolution
    24

    """

    edge_color = ColorAttribute(inherit="contrast_color")

    __scene_state_namespace__ = "compas.scene.ShapeObject"
    __scene_state_fields__ = (
        *_SHAPE_DISPLAY_FIELDS,
        SceneStateField("u_resolution", int, default=16, required=False, editable=True, update=_update_u_resolution),
        SceneStateField("v_resolution", int, default=16, required=False, editable=True, update=_update_v_resolution),
    )

    def __init__(
        self,
        *,
        show_fill: bool = True,
        show_edges: bool = True,
        edge_color: Union[Color, None] = None,
        edge_width: float = 1.0,
        u_resolution: int = 16,
        v_resolution: int = 16,
        **kwargs: Any,
    ) -> None:
        """Configure the display of a shape occurrence.

        Parameters
        ----------
        show_fill
            Whether to draw the shaded exterior.
        show_edges
            Whether to draw the geometric edges.
        edge_color
            Color of geometric edges. Defaults to the base color.
        edge_width
            Width of geometric edges in logical pixels.
        u_resolution
            Number of discretization intervals in the first parameter direction.
        v_resolution
            Number of discretization intervals in the second parameter direction.
        kwargs
            The bound item and shared scene-object settings.

        Examples
        --------
        >>> ShapeObject(item=Sphere(1), u_resolution=24).u_resolution
        24

        """
        super().__init__(**kwargs)
        self.show_fill = show_fill
        self.show_edges = show_edges
        self.edge_color = edge_color
        self.edge_width = edge_width
        self.u_resolution = u_resolution
        self.v_resolution = v_resolution

    @property
    def shape(self) -> Shape:
        """The analytic shape represented by this scene object."""
        return cast(Shape, self.item)
