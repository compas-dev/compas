"""Scene display settings for a half-edge mesh."""

from collections.abc import Mapping
from collections.abc import Sequence
from dataclasses import replace
from typing import Any
from typing import Union
from typing import cast

from compas.colors import Color
from compas.colors.color import ColorInput
from compas.datastructures import Mesh

from ._indexed_surfaceobject import _INDEXED_SURFACE_STATE_FIELDS
from ._indexed_surfaceobject import _IndexedSurfaceObject
from .sceneobject import SceneStateField


class MeshObject(_IndexedSurfaceObject):
    """Represent a Mesh with independently configurable vertex, edge, and face sets.

    Parameters
    ----------
    show_vertices, show_edges, show_faces
        Whether to draw each configured component set. All three default to visible.
    vertexcolor, edgecolor, facecolor
        The default colors or per-component overrides for the three channels.
    vertexsize, edgewidth
        Vertex marker size and edge width in logical pixels.
    hide_coplanaredges
        Whether a renderer should suppress coplanar edges.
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
    >>> mesh = Box(1).to_polygonal_surface().to_mesh()
    >>> occurrence = Scene().add(mesh, show_edges=True)
    >>> occurrence.mesh is mesh and len(occurrence.selected_edges()) == 12
    True

    """

    __scene_state_namespace__ = "compas.scene.MeshObject"
    __scene_state_fields__ = (
        *(replace(field, default=False) if field.name in {"show_edges", "show_vertices"} else field for field in _INDEXED_SURFACE_STATE_FIELDS),
        SceneStateField("hide_coplanaredges", bool, default=False, required=False),
    )

    def __init__(
        self,
        show_vertices: bool = True,
        show_edges: bool = True,
        show_faces: bool = True,
        vertexcolor: Union[Mapping[Any, ColorInput], Color, None] = None,
        edgecolor: Union[Mapping[Any, ColorInput], Color, None] = None,
        facecolor: Union[Mapping[Any, ColorInput], Color, None] = None,
        vertexsize: float = 5.0,
        edgewidth: float = 2.0,
        hide_coplanaredges: bool = False,
        use_vertexcolors: bool = False,
        *,
        vertexkeys: Sequence[int] = (),
        edgekeys: Sequence[tuple[int, int]] = (),
        facekeys: Sequence[int] = (),
        **kwargs: Any,
    ) -> None:
        """Configure the mesh display without changing its topology.

        Parameters
        ----------
        show_vertices, show_edges, show_faces
            Whether to draw each configured component set.
        vertexcolor, edgecolor, facecolor
            The default colors or per-component overrides for the three channels.
        vertexsize, edgewidth
            Vertex marker size and edge width in logical pixels. They default to five and two pixels, respectively.
        hide_coplanaredges
            Whether a renderer should suppress coplanar edges.
        use_vertexcolors
            Whether to use vertex colors in the fill.
        vertexkeys, edgekeys, facekeys
            The selected component indices. An empty sequence selects all components of that kind.
        kwargs
            Shared scene-object settings, including color and visibility.

        Examples
        --------
        >>> occurrence = MeshObject(show_edges=True, edgekeys=[(0, 1)])
        >>> occurrence.edgekeys
        [(0, 1)]

        """
        super().__init__(
            show_vertices=show_vertices,
            show_edges=show_edges,
            show_faces=show_faces,
            vertexcolor=vertexcolor,
            edgecolor=edgecolor,
            facecolor=facecolor,
            vertexsize=vertexsize,
            edgewidth=edgewidth,
            use_vertexcolors=use_vertexcolors,
            vertexkeys=vertexkeys,
            edgekeys=edgekeys,
            facekeys=facekeys,
            **kwargs,
        )
        self.hide_coplanaredges = hide_coplanaredges

    @property
    def mesh(self) -> Mesh:
        """The mesh represented by this scene object.

        Setting the mesh clears the local transformation.

        Returns
        -------
        Mesh
            The bound mesh in item coordinates.

        Examples
        --------
        >>> mesh = Mesh.from_vertices_and_faces([[0, 0, 0], [1, 0, 0], [0, 1, 0]], [[0, 1, 2]])
        >>> MeshObject(item=mesh).mesh is mesh
        True

        """
        return cast(Mesh, self.item)

    @mesh.setter
    def mesh(self, mesh: Mesh) -> None:
        """Replace the bound mesh and reset its local transformation.

        Parameters
        ----------
        mesh
            The replacement mesh.

        Examples
        --------
        >>> occurrence = MeshObject()
        >>> replacement = Mesh()
        >>> occurrence.mesh = replacement
        >>> occurrence.mesh is replacement
        True

        """
        if self.scene is None:
            self._item_guid = mesh.guid
            self._item = mesh
        else:
            self.scene.replace_item(self, mesh)
        self.transformation = None

    def selected_vertices(self) -> list[int]:
        """Return the selected vertex keys, or all vertex keys if the list is empty."""
        return [key for key in self.vertexkeys if self.mesh.has_vertex(key)] if self.vertexkeys else list(self.mesh.vertices())

    def selected_edges(self) -> list[tuple[int, int]]:
        """Return the selected edge keys, or all edge keys if the list is empty."""
        return [edge for edge in self.edgekeys if self.mesh.has_halfedge(edge)] if self.edgekeys else list(self.mesh.edges())

    def selected_faces(self) -> list[int]:
        """Return the selected face keys, or all face keys if the list is empty."""
        return [key for key in self.facekeys if self.mesh.has_face(key)] if self.facekeys else list(self.mesh.faces())
