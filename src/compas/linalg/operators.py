"""Deprecated import path for matrix assembly. Use `compas.linalg.matrices`."""

from typing import TYPE_CHECKING

from . import matrices
from ._matrix_compat import _deprecated_matrix_member

if TYPE_CHECKING:
    from .matrices import MatrixLike as MatrixResult
    from .matrices import SparseFormat
    from .matrices import adjacency_matrix
    from .matrices import connectivity_matrix
    from .matrices import degree_matrix
    from .matrices import equilibrium_matrix
    from .matrices import face_matrix
    from .matrices import laplacian_matrix
    from .matrices import mass_matrix
    from .matrices import stiffness_matrix

__all__ = [
    "MatrixResult",
    "SparseFormat",
    "adjacency_matrix",
    "connectivity_matrix",
    "degree_matrix",
    "equilibrium_matrix",
    "face_matrix",
    "laplacian_matrix",
    "mass_matrix",
    "stiffness_matrix",
]


def __getattr__(name: str) -> object:
    """Resolve a deprecated matrix assembly import."""
    if name not in __all__:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    return _deprecated_matrix_member(__name__, name, matrices, replacement="MatrixLike" if name == "MatrixResult" else None)


def __dir__() -> list[str]:
    """Include the deprecated names in module introspection."""
    return sorted({*globals(), *__all__})
