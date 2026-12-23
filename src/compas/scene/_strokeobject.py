"""Shared authored line settings for standalone lines and curves."""

from typing import Any
from typing import Union
from typing import cast

from typing_extensions import Self

from compas.colors import Color
from compas.geometry import Geometry

from .descriptors.color import ColorAttribute
from .sceneobject import SceneObject
from .sceneobject import SceneStateField


class _StrokeObject(SceneObject):
    """Store the optional line color override of a line or curve occurrence.

    Parameters
    ----------
    linecolor
        Exact line color, or None to derive it from the base color.
    kwargs
        The shared scene-object settings.

    Examples
    --------
    >>> from compas.scene import LineObject
    >>> line = LineObject(color=Color.black())
    >>> line.automatic_color("linecolor") == Color(0.25, 0.25, 0.25)
    True

    """

    __scene_state_namespace__ = "compas.scene.StrokeObject"
    __scene_state_fields__ = (SceneStateField("linecolor", (Color, type(None)), default=None, required=False, editable=True),)

    linecolor = ColorAttribute(inherit="contrastcolor")

    @classmethod
    def __from_data__(cls, data: dict[str, Any]) -> Self:
        """Preserve the exact line color of occurrences saved before line color overrides.

        Parameters
        ----------
        data
            The durable scene-object payload.

        Returns
        -------
        Self
            The restored scene object.

        Examples
        --------
        >>> from compas.scene import LineObject
        >>> data = LineObject(color=Color.red()).__data__
        >>> del data["extensions"]["compas.scene.StrokeObject"]
        >>> LineObject.__from_data__(data).linecolor == Color.red()
        True

        """
        extensions = data.get("extensions")
        namespace = _StrokeObject.__scene_state_namespace__
        if isinstance(extensions, dict) and namespace not in extensions and "color" in data:
            data = {**data, "extensions": {**extensions, namespace: {"linecolor": data["color"]}}}
        return super().__from_data__(data)

    def __init__(self, *, linecolor: Union[Color, None] = None, **kwargs: Any) -> None:
        """Initialize the base settings and the optional line color override.

        Parameters
        ----------
        linecolor
            The authored line color or None for automatic color.
        kwargs
            Shared scene-object settings.

        Examples
        --------
        >>> from compas.scene import LineObject
        >>> LineObject(linecolor=Color.blue()).linecolor == Color.blue()
        True

        """
        super().__init__(**kwargs)
        self.linecolor = linecolor

    @property
    def geometry(self) -> Geometry:
        """Return the represented line or curve in item coordinates."""
        return cast(Geometry, self.item)
