"""Scene display settings for a half-edge mesh."""

from collections.abc import Mapping
from collections.abc import Sequence
from typing import Any
from typing import Self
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
        Whether to draw each configured component set.
    vertexcolor, edgecolor, facecolor
        The default colors or per-component overrides for the three channels.
    vertexsize, edgewidth
        Vertex marker size and edge width in logical pixels.
    hide_coplanaredges
        Whether a renderer should suppress coplanar edges.
    use_vertexcolors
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
        *_INDEXED_SURFACE_STATE_FIELDS,
        SceneStateField("hide_coplanaredges", bool, default=False, required=False),
        SceneStateField("use_vertexcolors", bool, default=False, required=False),
    )

    @classmethod
    def __from_data__(cls, data: dict[str, Any]) -> Self:
        """Read current mesh state and migrate saved visibility lists.

        Parameters
        ----------
        data
            The serialized scene-object payload.

        Returns
        -------
        Self
            The restored mesh occurrence with separate channel switches and keys.

        Examples
        --------
        >>> occurrence = MeshObject(show_edges=True, edge_keys=[(0, 1)])
        >>> MeshObject.__from_data__(occurrence.__data__).show_edges
        True

        """
        extensions = data.get("extensions")
        namespace = MeshObject.__scene_state_namespace__
        if not isinstance(extensions, dict):
            return super().__from_data__(data)
        fields = extensions.get(namespace)
        if isinstance(fields, dict):
            fields = fields.copy()
            for show, keys in (("show_vertices", "vertex_keys"), ("show_edges", "edge_keys"), ("show_faces", "face_keys")):
                visibility = fields.get(show)
                if isinstance(visibility, list):
                    fields[show] = bool(visibility)
                    fields.setdefault(keys, visibility)
            data = {**data, "extensions": {**extensions, namespace: fields}}
        return super().__from_data__(data)

    def __init__(
        self,
        show_vertices: bool = False,
        show_edges: bool = False,
        show_faces: bool = True,
        vertexcolor: Mapping[Any, ColorInput] | Color | None = None,
        edgecolor: Mapping[Any, ColorInput] | Color | None = None,
        facecolor: Mapping[Any, ColorInput] | Color | None = None,
        vertexsize: float = 1.0,
        edgewidth: float = 1.0,
        hide_coplanaredges: bool = False,
        use_vertexcolors: bool = False,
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
        vertexcolor, edgecolor, facecolor
            The default colors or per-component overrides for the three channels.
        vertexsize, edgewidth
            Vertex marker size and edge width in logical pixels.
        hide_coplanaredges
            Whether a renderer should suppress coplanar edges.
        use_vertexcolors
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
            vertexcolor=vertexcolor,
            edgecolor=edgecolor,
            facecolor=facecolor,
            vertexsize=vertexsize,
            edgewidth=edgewidth,
            use_vertexcolors=use_vertexcolors,
            vertex_keys=vertex_keys,
            edge_keys=edge_keys,
            face_keys=face_keys,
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
        return [key for key in self.vertex_keys if self.mesh.has_vertex(key)] if self.vertex_keys else list(self.mesh.vertices())

    def selected_edges(self) -> list[tuple[int, int]]:
        """Return the selected edge keys, or all edge keys if the list is empty."""
        return [edge for edge in self.edge_keys if self.mesh.has_halfedge(edge)] if self.edge_keys else list(self.mesh.edges())

    def selected_faces(self) -> list[int]:
        """Return the selected face keys, or all face keys if the list is empty."""
        return [key for key in self.face_keys if self.mesh.has_face(key)] if self.face_keys else list(self.mesh.faces())
