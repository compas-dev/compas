"""Scene display settings for a Core polygonal surface."""

from typing import cast

from compas.geometry import Geometry
from compas.geometry import PolygonalSurface

from ._indexed_surfaceobject import _INDEXED_SURFACE_STATE_FIELDS
from ._indexed_surfaceobject import _IndexedSurfaceObject


class _PolygonalBoundaryObject(_IndexedSurfaceObject):
    """Resolve visibility against an indexed polygonal boundary.

    Examples
    --------
    >>> from compas.geometry import Box
    >>> PolygonalSurfaceObject(item=Box(1).to_polygonal_surface()).selected_faces()
    [0, 1, 2, 3, 4, 5]

    """

    @property
    def geometry(self) -> Geometry:
        """Return the represented geometry in item coordinates."""
        return cast(Geometry, self.item)

    @property
    def surface(self) -> PolygonalSurface:
        """Return the indexed boundary that supplies the occurrence's topology.

        Returns
        -------
        PolygonalSurface
            The concrete occurrence's polygonal surface.

        Examples
        --------
        >>> from compas.geometry import Box
        >>> surface = Box(1).to_polygonal_surface()
        >>> PolygonalSurfaceObject(item=surface).surface is surface
        True

        """
        raise NotImplementedError

    def selected_vertices(self) -> list[int]:
        """Return the valid selected vertex indices in drawing order.

        Returns
        -------
        list[int]
            The requested indices, or all vertex indices for an empty selection.

        Examples
        --------
        >>> surface = PolygonalSurface([[0, 0, 0], [1, 0, 0], [0, 1, 0]], [[0, 1, 2]])
        >>> PolygonalSurfaceObject(item=surface, vertexkeys=[2, -1]).selected_vertices()
        [2]

        """
        indices = range(len(self.surface.vertices))
        return [key for key in self.vertexkeys if key in indices] if self.vertexkeys else list(indices)

    def selected_edges(self) -> list[tuple[int, int]]:
        """Return the valid selected edges in drawing order.

        Returns
        -------
        list[tuple[int, int]]
            The requested source edges, or all source edges for an empty selection.

        Examples
        --------
        >>> surface = PolygonalSurface([[0, 0, 0], [1, 0, 0], [0, 1, 0]], [[0, 1, 2]])
        >>> PolygonalSurfaceObject(item=surface, edgekeys=[(1, 0), (2, 3)]).selected_edges()
        [(1, 0)]

        """
        edges = self.surface.edges
        if not self.edgekeys:
            return edges
        valid = {(min(u, v), max(u, v)) for u, v in edges}
        return [(u, v) for u, v in self.edgekeys if (min(u, v), max(u, v)) in valid]

    def selected_faces(self) -> list[int]:
        """Return the valid selected face indices in drawing order.

        Returns
        -------
        list[int]
            The requested indices, or all face indices for an empty selection.

        Examples
        --------
        >>> surface = PolygonalSurface([[0, 0, 0], [1, 0, 0], [0, 1, 0]], [[0, 1, 2]])
        >>> PolygonalSurfaceObject(item=surface).selected_faces()
        [0]

        """
        indices = range(len(self.surface.faces))
        return [key for key in self.facekeys if key in indices] if self.facekeys else list(indices)


class PolygonalSurfaceObject(_PolygonalBoundaryObject):
    """Represent an indexed polygonal surface with independent display channels.

    Parameters
    ----------
    show_vertices, show_edges, show_faces
        Whether to draw each configured component set.
    vertexcolor, edgecolor, facecolor
        The default colors or per-component overrides for the three channels.
    vertexsize, edgewidth
        Vertex marker size and edge width in logical pixels.
    use_vertexcolors
        Whether to use vertex colors in the fill.
    vertexkeys, edgekeys, facekeys
        The selected component indices. An empty sequence selects all components of that kind.
    kwargs
        Shared scene-object settings, including color and visibility.

    Examples
    --------
    >>> from compas.geometry import Box
    >>> from compas.scene import Scene
    >>> surface = Box(1).to_polygonal_surface()
    >>> occurrence = Scene().add(surface, show_edges=True, edgekeys=[(0, 1)])
    >>> occurrence.surface is surface
    True
    >>> occurrence.selected_edges()
    [(0, 1)]

    """

    __scene_state_namespace__ = "compas.scene.PolygonalSurfaceObject"
    __scene_state_fields__ = _INDEXED_SURFACE_STATE_FIELDS

    @property
    def surface(self) -> PolygonalSurface:
        """Return the original indexed surface bound to the occurrence.

        Returns
        -------
        PolygonalSurface
            The bound surface in item coordinates.

        Examples
        --------
        >>> surface = PolygonalSurface([[0, 0, 0], [1, 0, 0], [0, 1, 0]], [[0, 1, 2]])
        >>> PolygonalSurfaceObject(item=surface).surface is surface
        True

        """
        surface = self.item
        if not isinstance(surface, PolygonalSurface):
            raise TypeError(f"PolygonalSurfaceObject {self.name!r} requires a PolygonalSurface binding.")
        return surface
