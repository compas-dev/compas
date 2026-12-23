"""Common authored display channels for Core geometry occurrences."""

from math import isfinite
from typing import Any
from typing import ClassVar
from typing import TypeVar
from typing import Union
from typing import cast
from warnings import warn

from compas.colors import Color
from compas.colors.color import ColorInput
from compas.data import Data
from compas.geometry import Geometry

from .descriptors.color import ColorAttribute
from .sceneobject import SceneObject
from .sceneobject import SceneStateField

_Setting = TypeVar("_Setting", int, float)


def _resolve_renamed_setting(old: str, value: Union[_Setting, None], new: str, replacement: Union[_Setting, None], default: _Setting) -> _Setting:
    if value is not None:
        warn(f"{old} is deprecated. Use {new} instead.", DeprecationWarning, stacklevel=3)
    if replacement is not None:
        return replacement
    return value if value is not None else default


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
    """Bind geometry to a scene occurrence with the common display settings.

    Examples
    --------
    >>> from compas.geometry import Bezier
    >>> curve = Bezier([[0, 0, 0], [1, 1, 0]])
    >>> GeometryObject(item=curve).geometry is curve
    True

    """

    pointcolor = ColorAttribute()
    linecolor = ColorAttribute()
    surfacecolor = ColorAttribute()

    _uses_generic_display_channels: ClassVar[bool] = True
    _generic_state_fields: tuple[SceneStateField[Any], ...] = (
        SceneStateField("show_points", bool, default=False, required=False),
        SceneStateField("show_lines", bool, default=True, required=False),
        SceneStateField("show_surfaces", bool, default=True, required=False),
        SceneStateField("pointcolor", (Color, type(None)), default=None, required=False),
        SceneStateField("linecolor", (Color, type(None)), default=None, required=False),
        SceneStateField("surfacecolor", (Color, type(None)), default=None, required=False),
        SceneStateField("pointsize", (int, float), default=1.0, required=False),
        SceneStateField("linewidth", (int, float), default=1.0, required=False),
    )

    def __init__(
        self,
        pointcolor: Union[ColorInput, Data] = None,
        linecolor: ColorInput = None,
        surfacecolor: ColorInput = None,
        pointsize: float = 1.0,
        linewidth: float = 1.0,
        show_points: bool = False,
        show_lines: bool = True,
        show_surfaces: bool = True,
        *,
        item: Union[Data, None] = None,
        **kwargs: Any,
    ) -> None:
        """Set generic point, line, and surface display channels.

        Parameters
        ----------
        pointcolor, linecolor, surfacecolor
            Channel colors. Omitted colors use the base color.
        pointsize, linewidth
            Point marker size and line width in logical pixels.
        show_points, show_lines, show_surfaces
            Visibility of the generic display channels.
        item
            The represented geometry. Also accepted as the first positional argument if it is a non-color `Data` object.
        **kwargs
            Shared scene-object settings.

        """
        if isinstance(pointcolor, Data) and not isinstance(pointcolor, Color):
            if item is not None:
                raise TypeError("GeometryObject received two items.")
            item, pointcolor = pointcolor, None
        super().__init__(item=item, **kwargs)
        self.pointcolor = pointcolor or self.color
        self.linecolor = linecolor or self.color
        self.surfacecolor = surfacecolor or self.color
        self.pointsize = pointsize
        self.linewidth = linewidth
        self.show_points = show_points
        self.show_lines = show_lines
        self.show_surfaces = show_surfaces

    @property
    def geometry(self) -> Geometry:
        """Return the bound geometry in item coordinates.

        Returns
        -------
        Geometry
            The represented geometry.

        Examples
        --------
        >>> from compas.geometry import Bezier
        >>> occurrence = GeometryObject(item=Bezier([[0, 0, 0], [1, 1, 0]]))
        >>> type(occurrence.geometry).__name__
        'Bezier'

        """
        return cast(Geometry, self.item)

    @classmethod
    def scene_state_fields(cls) -> dict[str, tuple[SceneStateField[Any], ...]]:
        """Return the durable display fields for the represented geometry.

        Returns
        -------
        dict[str, tuple[SceneStateField, ...]]
            The declared component fields and any inherited generic channels.

        """
        fields = super().scene_state_fields()
        if cls._uses_generic_display_channels:
            attributes = {field.attribute for declarations in fields.values() for field in declarations}
            generic = tuple(field for field in cls._generic_state_fields if field.attribute not in attributes)
            if generic:
                namespace = "compas.scene.GeometryObject"
                fields[namespace] = (*fields.get(namespace, ()), *generic)
        return fields
