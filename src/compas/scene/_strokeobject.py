"""Shared authored stroke settings for standalone lines and curves."""

from typing import Any
from typing import Union

from typing_extensions import Self

from compas.colors import Color

from .descriptors.color import ColorAttribute
from .sceneobject import SceneObject
from .sceneobject import SceneStateField


class _StrokeObject(SceneObject):
    """Store the optional stroke override of a line or curve occurrence.

    Parameters
    ----------
    stroke_color
        Exact stroke color, or None to derive it from the base color.
    kwargs
        The shared scene-object settings.

    Examples
    --------
    >>> from compas.scene import LineObject
    >>> line = LineObject(color=Color.black())
    >>> line.automatic_color("stroke_color") == Color(0.25, 0.25, 0.25)
    True

    """

    __scene_state_namespace__ = "compas.scene.StrokeObject"
    __scene_state_fields__ = (SceneStateField("stroke_color", (Color, type(None)), default=None, required=False, editable=True),)

    stroke_color = ColorAttribute(inherit="contrast_color")

    @classmethod
    def __from_data__(cls, data: dict[str, Any]) -> Self:
        """Preserve the exact stroke color of occurrences saved before stroke overrides.

        Parameters
        ----------
        data
            The durable scene-object payload.

        Returns
        -------
        Self
            The restored stroke occurrence.

        Examples
        --------
        >>> from compas.scene import LineObject
        >>> data = LineObject(color=Color.red()).__data__
        >>> del data["extensions"]["compas.scene.StrokeObject"]
        >>> LineObject.__from_data__(data).stroke_color == Color.red()
        True

        """
        extensions = data.get("extensions")
        namespace = _StrokeObject.__scene_state_namespace__
        if isinstance(extensions, dict) and namespace not in extensions and "color" in data:
            data = {**data, "extensions": {**extensions, namespace: {"stroke_color": data["color"]}}}
        return super().__from_data__(data)

    def __init__(self, *, stroke_color: Union[Color, None] = None, **kwargs: Any) -> None:
        """Initialize the base settings and the optional stroke override.

        Parameters
        ----------
        stroke_color
            The authored stroke color or None for automatic color.
        kwargs
            Shared scene-object settings.

        Examples
        --------
        >>> from compas.scene import LineObject
        >>> LineObject(stroke_color=Color.blue()).stroke_color == Color.blue()
        True

        """
        super().__init__(**kwargs)
        self.stroke_color = stroke_color
