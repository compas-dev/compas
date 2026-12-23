"""Scene display settings for a polyhedron and its indexed boundary."""

from compas.geometry import PolygonalSurface
from compas.geometry import Polyhedron

from ._indexed_surfaceobject import _INDEXED_SURFACE_STATE_FIELDS
from .polygonalsurfaceobject import _PolygonalBoundaryObject


class PolyhedronObject(_PolygonalBoundaryObject):
    """Represent a polyhedron with independently configured boundary components.

    The occurrence keeps the polyhedron bound and styles its indexed boundary.

    Parameters
    ----------
    show_vertices, show_edges, show_faces
        Whether to draw the corresponding component sets.
    vertexcolor, edgecolor, facecolor
        Default colors or per-component overrides.
    vertexsize, edgewidth
        Vertex marker size and edge width in logical pixels.
    use_vertexcolors
        Whether to use vertex colors in the fill.
    vertexkeys, edgekeys, facekeys
        The selected indices in the original boundary. An empty set selects all.
    **kwargs
        Shared scene-object settings, including color and visibility.

    Examples
    --------
    >>> from compas.scene import Scene
    >>> polyhedron = Polyhedron.from_platonicsolid(6)
    >>> occurrence = Scene().add(polyhedron, show_edges=True)
    >>> occurrence.polyhedron is polyhedron
    True
    >>> len(occurrence.selected_edges())
    12

    """

    __scene_state_namespace__ = "compas.scene.PolyhedronObject"
    __scene_state_fields__ = _INDEXED_SURFACE_STATE_FIELDS

    @property
    def polyhedron(self) -> Polyhedron:
        """Return the solid bound to the occurrence.

        Returns
        -------
        Polyhedron
            The original solid in item coordinates.

        Examples
        --------
        >>> polyhedron = Polyhedron.from_platonicsolid(4)
        >>> PolyhedronObject(item=polyhedron).polyhedron is polyhedron
        True

        """
        item = self.item
        if not isinstance(item, Polyhedron):
            raise TypeError(f"PolyhedronObject {self.name!r} requires a Polyhedron binding.")
        return item

    @property
    def surface(self) -> PolygonalSurface:
        """Return the polyhedron's own boundary without converting the item.

        Returns
        -------
        PolygonalSurface
            The indexed boundary supplying display topology.

        Examples
        --------
        >>> polyhedron = Polyhedron.from_platonicsolid(4)
        >>> PolyhedronObject(item=polyhedron).surface is polyhedron.boundary
        True

        """
        return self.polyhedron.boundary
