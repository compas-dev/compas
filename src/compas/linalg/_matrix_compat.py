"""Support deprecated matrix imports without warning on the canonical paths."""

from types import ModuleType
from typing import Union
from warnings import warn


def _deprecated_matrix_member(module: str, name: str, source: ModuleType, *, replacement: Union[str, None] = None) -> object:
    replacement = replacement or name
    warn(f"{module}.{name} is deprecated. Use {source.__name__}.{replacement} instead.", DeprecationWarning, stacklevel=3)
    return getattr(source, replacement)
