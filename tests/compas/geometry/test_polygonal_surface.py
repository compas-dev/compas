import json

import pytest

from compas.geometry import Box
from compas.geometry import PlanarSurface
from compas.geometry import PolygonalSurface
from compas.geometry import Translation
from compas.geometry import triangulate_polygon_earclip
from compas.geometry import triangulate_quadrilateral


@pytest.fixture
def quad():
    return PolygonalSurface(
        [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [1.0, 1.0, 0.0], [0.0, 1.0, 0.0]],
        [[0, 1, 2, 3]],
    )


@pytest.fixture
def tetrahedron():
    return PolygonalSurface(
        [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]],
        [[0, 2, 1], [0, 1, 3], [1, 2, 3], [2, 0, 3]],
    )


def test_polygonal_surface_copies_input():
    vertices = [[0, 0, 0], [1, 0, 0], [0, 1, 0]]
    faces = [[0, 1, 2]]
    surface = PolygonalSurface(vertices, faces)

    vertices[0][0] = 10
    faces[0][0] = 2

    assert surface.vertices[0] == [0.0, 0.0, 0.0]
    assert surface.faces[0] == [0, 1, 2]


def test_polygonal_surface_data_roundtrip(quad):
    data = json.loads(json.dumps(quad.__data__))
    reconstructed = PolygonalSurface.__from_data__(data)

    assert reconstructed.vertices == quad.vertices
    assert reconstructed.faces == quad.faces


def test_polygonal_surface_validates_vertices_and_faces():
    with pytest.raises(ValueError):
        PolygonalSurface([[0.0, 0.0]], [])
    with pytest.raises(TypeError):
        PolygonalSurface([["0", 0.0, 0.0]], [])
    with pytest.raises(ValueError):
        PolygonalSurface([[0.0, 0.0, 0.0]], [[0, 0, 0]])
    with pytest.raises(IndexError):
        PolygonalSurface([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]], [[0, 1, 3]])


def test_polygonal_surface_geometry(quad):
    assert quad.area() == pytest.approx(1.0)
    assert len(quad.edges) == 4
    assert len(quad.points) == 4
    assert len(quad.lines) == 4
    assert len(quad.polygons) == 1
    assert not quad.is_closed
    assert quad.is_manifold
    assert quad.is_orientable


def test_closed_polygonal_surface(tetrahedron):
    assert tetrahedron.is_closed
    assert tetrahedron.is_manifold
    assert tetrahedron.is_orientable


def test_nonmanifold_polygonal_surface():
    surface = PolygonalSurface(
        [[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1]],
        [[0, 1, 2], [1, 0, 3], [0, 1, 4]],
    )

    assert not surface.is_manifold
    assert not surface.is_orientable


def test_polygonal_surface_transform_invalidates_bounds(quad):
    initial = quad.aabb
    quad.transform(Translation.from_vector([2.0, 3.0, 4.0]))

    assert quad.aabb is not initial
    assert quad.vertices[0] == [2.0, 3.0, 4.0]


def test_polygonal_surface_conversions(quad):
    vertices, faces = quad.to_vertices_and_faces()
    vertices[0][0] = 10.0
    faces[0][0] = 2

    assert quad.vertices[0][0] == 0.0
    assert quad.faces[0][0] == 0

    reconstructed = PolygonalSurface.from_mesh(quad.to_mesh())
    assert reconstructed.vertices == quad.vertices
    assert reconstructed.faces == quad.faces

    assert not hasattr(quad, "mesh")
    assert not hasattr(quad, "compute_mesh")


def test_shape_to_polygonal_surface():
    surface = Box(1.0).to_polygonal_surface()

    assert isinstance(surface, PolygonalSurface)
    assert surface.is_closed
    assert len(surface.faces) == 6


def test_parametric_surface_to_polygonal_surface():
    surface = PlanarSurface().to_polygonal_surface(nu=2, nv=3)

    assert isinstance(surface, PolygonalSurface)
    assert not surface.is_closed
    assert len(surface.vertices) == 12
    assert len(surface.faces) == 6


def test_polygonal_surface_triangulates_concave_faces():
    surface = PolygonalSurface(
        [[0, 0, 0], [2, 0, 0], [2, 1, 0], [1, 1, 0], [1, 2, 0], [0, 2, 0]],
        [[0, 1, 2, 3, 4, 5]],
    )
    tessellation = surface.triangulated()
    triangulated = PolygonalSurface(tessellation.vertices, tessellation.triangles)

    assert len(tessellation.triangles) == 4
    assert all(len(triangle) == 3 for triangle in tessellation.triangles)
    assert triangulated.area() == pytest.approx(surface.area())


def test_polygonal_surface_diagonal_split(quad):
    split_02 = quad.triangulated(quad_diagonal="02")
    split_13 = quad.triangulated(quad_diagonal="13")

    assert split_02.triangles == [[0, 1, 2], [0, 2, 3]]
    assert split_13.triangles == [[0, 1, 3], [1, 2, 3]]
    assert quad.triangulated(quad_diagonal="shortest").triangles == quad.triangulated().triangles


def test_polygonal_surface_rejects_diagonal_with_custom_triangulator(quad):
    with pytest.raises(ValueError, match="only available with the built-in"):
        quad.triangulated(triangulate_quadrilateral, quad_diagonal="shortest")


def test_polygonal_surface_rejects_unknown_quad_diagonal_without_quads():
    triangle = PolygonalSurface([[0, 0, 0], [1, 0, 0], [0, 1, 0]], [[0, 1, 2]])
    with pytest.raises(ValueError, match="diagonal should be"):
        triangle.triangulated(quad_diagonal="03")


def test_polygonal_surface_requires_collection_strategy(quad):
    with pytest.raises(TypeError):
        quad.triangulated(object())  # type: ignore[arg-type]


def test_polygonal_surface_triangulates_mixed_faces():
    surface = PolygonalSurface(
        [
            [0, 0, 0],
            [1, 0, 0],
            [0, 1, 0],
            [2, 0, 0],
            [3, 0, 0],
            [3, 1, 0],
            [2, 1, 0],
            [4, 0, 0],
            [6, 0, 0],
            [6, 1, 0],
            [5, 1, 0],
            [5, 2, 0],
            [4, 2, 0],
        ],
        [[0, 1, 2], [3, 4, 5, 6], [7, 8, 9, 10, 11, 12]],
    )

    def triangulator(vertices):
        if len(vertices) == 4:
            return triangulate_quadrilateral(vertices, diagonal="02")
        if len(vertices) > 4:
            return triangulate_polygon_earclip(vertices)
        return [[0, 1, 2]]

    tessellation = surface.triangulated(triangulator)

    assert tessellation.triangles[:3] == [[0, 1, 2], [3, 4, 5], [3, 5, 6]]
    assert len(tessellation.triangles) == 7

    fixed = surface.triangulated(quad_diagonal="13")
    assert fixed.triangles[:3] == [[0, 1, 2], [3, 4, 6], [4, 5, 6]]
    assert fixed.triangles[3:] == tessellation.triangles[3:]


def test_polygonal_surface_warped_quad_policy():
    surface = PolygonalSurface(
        [[0, 0, 0], [1, 0, 0], [1, 1, 1], [0, 1, 0]],
        [[0, 1, 2, 3]],
    )

    tessellation = surface.triangulated(lambda vertices: triangulate_quadrilateral(vertices, diagonal="02"))
    assert tessellation.triangles == [[0, 1, 2], [0, 2, 3]]

    with pytest.raises(ValueError, match="planar"):
        surface.triangulated(triangulate_polygon_earclip)
