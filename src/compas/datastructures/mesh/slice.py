from typing import TYPE_CHECKING
from typing import Generic
from typing import TypeVar
from typing import Union

import numpy as np

from compas.geometry import Plane
from compas.geometry import intersection_segment_plane
from compas.linalg.vectors import dot_vectors
from compas.linalg.vectors import length_vector
from compas.linalg.vectors import subtract_vectors
from compas.tolerance import TOL

from .types import Vertex

if TYPE_CHECKING:
    from .mesh import Mesh

MeshT = TypeVar("MeshT", bound="Mesh")


def mesh_slice_plane(mesh: MeshT, plane: Plane) -> Union[tuple[MeshT, MeshT], None]:
    """Slice a mesh with a plane and construct the resulting submeshes.

    Parameters
    ----------
    mesh
        The original mesh.
    plane
        The cutting plane.

    Returns
    -------
    tuple[Mesh, Mesh] | None
        The "positive" and "negative" submeshes.
        If the mesh and plane do not intersect,
        or if the intersection is degenerate (point or line),
        the function returns None.

    Raises
    ------
    RuntimeError
        If an intersected mesh edge cannot be split.

    Notes
    -----
    The input mesh is not modified.
    The current implementation assumes that the input mesh represents a closed
    volume. This condition is not checked.

    Examples
    --------
    >>> from compas.geometry import Plane
    >>> from compas.geometry import Box
    >>> from compas.datastructures import Mesh
    >>> plane = Plane((0, 0, 0), (1, 0, 0))
    >>> box = Box.from_width_height_depth(1, 1, 1)
    >>> mesh = box.to_polygonal_surface().to_mesh()
    >>> result = mesh_slice_plane(mesh, plane)
    >>> len(result) == 2
    True

    """
    mesh = mesh.copy()
    intersection = IntersectionMeshPlane(mesh, plane)
    if not intersection.is_polygon:
        return None
    return intersection.split()


class IntersectionMeshPlane(Generic[MeshT]):
    """Intersect a mesh with a plane.

    The intersection is empty when the mesh has no vertices on both sides
    of the plane.

    """

    # =============================================================================
    # Dunder methods
    # =============================================================================

    def __init__(self, mesh: MeshT, plane: Plane):
        self.mesh = mesh
        self.plane = plane
        self._intersections: list[Vertex] = []
        self.intersect()

    # =============================================================================
    # Properties
    # =============================================================================

    @property
    def meshtype(self) -> type[MeshT]:
        return type(self.mesh)

    @property
    def intersections(self) -> list[Vertex]:
        return self._intersections

    @property
    def is_none(self) -> bool:
        return len(self.intersections) == 0

    @property
    def is_point(self) -> bool:
        return len(self.intersections) == 1

    @property
    def is_line(self) -> bool:
        return len(self.intersections) == 2

    @property
    def is_polygon(self) -> bool:
        return len(self.intersections) >= 3

    @property
    def is_mesh_closed(self) -> bool:
        return self.mesh.is_closed()

    @property
    def positive(self) -> Union[MeshT, None]:
        if self.is_none:
            return
        vertices = []
        for key in self.mesh.vertices():
            if self.is_positive(key):
                vertices.append(key)
        faces = []
        for key in vertices:
            faces.extend(self.mesh.vertex_faces(key))
        faces = set(faces)
        vdict = {key: self.mesh.vertex_coordinates(key) for key in vertices + self.intersections}
        fdict = [self.mesh.face_vertices(fkey) for fkey in faces]
        mesh = self.meshtype.from_vertices_and_faces(vdict, fdict)
        if self.is_mesh_closed:
            mesh.add_face(mesh.vertices_on_boundary())
        return mesh

    @property
    def negative(self) -> Union[MeshT, None]:
        if self.is_none:
            return
        vertices = []
        for key in self.mesh.vertices():
            if self.is_negative(key):
                vertices.append(key)
        faces = []
        for key in vertices:
            faces.extend(self.mesh.vertex_faces(key))
        faces = set(faces)
        vdict = {key: self.mesh.vertex_coordinates(key) for key in vertices + self.intersections}
        fdict = [self.mesh.face_vertices(fkey) for fkey in faces]
        mesh = self.meshtype.from_vertices_and_faces(vdict, fdict)
        if self.is_mesh_closed:
            mesh.add_face(mesh.vertices_on_boundary())
        return mesh

    # =============================================================================
    # Methods
    # =============================================================================

    def is_positive(self, key: Vertex) -> bool:
        o = self.plane.point
        n = self.plane.normal
        if key not in self.intersections:
            a = self.mesh.vertex_attributes(key, "xyz")
            oa = subtract_vectors(a, o)
            similarity = dot_vectors(n, oa)
            if similarity > 0.0:
                return True
        return False

    def is_negative(self, key: Vertex) -> Union[bool, np.bool_]:
        o = self.plane.point
        n = self.plane.normal
        if key in self.intersections:
            return False
        a = self.mesh.vertex_attributes(key, "xyz")
        oa = subtract_vectors(a, o)
        similarity = dot_vectors(n, oa)
        return similarity < 0.0

    def intersect(self) -> None:
        self._intersections = []
        # A plane that only touches the mesh cannot split it into two volumes.
        if not any(self.is_positive(key) for key in self.mesh.vertices()) or not any(self.is_negative(key) for key in self.mesh.vertices()):
            return

        intersections: list[Vertex] = []
        seen: set[Vertex] = set()
        for u, v in list(self.mesh.edges()):
            a = self.mesh.vertex_attributes(u, "xyz")
            b = self.mesh.vertex_attributes(v, "xyz")
            result = intersection_segment_plane((a, b), self.plane)
            if not result:
                continue
            x = result[0]
            L_ax = length_vector(subtract_vectors(x, a))
            L_bx = length_vector(subtract_vectors(x, b))
            if TOL.is_zero(L_ax) or TOL.is_zero(L_bx):
                key = u if TOL.is_zero(L_ax) else v
            else:
                L_ab = length_vector(subtract_vectors(b, a))
                t = L_ax / L_ab
                key = self.mesh.split_edge((u, v), t=t, allow_boundary=True)
                if key is None:
                    raise RuntimeError("Splitting an intersected edge failed.")
            if key not in seen:
                seen.add(key)
                intersections.append(key)
        self._intersections = intersections

    def split(self) -> tuple[MeshT, MeshT]:
        for fkey in list(self.mesh.faces()):
            split = [key for key in self.mesh.face_vertices(fkey) if key in self.intersections]
            if len(split) == 2:
                u, v = split
                try:
                    self.mesh.split_face(fkey, u, v)
                except ValueError:
                    continue
        positive = self.positive
        negative = self.negative
        if positive is None or negative is None:
            raise RuntimeError("Splitting the mesh did not produce two submeshes.")
        return positive, negative
