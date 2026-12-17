from collections.abc import Mapping
from typing import Any
from typing import Union
from typing import cast

from compas.colors import Color
from compas.colors.color import ColorInput
from compas.datastructures import VolMesh
from compas.linalg import transform_points_with_matrix4x4
from compas.typing import RealInput

from .descriptors.colordict import ColorDictAttribute
from .sceneobject import SceneObject
from .sceneobject import SceneStateField


class VolMeshObject(SceneObject):
    """Scene object for drawing volmesh data structures.

    See Also
    --------
    [`GraphObject`][compas.scene.GraphObject]
    [`MeshObject`][compas.scene.MeshObject]

    """

    vertexcolor = ColorDictAttribute()
    edgecolor = ColorDictAttribute()
    facecolor = ColorDictAttribute()
    cellcolor = ColorDictAttribute()
    __scene_state_namespace__ = "compas.scene.VolMeshObject"
    __scene_state_fields__ = (
        SceneStateField("show_vertices", (bool, list), default=False, required=False),
        SceneStateField("show_edges", (bool, list), default=False, required=False),
        SceneStateField("show_faces", (bool, list), default=True, required=False),
        SceneStateField("show_cells", (bool, list), default=True, required=False),
        SceneStateField("vertexcolor", required=False),
        SceneStateField("edgecolor", required=False),
        SceneStateField("facecolor", required=False),
        SceneStateField("cellcolor", required=False),
        SceneStateField("vertexsize", (int, float), default=1.0, required=False),
        SceneStateField("edgewidth", (int, float), default=1.0, required=False),
    )

    # ==========================================================================
    # Dunder methods
    # ==========================================================================

    def __init__(
        self,
        show_vertices: Union[bool, list[int]] = False,
        show_edges: Union[bool, list[tuple[int, int]]] = True,
        show_faces: Union[bool, list[int]] = False,
        show_cells: Union[bool, list[int]] = True,
        vertexcolor: Union[Mapping[Any, ColorInput], Color, None] = None,
        edgecolor: Union[Mapping[Any, ColorInput], Color, None] = None,
        facecolor: Union[Mapping[Any, ColorInput], Color, None] = None,
        cellcolor: Union[Mapping[Any, ColorInput], Color, None] = None,
        vertexsize: float = 1.0,
        edgewidth: float = 1.0,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self._vertex_xyz: Union[dict[int, list[RealInput]], None] = None
        self._vertex_xyz_revision: Union[tuple[int, ...], None] = None
        self.show_vertices = show_vertices
        self.show_edges = show_edges
        self.show_faces = show_faces
        self.show_cells = show_cells
        self.vertexcolor = vertexcolor or self.color
        self.edgecolor = edgecolor or self.color
        self.facecolor = facecolor or self.color
        self.cellcolor = cellcolor or self.color
        self.vertexsize = vertexsize
        self.edgewidth = edgewidth

    # ==========================================================================
    # Properties
    # ==========================================================================

    @property
    def volmesh(self) -> VolMesh:
        """The volmesh represented by this scene object.

        Setting the volmesh clears the local transformation and cached vertex
        coordinates.

        """
        return cast(VolMesh, self.item)

    @volmesh.setter
    def volmesh(self, volmesh: VolMesh) -> None:
        if self.scene is None:
            self._item_guid = volmesh.guid
            self._item = volmesh
        else:
            self.scene.replace_item(self, volmesh)
        self.transformation = None
        self._vertex_xyz = None
        self._vertex_xyz_revision = None

    @property
    def vertex_xyz(self) -> dict[int, list[RealInput]]:
        """The vertex coordinates in the scene object's world coordinate system.

        Notes
        -----
        Coordinates computed from the volmesh are cached until the local or an
        ancestor transformation changes. Explicitly assigned coordinates are
        used as-is until the local transformation or volmesh changes.

        """
        revision = self._worldtransformation_revision()
        if self._vertex_xyz is None or (self._vertex_xyz_revision is not None and self._vertex_xyz_revision != revision):
            points = self.volmesh.vertices_attributes("xyz")
            points = transform_points_with_matrix4x4(points, self.worldtransformation)
            self._vertex_xyz = dict(zip(self.volmesh.vertices(), points))
            self._vertex_xyz_revision = revision
        return self._vertex_xyz

    @vertex_xyz.setter
    def vertex_xyz(self, vertex_xyz: dict[int, list[RealInput]]) -> None:
        self._vertex_xyz = vertex_xyz
        self._vertex_xyz_revision = None

    # ==========================================================================
    # Private helpers
    # ==========================================================================

    def _invalidate_transformation_cache(self) -> None:
        self._vertex_xyz = None
        self._vertex_xyz_revision = None
