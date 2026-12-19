import pytest

from compas.datastructures import Mesh
from compas.datastructures.mesh.slice import mesh_slice_plane
from compas.geometry import Box
from compas.geometry import Plane
from compas.geometry import Rotation
from compas.tolerance import TOL


def _mesh_topology(mesh):
    return (
        mesh.number_of_vertices(),
        mesh.number_of_edges(),
        mesh.number_of_faces(),
        {key: mesh.vertex_coordinates(key) for key in mesh.vertices()},
        {key: mesh.face_vertices(key) for key in mesh.faces()},
    )


def test_slice_closed_mesh_constructs_two_closed_valid_meshes():
    mesh = Box.from_width_height_depth(2, 2, 2).to_polygonal_surface().to_mesh()

    result = mesh_slice_plane(mesh, Plane((0, 0, 0), (1, 0, 0)))

    assert result is not None
    positive, negative = result
    assert positive.is_valid() and positive.is_closed()
    assert negative.is_valid() and negative.is_closed()
    assert positive.number_of_vertices() == 8
    assert negative.number_of_vertices() == 8
    assert positive.number_of_faces() == 6
    assert negative.number_of_faces() == 6


def test_slice_returns_none_without_polygonal_intersection():
    mesh = Box.from_width_height_depth(2, 2, 2).to_polygonal_surface().to_mesh()

    assert mesh_slice_plane(mesh, Plane((5, 0, 0), (1, 0, 0))) is None


def test_slice_returns_none_when_plane_only_touches_an_existing_vertex():
    mesh = Box(2).to_polygonal_surface().to_mesh()
    before = _mesh_topology(mesh)

    assert mesh.slice(Plane((1, 1, 1), (1, 1, 1))) is None
    assert _mesh_topology(mesh) == before


def test_slice_preserves_mesh_type():
    class CustomMesh(Mesh):
        pass

    surface = Box.from_width_height_depth(2, 2, 2).to_polygonal_surface()
    mesh = CustomMesh.from_vertices_and_faces(surface.vertices, surface.faces)
    result = mesh_slice_plane(mesh, Plane((0, 0, 0), (1, 0, 0)))

    assert result is not None
    assert all(type(part) is CustomMesh for part in result)


def test_slice_closed_mesh_through_existing_vertices_constructs_two_closed_valid_meshes():
    mesh = Box(2).to_polygonal_surface().to_mesh()
    before = _mesh_topology(mesh)

    result = mesh.slice(Plane((0, 0, 0), (1, 1, 0)))

    assert result is not None
    positive, negative = result
    assert positive.is_valid() and positive.is_closed()
    assert negative.is_valid() and negative.is_closed()
    assert positive.number_of_vertices() == 6
    assert negative.number_of_vertices() == 6
    assert positive.number_of_faces() == 5
    assert negative.number_of_faces() == 5
    assert TOL.is_close(positive.volume, 4.0)
    assert TOL.is_close(negative.volume, 4.0)
    assert _mesh_topology(mesh) == before


def test_slice_through_existing_vertex_uses_tolerance_for_endpoint(monkeypatch):
    mesh = Box(2).to_polygonal_surface().to_mesh()
    mesh.transform(Rotation.from_axis_and_angle([1, 0, 0], 0.2))
    plane = Plane(mesh.vertex_coordinates(3), (0, 1, 0))
    split_edge = Mesh.split_edge
    split_parameters = []

    def record_split(self, edge, *args, **kwargs):
        split_parameters.append(args[0] if args else kwargs.get("t", 0.5))
        return split_edge(self, edge, *args, **kwargs)

    monkeypatch.setattr(Mesh, "split_edge", record_split)
    result = mesh.slice(plane)

    assert result is not None
    assert all(part.is_valid() and part.is_closed() for part in result)
    assert split_parameters
    assert all(0.0 < t < 1.0 for t in split_parameters)


def test_slice_returns_none_for_open_mesh_without_modifying_input():
    mesh = Mesh.from_vertices_and_faces([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], [[0, 1, 2, 3]])
    before = _mesh_topology(mesh)

    assert mesh.slice(Plane((0.5, 0, 0), (1, 0, 0))) is None
    assert _mesh_topology(mesh) == before


def test_slice_does_not_modify_input_when_splitting_an_edge_fails(monkeypatch):
    mesh = Box(2).to_polygonal_surface().to_mesh()
    before = _mesh_topology(mesh)
    split_edge = Mesh.split_edge
    calls = 0

    def fail_after_first_split(self, edge, *args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise RuntimeError("splitting edge failed")
        return split_edge(self, edge, *args, **kwargs)

    monkeypatch.setattr(Mesh, "split_edge", fail_after_first_split)
    with pytest.raises(RuntimeError, match="splitting edge failed"):
        mesh.slice(Plane((0, 0, 0), (1, 0, 0)))

    assert _mesh_topology(mesh) == before
