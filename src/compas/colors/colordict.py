"""Color mappings with an authored default and optional owner fallback."""

from collections.abc import Hashable
from collections.abc import Iterable
from collections.abc import Iterator
from collections.abc import MutableMapping
from typing import Union
from typing import cast

from typing_extensions import Self
from typing_extensions import TypeAlias

from compas.data import Data

from .color import Color
from .color import ColorError
from .color import ColorInput

ColorKey: TypeAlias = Hashable


def _restore_json_key(key: object) -> ColorKey:
    if isinstance(key, list):
        return tuple(_restore_json_key(item) for item in key)
    # Hashability is enforced by the dictionary operation itself.
    return cast(ColorKey, key)


class ColorDict(Data, MutableMapping[ColorKey, Color]):
    """Class representing a dictionary of colors.

    Parameters
    ----------
    default
        The authored default for absent keys. None uses the owner fallback or black.
    name
        The name of the color dictionary.

    """

    # --------------------------------------------------------------------------
    # Data
    # --------------------------------------------------------------------------

    @property
    def __data__(self) -> dict[str, object]:
        """Serialize authored colors, preserving an inherited default as None.

        Returns
        -------
        dict[str, object]
            The authored default and component entries.

        Examples
        --------
        >>> ColorDict().__data__["default"] is None
        True

        """
        return {
            "default": self.default_override,
            "items": list(self._dict.items()),
        }

    @classmethod
    def __from_data__(cls, data: dict[str, object]) -> Self:
        colordict = cls(cast(ColorInput, data["default"]))
        if "items" in data:
            items = cast(Iterable[tuple[object, ColorInput]], data["items"])
        else:
            # COMPAS 2 stored the colors as a mapping, with keys converted to strings by JSON.
            items = cast(dict[object, ColorInput], data["dict"]).items()
        for key, color in items:
            colordict[_restore_json_key(key)] = color
        return colordict

    # --------------------------------------------------------------------------
    # Dunder methods
    # --------------------------------------------------------------------------

    def __init__(self, default: ColorInput = None, name: Union[str, None] = None) -> None:
        """Initialize the authored default and an empty mapping.

        Parameters
        ----------
        default
            The authored default, or None for an inherited fallback.
        name
            The color dictionary name.

        Examples
        --------
        >>> ColorDict(Color.red()).default == Color.red()
        True

        """
        super().__init__(name=name)
        self._default: Union[Color, None] = None
        self.fallback: Union[Color, None] = None
        self.default = default
        self._dict: dict[ColorKey, Color] = {}

    def __getitem__(self, key: ColorKey) -> Color:
        """Return the authored component color or the resolved default.

        Parameters
        ----------
        key
            The component key.

        Returns
        -------
        Color
            The selected color.

        Examples
        --------
        >>> ColorDict(Color.red())[4] == Color.red()
        True

        """
        return self._dict[key] if key in self._dict else self.default

    def __setitem__(self, key: ColorKey, value: ColorInput) -> None:
        color = Color.coerce(value)
        if color is None:
            raise ColorError("A color dictionary value cannot be None.")
        self._dict[key] = color

    def __delitem__(self, key: ColorKey) -> None:
        del self._dict[key]

    def __iter__(self) -> Iterator[ColorKey]:
        return iter(self._dict)

    def __len__(self) -> int:
        return len(self._dict)

    def __contains__(self, key: object) -> bool:
        return key in self._dict

    # --------------------------------------------------------------------------
    # Properties
    # --------------------------------------------------------------------------

    @property
    def default(self) -> Color:
        """The fallback color for keys that are not present.

        Assigning `None` uses the current fallback supplied by the owner,
        or black for a standalone dictionary. The owner fallback is transient.

        Examples
        --------
        >>> colors = ColorDict()
        >>> colors.default == Color.black()
        True

        """
        return self._default or self.fallback or Color.black()

    @default.setter
    def default(self, default: ColorInput) -> None:
        self._default = Color.coerce(default)

    @property
    def default_override(self) -> Union[Color, None]:
        """Return the authored default, or None when the fallback is inherited.

        Returns
        -------
        Color | None
            The independently stored default color.

        Examples
        --------
        >>> ColorDict().default_override is None
        True

        """
        return self._default

    # --------------------------------------------------------------------------
    # Methods
    # --------------------------------------------------------------------------

    def clear(self) -> None:
        """Clear the previously stored items."""
        self._dict.clear()
