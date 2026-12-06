from collections.abc import Mapping
from collections.abc import Sequence
from numbers import Integral
from typing import Any
from typing import Self
from typing import Union
from typing import cast

from compas.colors import Color
from compas.colors import ColorDict
from compas.colors.color import ColorInput
from compas.datastructures import Mesh

from .descriptors.colordict import ColorDictAttribute
from .sceneobject import SceneObject
from .sceneobject import SceneStateField


def _visibility(value: bool) -> bool:
    if not isinstance(value, bool):
        raise TypeError("Mesh channel visibility requires a boolean. Supply component keys separately.")
    return value


def _index_keys(values: object) -> list[int]:
    if not isinstance(values, Sequence) or isinstance(values, str):
        raise TypeError("Component keys must be a sequence of integers.")
    if any(isinstance(key, bool) or not isinstance(key, Integral) for key in values):
        raise TypeError("Component keys must be integers.")
    return [int(key) for key in values]


def _edge_keys(values: object) -> list[tuple[int, int]]:
    if not isinstance(values, Sequence) or isinstance(values, str):
        raise TypeError("Edge keys must be a sequence of vertex key pairs.")
    keys = []
    for value in values:
        u, v = _index_keys(value)
        keys.append((u, v))
    return keys


class MeshObject(SceneObject):
    """Base class for all mesh scene objects.

    The channel toggles are independent of their component keys. An empty
    key list selects all components of that kind. Turning a channel off
    retains its selected keys for when it is turned back on.

    Parameters
    ----------
    show_vertices, show_edges, show_faces
        Whether to draw the configured set for each channel.
    vertex_keys, edge_keys, face_keys
        Component keys for each channel, in drawing order. An empty sequence
        selects all the corresponding components of the mesh.

    See Also
    --------
    [`GraphObject`][compas.scene.GraphObject]
    [`VolMeshObject`][compas.scene.VolMeshObject]

    """

    vertexcolor = ColorDictAttribute()
    edgecolor = ColorDictAttribute()
    facecolor = ColorDictAttribute()
    __scene_state_namespace__ = "compas.scene.MeshObject"
    __scene_state_fields__ = (
        SceneStateField("show_vertices", bool, default=False, required=False, editable=True),
        SceneStateField("show_edges", bool, default=False, required=False, editable=True),
        SceneStateField("show_faces", bool, default=True, required=False, editable=True),
        SceneStateField("vertex_keys", list, required=False, editable=True, update=lambda obj, value: setattr(obj, "vertex_keys", _index_keys(value))),
        SceneStateField("edge_keys", list, required=False, editable=True, update=lambda obj, value: setattr(obj, "edge_keys", _edge_keys(value))),
        SceneStateField("face_keys", list, required=False, editable=True, update=lambda obj, value: setattr(obj, "face_keys", _index_keys(value))),
        SceneStateField("vertexcolor", ColorDict, required=False, editable=True),
        SceneStateField("edgecolor", ColorDict, required=False, editable=True),
        SceneStateField("facecolor", ColorDict, required=False, editable=True),
        SceneStateField("edgewidth", (int, float), default=1.0, required=False, editable=True),
        SceneStateField("vertexsize", (int, float), default=1.0, required=False, editable=True),
        SceneStateField("hide_coplanaredges", bool, default=False, required=False),
        SceneStateField("use_vertexcolors", bool, default=False, required=False),
    )

    # ==========================================================================
    # Dunder methods
    # ==========================================================================

    @classmethod
    def __from_data__(cls, data: dict[str, Any]) -> Self:
        """Read current mesh state and migrate saved visibility lists."""
        extensions = data.get("extensions")
        namespace = MeshObject.__scene_state_namespace__
        fields = extensions.get(namespace) if isinstance(extensions, dict) else None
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
        super().__init__(**kwargs)
        self.show_vertices = show_vertices
        self.show_edges = show_edges
        self.show_faces = show_faces
        self.vertex_keys = _index_keys(vertex_keys)
        self.edge_keys = _edge_keys(edge_keys)
        self.face_keys = _index_keys(face_keys)
        # A ColorDict can have a meaningful fallback even without explicit keys.
        self.vertexcolor = vertexcolor if isinstance(vertexcolor, ColorDict) or vertexcolor else self.contrastcolor
        self.edgecolor = edgecolor if isinstance(edgecolor, ColorDict) or edgecolor else self.contrastcolor
        self.facecolor = facecolor if isinstance(facecolor, ColorDict) or facecolor else self.color
        self.vertexsize = vertexsize
        self.edgewidth = edgewidth
        self.hide_coplanaredges = hide_coplanaredges
        self.use_vertexcolors = use_vertexcolors

    # ==========================================================================
    # Properties
    # ==========================================================================

    @property
    def mesh(self) -> Mesh:
        """The mesh represented by this scene object.

        Setting the mesh clears the local transformation.

        """
        return cast(Mesh, self.item)

    @mesh.setter
    def mesh(self, mesh: Mesh) -> None:
        if self.scene is None:
            self._item_guid = mesh.guid
            self._item = mesh
        else:
            self.scene.replace_item(self, mesh)
        self.transformation = None

    @property
    def show_vertices(self) -> bool:
        """Whether the selected vertices are visible."""
        return self._show_vertices

    @show_vertices.setter
    def show_vertices(self, value: bool) -> None:
        self._show_vertices = _visibility(value)

    @property
    def show_edges(self) -> bool:
        """Whether the selected edges are visible."""
        return self._show_edges

    @show_edges.setter
    def show_edges(self, value: bool) -> None:
        self._show_edges = _visibility(value)

    @property
    def show_faces(self) -> bool:
        """Whether the selected faces are visible."""
        return self._show_faces

    @show_faces.setter
    def show_faces(self, value: bool) -> None:
        self._show_faces = _visibility(value)

    def selected_vertices(self) -> list[int]:
        """Return the selected vertex keys, or all vertex keys if the list is empty."""
        return [key for key in self.vertex_keys if self.mesh.has_vertex(key)] if self.vertex_keys else list(self.mesh.vertices())

    def selected_edges(self) -> list[tuple[int, int]]:
        """Return the selected edge keys, or all edge keys if the list is empty."""
        return [edge for edge in self.edge_keys if self.mesh.has_halfedge(edge)] if self.edge_keys else list(self.mesh.edges())

    def selected_faces(self) -> list[int]:
        """Return the selected face keys, or all face keys if the list is empty."""
        return [key for key in self.face_keys if self.mesh.has_face(key)] if self.face_keys else list(self.mesh.faces())
