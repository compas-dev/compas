"""Static consumer coverage for an installed COMPAS wheel."""

from typing import Union

from typing_extensions import assert_type

import numpy as np

from compas.datastructures import Mesh
from compas.datastructures.mesh.types import PointLike
from compas.geometry import Arc
from compas.geometry import Bezier
from compas.geometry import Box
from compas.geometry import Brep
from compas.geometry import Circle
from compas.geometry import Ellipse
from compas.geometry import Hyperbola
from compas.geometry import LineCurve
from compas.geometry import NurbsCurve
from compas.geometry import Parabola
from compas.geometry import PlanarRegion
from compas.geometry import Point
from compas.geometry import Plane
from compas.geometry import Polygon
from compas.geometry import PolygonalSurface
from compas.geometry import Polyhedron
from compas.geometry import Polyline
from compas.geometry import Tessellation
from compas.geometry import closest_point_on_polygon_xy
from compas.geometry import closest_point_on_polyline_xy
from compas.geometry import orthonormalize_axes
from compas.geometry import triangulate_polygon
from compas.geometry import triangulate_polygon_earclip
from compas.geometry import triangulate_polygon_minimum_area
from compas.geometry import triangulate_polygon_projected
from compas.geometry import triangulate_quadrilateral
from compas.geometry import trimesh_gaussian_curvature
from compas.geometry._typing import PlaneType
from compas.typing import PointsLike
from compas.typing import RealSequence
from compas.typing import RealNumber
from compas.typing import VerticesFaces
from compas.scene import SceneAttributeUpdate
from compas.scene import SceneObject
from compas.scene import SceneStateField


vertices = [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]]
triangles = [[0, 1, 2]]
tessellation = Tessellation(vertices, triangles)
numpy_point: RealSequence = np.asarray([0.0, 0.0, 0.0], dtype=np.float32)
numpy_mesh: VerticesFaces = (
    np.asarray(vertices, dtype=np.float32),
    np.asarray(triangles, dtype=np.int32),
)
Plane(numpy_point, np.asarray([0, 0, 1], dtype=np.int64))
polygon = Polygon(vertices)
polygonal_surface = PolygonalSurface(vertices, [triangles[0]])
polyhedron = Polyhedron(
    [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]],
    [[0, 2, 1], [0, 1, 3], [1, 2, 3], [2, 0, 3]],
)
planar_region = PlanarRegion(vertices)
mesh = Mesh.from_vertices_and_faces(vertices, triangles)


class CustomMesh(Mesh):
    pass


custom_mesh = CustomMesh.from_vertices_and_faces(vertices, triangles)


def update_sceneobject(owner: "CustomSceneObject", value: object) -> None:
    owner.name = str(value)


class CustomSceneObject(SceneObject):
    __scene_state_namespace__ = "test.typing.CustomSceneObject"
    __scene_state_fields__ = (SceneStateField("value", object, required=False, editable=True, update=update_sceneobject),)


custom_sceneobject = CustomSceneObject()
custom_update: SceneAttributeUpdate[CustomSceneObject] = update_sceneobject


def check_curve_polyline(curve: Union[Arc, Bezier, Circle, Ellipse, Hyperbola, LineCurve, NurbsCurve, Parabola]) -> None:
    assert_type(curve.to_polyline(8, (0.25, 0.75)), Polyline)
    assert_type(curve.to_polyline(n=8, domain=(0.75, 0.25)), Polyline)


def check_release_typing_imports(point: PointLike, points: PointsLike, plane: PlaneType) -> None:
    assert_type(Point(point[0], point[1], point[2]), Point)
    assert_type(Polygon(points), Polygon)
    Point(0, 0, 0).on_plane(plane)


assert_type(Point(0.0, 0.0, 0.0).x, float)
assert_type(tessellation.number_of_triangles, int)
assert_type(tessellation.to_vertices_and_triangles(), tuple[list[list[float]], list[list[int]]])
assert_type(Box(1.0).to_polygonal_surface(), PolygonalSurface)
assert_type(Box(1.0).to_tessellation(), Tessellation)
assert_type(Box(1.0).to_tessellation(quad_diagonal="02"), Tessellation)
assert_type(Brep().to_tessellation(), Tessellation)
assert_type(polygon.triangulated(), Tessellation)
assert_type(polygonal_surface.triangulated(), Tessellation)
assert_type(polygonal_surface.triangulated(quad_diagonal="13"), Tessellation)
assert_type(polyhedron.triangulated(), Tessellation)
assert_type(planar_region.triangulated(), Tessellation)
assert_type(mesh.triangulated(), Mesh)
assert_type(custom_mesh.triangulated(), CustomMesh)
assert_type(
    custom_sceneobject.editable_attributes()["value"],
    SceneAttributeUpdate[CustomSceneObject] | None,
)
assert_type(triangulate_polygon(vertices), list[list[int]])
assert_type(triangulate_polygon(vertices, quad_diagonal="02"), list[list[int]])
assert_type(triangulate_polygon_earclip(vertices), list[list[int]])
assert_type(triangulate_polygon_minimum_area(vertices), list[list[int]])
assert_type(triangulate_polygon_projected(vertices, max_deviation=0.01), list[list[int]])
assert_type(triangulate_quadrilateral([*vertices, [1.0, 1.0, 0.0]]), list[list[int]])
assert_type(trimesh_gaussian_curvature((vertices, triangles)), list[float])
assert_type(trimesh_gaussian_curvature(numpy_mesh), list[float])
assert_type(closest_point_on_polyline_xy(numpy_point, vertices[:2]), list[RealNumber])
assert_type(closest_point_on_polygon_xy(numpy_point, vertices), list[RealNumber])
assert_type(orthonormalize_axes([1.0, 0.0, 0.0], [0.0, 1.0, 0.0]), tuple[list[RealNumber], list[RealNumber]])
