"""Deprecated import path for decompositions. Use `compas.linalg.matrices`."""

from typing import TYPE_CHECKING

from . import matrices
from ._matrix_compat import _deprecated_matrix_member

if TYPE_CHECKING:
    from .matrices import chofactor
    from .matrices import dof
    from .matrices import lufactorized
    from .matrices import nonpivots
    from .matrices import normalizerow
    from .matrices import normrow
    from .matrices import nullspace
    from .matrices import pivots
    from .matrices import rank
    from .matrices import rot90
    from .matrices import rref
    from .matrices import uvw_lengths

__all__ = ["chofactor", "dof", "lufactorized", "nonpivots", "normalizerow", "normrow", "nullspace", "pivots", "rank", "rot90", "rref", "uvw_lengths"]


def __getattr__(name: str) -> object:
    """Resolve a deprecated decomposition import."""
    if name not in __all__:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    return _deprecated_matrix_member(__name__, name, matrices)


def __dir__() -> list[str]:
    """Include the deprecated names in module introspection."""
    return sorted({*globals(), *__all__})
