"""Scene settings for volumetric meshes."""

from collections.abc import Mapping
from collections.abc import Sequence
from typing import Any
from typing import Union
from typing import cast

from compas.colors import Color
from compas.colors import ColorDict
from compas.colors.color import ColorInput
from compas.datastructures import VolMesh
from compas.geometry import transform_points
from compas.typing import RealInput

from ._indexed_surfaceobject import _INDEXED_SURFACE_STATE_FIELDS
from ._indexed_surfaceobject import _index_keys
from ._indexed_surfaceobject import _IndexedSurfaceObject
from .descriptors.colordict import ColorDictAttribute
from .sceneobject import SceneStateField
from .sceneobject import _visibility


class VolMeshObject(_IndexedSurfaceObject):
    """Represent a volumetric mesh with independent component channels.

    Parameters
    ----------
    show_cells
        Whether to draw the configured cells.
    cell_color
        Default cell color or per-cell overrides.
    cell_keys
        Selected cell keys. An empty sequence selects all cells.
    use_vertex_colors
        Whether to use vertex colors in the fill.
    kwargs
        Shared scene-object settings and indexed vertex, edge, and face settings.

    Examples
    --------
    >>> target = VolMeshObject(show_cells=False, cell_keys=[0])
    >>> target.show_cells, target.cell_keys
    (False, [0])

    See Also
    --------
    [`GraphObject`][compas.scene.GraphObject]
    [`MeshObject`][compas.scene.MeshObject]

    """

    cell_color = ColorDictAttribute()
    __scene_state_namespace__ = "compas.scene.VolMeshObject"
    __scene_state_fields__ = (
        *_INDEXED_SURFACE_STATE_FIELDS,
        SceneStateField("show_cells", bool, default=True, required=False, editable=True, update=lambda obj, value: setattr(obj, "show_cells", _visibility(value))),
        SceneStateField("cell_keys", list, required=False, editable=True, update=lambda obj, value: setattr(obj, "cell_keys", _index_keys(value))),
        SceneStateField("cell_color", ColorDict, required=False, editable=True),
    )

    def __init__(
        self,
        show_vertices: bool = False,
        show_edges: bool = True,
        show_faces: bool = False,
        show_cells: bool = True,
        vertex_color: Union[Mapping[Any, ColorInput], Color, None] = None,
        edge_color: Union[Mapping[Any, ColorInput], Color, None] = None,
        face_color: Union[Mapping[Any, ColorInput], Color, None] = None,
        cell_color: Union[Mapping[Any, ColorInput], Color, None] = None,
        vertex_size: float = 1.0,
        edge_width: float = 1.0,
        *,
        cell_keys: Sequence[int] = (),
        use_vertex_colors: bool = False,
        **kwargs: Any,
    ) -> None:
        """Configure the vertex, edge, face, and cell channels.

        Parameters
        ----------
        show_vertices, show_edges, show_faces, show_cells
            Whether to draw each configured component set.
        vertex_color, edge_color, face_color, cell_color
            Default colors or per-component overrides.
        vertex_size, edge_width
            Vertex marker size and edge width in logical pixels.
        cell_keys
            Selected cell keys. An empty sequence selects all cells.
        use_vertex_colors
            Whether to use vertex colors in the fill.
        kwargs
            Vertex, edge, and face keys and other scene-object settings.

        Examples
        --------
        >>> occurrence = VolMeshObject(show_edges=False, edge_keys=[(0, 1)], cell_keys=[2])
        >>> occurrence.edge_keys, occurrence.cell_keys
        ([(0, 1)], [2])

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
            **kwargs,
        )
        self._vertex_xyz: Union[dict[int, list[RealInput]], None] = None
        self._vertex_xyz_revision: Union[tuple[int, ...], None] = None
        self.show_cells = _visibility(show_cells)
        self.cell_keys = _index_keys(cell_keys)
        self.cell_color = cell_color if isinstance(cell_color, ColorDict) or cell_color else self.color
        if vertex_color is None:
            self.vertex_color = self.color
        if edge_color is None:
            self.edge_color = self.color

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
            points = transform_points(points, self.worldtransformation)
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
