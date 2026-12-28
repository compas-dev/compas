"""Scene settings for volumetric meshes."""

from collections.abc import Mapping
from collections.abc import Sequence
from typing import Any
from typing import Union
from typing import cast
from warnings import warn

from compas.colors import Color
from compas.colors import ColorDict
from compas.colors.color import ColorInput
from compas.datastructures import VolMesh
from compas.linalg import transform_points
from compas.typing import RealNumber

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
    cellcolor
        Default cell color or per-cell overrides.
    cellkeys
        Selected cell keys. An empty sequence selects all cells.
    use_vertexcolors
        Whether to use vertex colors in the fill.
    kwargs
        Shared scene-object settings and indexed vertex, edge, and face settings.

    Examples
    --------
    >>> target = VolMeshObject(show_cells=False, cellkeys=[0])
    >>> target.show_cells, target.cellkeys
    (False, [0])

    See Also
    --------
    [`GraphObject`][compas.scene.GraphObject]
    [`MeshObject`][compas.scene.MeshObject]

    """

    cellcolor = ColorDictAttribute(inherit="color")
    __scene_state_namespace__ = "compas.scene.VolMeshObject"
    __scene_state_fields__ = (
        *_INDEXED_SURFACE_STATE_FIELDS,
        SceneStateField("show_cells", bool, default=True, required=False, editable=True, update=lambda obj, value: setattr(obj, "show_cells", _visibility(value))),
        SceneStateField("cellkeys", list, required=False, editable=True, update=lambda obj, value: setattr(obj, "cellkeys", _index_keys(value))),
        SceneStateField("cellcolor", ColorDict, required=False, editable=True),
    )

    def __init__(
        self,
        show_vertices: bool = False,
        show_edges: bool = True,
        show_faces: bool = False,
        show_cells: bool = True,
        vertexcolor: Union[Mapping[Any, ColorInput], Color, None] = None,
        edgecolor: Union[Mapping[Any, ColorInput], Color, None] = None,
        facecolor: Union[Mapping[Any, ColorInput], Color, None] = None,
        cellcolor: Union[Mapping[Any, ColorInput], Color, None] = None,
        vertexsize: float = 1.0,
        edgewidth: float = 1.0,
        *,
        cellkeys: Sequence[int] = (),
        use_vertexcolors: bool = False,
        **kwargs: Any,
    ) -> None:
        """Configure the vertex, edge, face, and cell channels.

        Parameters
        ----------
        show_vertices, show_edges, show_faces, show_cells
            Whether to draw each configured component set.
        vertexcolor, edgecolor, facecolor, cellcolor
            Default colors or per-component overrides.
        vertexsize, edgewidth
            Vertex marker size and edge width in logical pixels.
        cellkeys
            Selected cell keys. An empty sequence selects all cells.
        use_vertexcolors
            Whether to use vertex colors in the fill.
        kwargs
            Vertex, edge, and face keys and other scene-object settings.

        Examples
        --------
        >>> occurrence = VolMeshObject(show_edges=False, edgekeys=[(0, 1)], cellkeys=[2])
        >>> occurrence.edgekeys, occurrence.cellkeys
        ([(0, 1)], [2])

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
            **kwargs,
        )
        self._vertex_xyz: Union[dict[int, list[RealNumber]], None] = None
        self._vertex_xyz_revision: Union[tuple[int, ...], None] = None
        self.show_cells = _visibility(show_cells)
        self.cellkeys = _index_keys(cellkeys)
        self.cellcolor = cellcolor

    # ==========================================================================
    # Properties
    # ==========================================================================

    @property
    def volmesh(self) -> VolMesh:
        """The volmesh represented by this scene object.

        Use `Scene.replace_item` to replace the volumetric mesh. Direct
        assignment is deprecated and clears the local transformation until COMPAS 4.

        """
        return cast(VolMesh, self.item)

    @volmesh.setter
    def volmesh(self, volmesh: VolMesh) -> None:
        warn("Assigning VolMeshObject.volmesh is deprecated. Use Scene.replace_item instead. This setter will be removed in COMPAS 4.", DeprecationWarning, stacklevel=2)
        if self.scene is None:
            self._item_guid = volmesh.guid
            self._item = volmesh
        else:
            self.scene.replace_item(self, volmesh)
        self.transformation = None
        self._vertex_xyz = None
        self._vertex_xyz_revision = None

    @property
    def vertex_xyz(self) -> dict[int, list[RealNumber]]:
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
    def vertex_xyz(self, vertex_xyz: dict[int, list[RealNumber]]) -> None:
        self._vertex_xyz = vertex_xyz
        self._vertex_xyz_revision = None

    # ==========================================================================
    # Private helpers
    # ==========================================================================

    def _invalidate_transformation_cache(self) -> None:
        self._vertex_xyz = None
        self._vertex_xyz_revision = None
