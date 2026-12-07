from typing import TYPE_CHECKING
from typing import Any

from typing_extensions import Self

from ._element import _BrepElement

if TYPE_CHECKING:
    from compas.geometry import Point


class BrepVertex(_BrepElement):
    """Interface for a topological vertex of a boundary representation."""

    # ==========================================================================
    # Properties
    # ==========================================================================

    @property
    def point(self) -> "Point":
        """The geometric point of the vertex."""
        raise NotImplementedError

    @property
    def native_vertex(self) -> Any:
        """The backend-specific vertex object."""
        raise NotImplementedError

    # ==========================================================================
    # Constructors
    # ==========================================================================

    @classmethod
    def from_point(cls, point: "Point") -> Self:
        """Construct a Brep vertex from a point.

        Parameters
        ----------
        point
            The geometric point.

        Returns
        -------
        Self
            The constructed vertex.

        """
        raise NotImplementedError
