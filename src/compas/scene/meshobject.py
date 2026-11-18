from collections.abc import Mapping
from typing import Any
from typing import Union
from typing import cast

from compas.colors import Color
from compas.colors import ColorDict
from compas.colors.color import ColorInput
from compas.datastructures import Mesh

from .descriptors.colordict import ColorDictAttribute
from .sceneobject import SceneObject
from .sceneobject import SceneStateField


class MeshObject(SceneObject):
    """Base class for all mesh scene objects.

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
        SceneStateField("show_vertices", (bool, list), default=False, required=False, editable=True),
        SceneStateField("show_edges", (bool, list), default=False, required=False, editable=True),
        SceneStateField("show_faces", (bool, list), default=True, required=False, editable=True),
        SceneStateField("vertexcolor", required=False, editable=True),
        SceneStateField("edgecolor", required=False, editable=True),
        SceneStateField("facecolor", required=False, editable=True),
        SceneStateField("edgewidth", (int, float), default=1.0, required=False, editable=True),
        SceneStateField("vertexsize", (int, float), default=1.0, required=False, editable=True),
        SceneStateField("hide_coplanaredges", bool, default=False, required=False),
        SceneStateField("use_vertexcolors", bool, default=False, required=False),
    )

    # ==========================================================================
    # Dunder methods
    # ==========================================================================

    def __init__(
        self,
        show_vertices: Union[bool, list[int]] = False,
        show_edges: Union[bool, list[tuple[int, int]]] = False,
        show_faces: Union[bool, list[int]] = True,
        vertexcolor: Union[Mapping[Any, ColorInput], Color, None] = None,
        edgecolor: Union[Mapping[Any, ColorInput], Color, None] = None,
        facecolor: Union[Mapping[Any, ColorInput], Color, None] = None,
        vertexsize: float = 1.0,
        edgewidth: float = 1.0,
        hide_coplanaredges: bool = False,
        use_vertexcolors: bool = False,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self.show_vertices = show_vertices
        self.show_edges = show_edges
        self.show_faces = show_faces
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
