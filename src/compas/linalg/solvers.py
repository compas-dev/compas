"""Deprecated import path for linear solvers. Use `compas.linalg.matrices`."""

from typing import TYPE_CHECKING

from . import matrices
from ._matrix_compat import _deprecated_matrix_member

if TYPE_CHECKING:
    from .matrices import solve_with_known
    from .matrices import spsolve_with_known

__all__ = ["solve_with_known", "spsolve_with_known"]


def __getattr__(name: str) -> object:
    """Resolve a deprecated solver import."""
    if name not in __all__:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    return _deprecated_matrix_member(__name__, name, matrices)


def __dir__() -> list[str]:
    """Include the deprecated names in module introspection."""
    return sorted({*globals(), *__all__})
