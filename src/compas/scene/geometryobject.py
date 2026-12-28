"""Common authored display channels for Core geometry occurrences."""

from functools import wraps
from inspect import Parameter
from inspect import signature
from math import isfinite
from typing import Any
from typing import Callable
from typing import ClassVar
from typing import TypeVar
from typing import Union
from typing import cast
from warnings import warn

from typing_extensions import Concatenate
from typing_extensions import ParamSpec

from compas.colors import Color
from compas.colors.color import ColorInput
from compas.data import Data
from compas.geometry import Geometry

from .descriptors.color import ColorAttribute
from .sceneobject import SceneObject
from .sceneobject import SceneStateField

_Setting = TypeVar("_Setting", int, float)
_Owner = TypeVar("_Owner", bound="GeometryObject")
_Parameters = ParamSpec("_Parameters")
_GEOMETRY_STATE_NAMESPACE = "compas.scene.GeometryObject"


class _LegacyDisplayChannel(property):
    """Alias an old geometry channel to one or more current fields.

    The current fields own the saved values. A read of an old visibility switch
    reports whether any of its current channels are visible. A write applies
    the same value to every corresponding channel.

    """

    def __init__(self, *fields: str) -> None:
        self.fields = fields
        super().__init__(self._get, self._set, doc=f"Deprecated alias for {' and '.join(fields)}.")

    def __set_name__(self, owner: type, name: str) -> None:
        self.name = name

    def _warn(self, stacklevel: int = 3) -> None:
        warn(f"{self.name} is deprecated. Use {' and '.join(self.fields)} instead.", DeprecationWarning, stacklevel=stacklevel)

    def _get(self, owner: "GeometryObject") -> Any:
        self._warn()
        field = self.fields[0]
        value = getattr(owner, field)
        if isinstance(value, bool):
            return any(getattr(owner, name) for name in self.fields)
        return value if value is not None else owner.automatic_color(field) or owner.color

    def _set(self, owner: "GeometryObject", value: Any) -> None:
        self._warn()
        for field in self.fields:
            setattr(owner, field, value)


def _accept_legacy_display_channels(
    init: Callable[Concatenate[_Owner, _Parameters], None],
) -> Callable[Concatenate[_Owner, _Parameters], None]:
    """Translate legacy keywords while preserving explicit current arguments.

    The original signature remains available for documentation and API
    inspection. The constructor still owns the defaults and validation.

    """
    # Inspect the signature at class definition time to keep it off the construction path.
    positional = tuple(name for name, param in signature(init).parameters.items() if param.kind in (Parameter.POSITIONAL_ONLY, Parameter.POSITIONAL_OR_KEYWORD))[1:]

    @wraps(init)
    def initialize(self: _Owner, /, *args: _Parameters.args, **kwargs: _Parameters.kwargs) -> None:
        settings: dict[str, Any] = {}
        for name in tuple(kwargs):
            alias = getattr(type(self), name, None)
            if isinstance(alias, _LegacyDisplayChannel):
                alias._warn()
                value = kwargs.pop(name)
                for field in alias.fields:
                    settings.setdefault(field, value)
        # A supplied current value wins, including an explicit None for automatic color.
        for name in positional[: len(args)]:
            settings.pop(name, None)
        for name, value in settings.items():
            kwargs.setdefault(name, value)
        init(self, *args, **kwargs)

    return initialize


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
    __scene_state_namespace__ = _GEOMETRY_STATE_NAMESPACE
    _uses_generic_display_channels: ClassVar[bool] = True
    _generic_state_fields: tuple[SceneStateField[Any], ...] = (
        SceneStateField("show_points", bool, default=False, required=False, editable=True),
        SceneStateField("show_lines", bool, default=True, required=False, editable=True),
        SceneStateField("show_surfaces", bool, default=True, required=False, editable=True),
        SceneStateField("pointcolor", (Color, type(None)), default=None, required=False, editable=True),
        SceneStateField("linecolor", (Color, type(None)), default=None, required=False, editable=True),
        SceneStateField("surfacecolor", (Color, type(None)), default=None, required=False, editable=True),
        SceneStateField("pointsize", (int, float), default=1.0, required=False, editable=True),
        SceneStateField("linewidth", (int, float), default=1.0, required=False, editable=True),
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
        # Generic defaults belong only to independent channels. Assigning them
        # through an alias would write to fields owned by the subclass.
        if not isinstance(type(self).pointcolor, _LegacyDisplayChannel):
            self.pointcolor = pointcolor or self.color
        if not isinstance(type(self).linecolor, _LegacyDisplayChannel):
            self.linecolor = linecolor or self.color
        if not isinstance(type(self).surfacecolor, _LegacyDisplayChannel):
            self.surfacecolor = surfacecolor or self.color
        if not isinstance(getattr(type(self), "pointsize", None), _LegacyDisplayChannel):
            self.pointsize = pointsize
        if not isinstance(getattr(type(self), "linewidth", None), _LegacyDisplayChannel):
            self.linewidth = linewidth
        if not isinstance(getattr(type(self), "show_points", None), _LegacyDisplayChannel):
            self.show_points = show_points
        if not isinstance(getattr(type(self), "show_lines", None), _LegacyDisplayChannel):
            self.show_lines = show_lines
        if not isinstance(getattr(type(self), "show_surfaces", None), _LegacyDisplayChannel):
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
            # A subclass can declare its own field for the same attribute.
            # Keep one saved value for that attribute and inherit the rest.
            attributes = {field.attribute for declarations in fields.values() for field in declarations}
            generic = tuple(field for field in cls._generic_state_fields if field.attribute not in attributes)
            if generic:
                fields[_GEOMETRY_STATE_NAMESPACE] = (*fields.get(_GEOMETRY_STATE_NAMESPACE, ()), *generic)
        return fields
