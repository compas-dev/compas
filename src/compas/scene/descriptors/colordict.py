from collections.abc import Mapping
from typing import Any
from typing import Union
from typing import overload

from typing_extensions import Self

from compas.colors.color import ColorInput
from compas.colors.colordict import ColorDict


class ColorDictAttribute:
    """Store per-component overrides with an optional inherited default.

    Parameters
    ----------
    default
        The default color of a standalone dictionary.
    inherit
        An owner attribute supplying the fallback when the dictionary has
        no authored default.

    Examples
    --------
    >>> from compas.colors import Color
    >>> class Owner:
    ...     color = Color.red()
    ...     colors = ColorDictAttribute(inherit="color")
    >>> Owner().colors.default.hex
    '#ff0000'

    """

    def __init__(self, default: ColorInput = None, *, inherit: Union[str, None] = None) -> None:
        """Configure the descriptor's fallback behavior."""
        super().__init__()
        self.default = default
        self.inherit = inherit

    def __set_name__(self, owner: type[object], name: str) -> None:
        """Record the public and private attribute names.

        Parameters
        ----------
        owner
            The class owning the attribute.
        name
            The name of the attribute.

        """
        self.name = name
        self.private_name = "_" + name

    @overload
    def __get__(self, obj: None, otype: type[object]) -> Self: ...

    @overload
    def __get__(self, obj: object, otype: Union[type[object], None] = None) -> ColorDict: ...

    def __get__(self, obj: Union[object, None], otype: Union[type[object], None] = None) -> Union[Self, ColorDict]:
        """Get the stored color dictionary, creating it when necessary.

        Parameters
        ----------
        obj
            The instance owning the descriptor.
        otype
            The type owning the descriptor.

        Returns
        -------
        ColorDictAttribute
            The descriptor itself when accessed on the owner class.
        ColorDict
            The color dictionary stored by the descriptor.

        """
        if obj is None:
            return self

        if not hasattr(obj, self.private_name):
            setattr(obj, self.private_name, None)

        colordict = getattr(obj, self.private_name)

        if colordict is None:
            colordict = ColorDict(default=self.default)
            setattr(obj, self.private_name, colordict)

        if self.inherit is not None:
            colordict.fallback = getattr(obj, self.inherit)
        return colordict

    def __set__(
        self,
        obj: object,
        value: Union[Mapping[Any, ColorInput], ColorDict, ColorInput],
    ) -> None:
        """Set a new value for the descriptor.

        Parameters
        ----------
        obj
            The owner of the descriptor.
        value
            A color mapping, color dictionary, or default color. `None` leaves
            the current value unchanged. An empty mapping clears stored items.

        """
        if value is None:
            return

        colordict = getattr(obj, self.name)

        if isinstance(value, ColorDict):
            if value is not colordict:
                colordict.clear()
                colordict.default = value.default_override
                colordict.update(value)

        elif isinstance(value, Mapping):
            colordict.clear()
            colordict.update(value)

        else:
            colordict.clear()
            colordict.default = value
