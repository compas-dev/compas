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
    vertex_color, edge_color, face_color
        The default colors or per-component overrides for the three channels.
    vertex_size, edge_width
        Vertex marker size and edge width in logical pixels.
    hide_coplanar_edges
        Whether a renderer should suppress coplanar edges.
    use_vertex_colors
        Whether to use vertex colors in the fill.
    vertex_keys, edge_keys, face_keys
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
        SceneStateField("hide_coplanar_edges", bool, default=False, required=False),
    )

    def __init__(
        self,
        show_vertices: bool = True,
        show_edges: bool = True,
        show_faces: bool = True,
        vertex_color: Union[Mapping[Any, ColorInput], Color, None] = None,
        edge_color: Union[Mapping[Any, ColorInput], Color, None] = None,
        face_color: Union[Mapping[Any, ColorInput], Color, None] = None,
        vertex_size: float = 5.0,
        edge_width: float = 2.0,
        hide_coplanar_edges: bool = False,
        use_vertex_colors: bool = False,
        *,
        vertex_keys: Sequence[int] = (),
        edge_keys: Sequence[tuple[int, int]] = (),
        face_keys: Sequence[int] = (),
        **kwargs: Any,
    ) -> None:
        """Configure the mesh display without changing its topology.

        Parameters
        ----------
        show_vertices, show_edges, show_faces
            Whether to draw each configured component set.
        vertex_color, edge_color, face_color
            The default colors or per-component overrides for the three channels.
        vertex_size, edge_width
            Vertex marker size and edge width in logical pixels. They default to five and two pixels, respectively.
        hide_coplanar_edges
            Whether a renderer should suppress coplanar edges.
        use_vertex_colors
            Whether to use vertex colors in the fill.
        vertex_keys, edge_keys, face_keys
            The selected component indices. An empty sequence selects all components of that kind.
        kwargs
            Shared scene-object settings, including color and visibility.

        Examples
        --------
        >>> occurrence = MeshObject(show_edges=True, edge_keys=[(0, 1)])
        >>> occurrence.edge_keys
        [(0, 1)]

        """
        super().__init__(
            show_vertices=show_vertices,
            show_edges=show_edges,
            show_faces=show_faces,
            vertex_color=vertex_color,
            edge_color=edge_color,
            face_color=face_color,
            vertex_size=vertex_size,
            edge_width=edge_width,
            use_vertex_colors=use_vertex_colors,
            vertex_keys=vertex_keys,
            edge_keys=edge_keys,
            face_keys=face_keys,
            **kwargs,
        )
        self.hide_coplanar_edges = hide_coplanar_edges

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
        return [key for key in self.vertex_keys if self.mesh.has_vertex(key)] if self.vertex_keys else list(self.mesh.vertices())

    def selected_edges(self) -> list[tuple[int, int]]:
        """Return the selected edge keys, or all edge keys if the list is empty."""
        return [edge for edge in self.edge_keys if self.mesh.has_halfedge(edge)] if self.edge_keys else list(self.mesh.edges())

    def selected_faces(self) -> list[int]:
        """Return the selected face keys, or all face keys if the list is empty."""
        return [key for key in self.face_keys if self.mesh.has_face(key)] if self.face_keys else list(self.mesh.faces())
