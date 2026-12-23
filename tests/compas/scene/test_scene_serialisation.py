import json
from uuid import uuid4

import pytest

from compas.colors import Color
from compas.data import json_dumps
from compas.datastructures import Graph
from compas.datastructures import Mesh
from compas.datastructures import VolMesh
from compas.geometry import Arc
from compas.geometry import Bezier
from compas.geometry import Box
from compas.geometry import Circle
from compas.geometry import Line
from compas.geometry import PlanarSurface
from compas.geometry import Point
from compas.geometry import Pointcloud
from compas.geometry import Polygon
from compas.geometry import Polyline
from compas.geometry import Polyhedron
from compas.geometry import Translation
from compas.scene import DimensionStyle
from compas.scene import DistanceDimension
from compas.scene import DistanceDimensionLayout
from compas.scene import FrameObject
from compas.scene import GeometryObject
from compas.scene import GraphObject
from compas.scene import MeshObject
from compas.scene import PlaneObject
from compas.scene import PointAnchor
from compas.scene import Scene
from compas.scene import SceneItemNotBoundError
from compas.scene import SceneObject
from compas.scene import SceneStateField
from compas.scene import BoxObject
from compas.scene import ShapeObject
from compas.scene import SurfaceObject
from compas.scene import TextAnnotation
from compas.scene import VectorObject
from compas.scene import VolMeshObject


def test_scene_roundtrip_restores_stable_objects_and_hierarchy_without_items():
    scene = Scene("Reference only")
    parent_item = Box(1)
    child_item = Box(2)
    parent = scene.add(parent_item, name="Parent", show=False)
    scene.add(child_item, name="Child", parent=parent)
    parent.transformation = Translation.from_vector([1, 0, 0])

    restored = Scene.from_jsonstring(scene.to_jsonstring())

    restored_parent = restored.find_by_name("Parent")
    restored_child = restored.find_by_name("Child")
    assert isinstance(restored_parent, GeometryObject)
    assert restored_parent.guid == parent.guid
    assert restored_parent.show is False
    assert restored_parent.transformation == parent.transformation
    assert restored_child.parent is restored_parent
    assert restored.item_store == {}
    with pytest.raises(SceneItemNotBoundError, match=str(parent_item.guid)):
        _ = restored_parent.item


def test_independent_items_bind_with_shared_identity():
    box = Box()
    scene = Scene()
    scene.add(box, name="First")
    scene.add(box, name="Second")
    restored = Scene.from_jsonstring(scene.to_jsonstring())

    restored.bind(box)

    assert restored.objects[0].item is restored.objects[1].item is box


def test_scene_serialization_separates_objects_from_hierarchy():
    scene = Scene()
    box = scene.add(Box(), name="Box")
    data = scene.__data__

    assert data["version"] == Scene.SCHEMA_VERSION == 11
    assert [obj.guid for obj in data["objects"]] == [scene.root.guid, box.guid]
    assert data["annotations"] == []
    assert data["hierarchy"] == {
        "object": str(scene.root.guid),
        "children": [{"object": str(box.guid), "children": []}],
    }


def test_scene_serialization_keeps_ordered_annotations_outside_hierarchy():
    scene = Scene()
    first = scene.add_annotation(TextAnnotation("First", [0, 0, 0]))
    second = scene.add_annotation(TextAnnotation("Second", [1, 0, 0]), show=False)

    data = scene.__data__
    restored = Scene.from_jsonstring(scene.to_jsonstring())

    assert data["annotations"] == [first, second]
    assert [entry.guid for entry in restored.annotations] == [first.guid, second.guid]
    assert restored.annotations[1].show is False
    assert all(entry.guid not in restored.object_store for entry in restored.annotations)


def test_scene_schema_before_v4_is_a_clean_break():
    data = Scene().__data__
    data["version"] = 3
    del data["annotation_groups"]

    with pytest.raises(ValueError, match="Unsupported scene schema version: 3"):
        Scene.__from_data__(data)


@pytest.mark.parametrize(
    ("item", "expected_layout"),
    [
        (DistanceDimension(PointAnchor([0, 0, 0]), PointAnchor([1, 0, 0])), DistanceDimensionLayout()),
        (TextAnnotation("A", [0, 0, 0]), None),
    ],
)
def test_scene_schema_v4_annotations_require_explicit_migration(item, expected_layout):
    scene = Scene(context=None, _detect_context=False)
    scene.add_annotation(item)
    payload = json.loads(scene.to_jsonstring())
    payload["data"]["version"] = 4
    del payload["data"]["annotation_groups"]
    entry_data = payload["data"]["annotations"][0]["data"]
    del entry_data["version"]
    del entry_data["color"]
    del entry_data["layout"]

    with pytest.raises(ValueError, match="Scene.from_legacy_data"):
        Scene.from_jsonstring(json.dumps(payload))

    restored = Scene.from_legacy_data(payload)
    assert restored.annotations[0].layout is None
    restored.bind(item)
    assert restored.annotations[0].layout == expected_layout
    assert restored.__data__["version"] == Scene.SCHEMA_VERSION


def test_current_scene_rejects_annotation_missing_layout():
    dimension = DistanceDimension(PointAnchor([0, 0, 0]), PointAnchor([1, 0, 0]))
    scene = Scene(context=None, _detect_context=False)
    scene.add_annotation(dimension)
    payload = json.loads(scene.to_jsonstring())
    del payload["data"]["annotations"][0]["data"]["layout"]

    with pytest.raises(ValueError, match="Missing scene-annotation fields: layout"):
        Scene.from_jsonstring(json.dumps(payload))


def test_schema_v6_migration_rejects_unversioned_legacy_annotation_shape():
    dimension = DistanceDimension(PointAnchor([0, 0, 0]), PointAnchor([1, 0, 0]))
    scene = Scene(context=None, _detect_context=False)
    scene.add_annotation(dimension)
    payload = json.loads(scene.to_jsonstring())
    payload["data"]["version"] = 6
    del payload["data"]["annotation_groups"]
    entry_data = payload["data"]["annotations"][0]["data"]
    del entry_data["version"]
    del entry_data["color"]
    del entry_data["layout"]

    with pytest.raises(ValueError, match="version 6 requires current scene-annotation entries"):
        Scene.from_legacy_data(payload)


def test_scene_schema_v5_migrates_legacy_dimension_style_without_changing_appearance():
    dimension = DistanceDimension(PointAnchor([0, 0, 0]), PointAnchor([1, 0, 0]))
    scene = Scene(context=None, _detect_context=False)
    scene.add_annotation(dimension, style=DimensionStyle(line_width=4.5))
    payload = json.loads(scene.to_jsonstring())
    payload["data"]["version"] = 5
    del payload["data"]["annotation_groups"]
    entry_data = payload["data"]["annotations"][0]["data"]
    entry_data["version"] = 2
    del entry_data["color"]
    style_data = entry_data["style"]["data"]
    del style_data["version"]
    del style_data["extension_line_width"]

    restored = Scene.from_legacy_data(payload)

    assert restored.annotations[0].style.line_width == 4.5
    assert restored.annotations[0].style.extension_line_width == 4.5


def test_scene_schema_v6_rejects_legacy_dimension_style():
    dimension = DistanceDimension(PointAnchor([0, 0, 0]), PointAnchor([1, 0, 0]))
    scene = Scene(context=None, _detect_context=False)
    scene.add_annotation(dimension)
    payload = json.loads(scene.to_jsonstring())
    payload["data"]["version"] = 6
    del payload["data"]["annotation_groups"]
    entry_data = payload["data"]["annotations"][0]["data"]
    entry_data["version"] = 3
    del entry_data["color"]
    style_data = entry_data["style"]["data"]
    del style_data["version"]
    del style_data["extension_line_width"]

    with pytest.raises(ValueError, match="version 6 requires current dimension-style payloads"):
        Scene.from_legacy_data(payload)


def test_current_scene_rejects_dimension_style_missing_extension_line_width():
    dimension = DistanceDimension(PointAnchor([0, 0, 0]), PointAnchor([1, 0, 0]))
    scene = Scene(context=None, _detect_context=False)
    scene.add_annotation(dimension)
    payload = json.loads(scene.to_jsonstring())
    del payload["data"]["annotations"][0]["data"]["style"]["data"]["extension_line_width"]

    with pytest.raises(ValueError, match="Missing dimension-style fields: extension_line_width"):
        Scene.from_jsonstring(json.dumps(payload))


def test_unknown_namespaced_sceneobject_state_roundtrips():
    scene = Scene()
    obj = scene.add_reference(
        uuid4(),
        name="External",
        extensions={"org.example": {"value": 7}},
    )

    restored = Scene.from_jsonstring(scene.to_jsonstring())
    restored_obj = restored.object(obj.guid)

    assert restored_obj.__data__["extensions"] == {"org.example": {"value": 7}}


def test_scene_rejects_duplicate_hierarchy_references():
    scene = Scene()
    obj = scene.add(Box())
    data = scene.__data__
    data["hierarchy"]["children"].append({"object": str(obj.guid), "children": []})

    with pytest.raises(ValueError, match="more than once"):
        Scene.__from_data__(data)


def test_nested_groups_and_world_transform_roundtrip():
    scene = Scene("Nested")
    first = scene.add_group("First", transformation=Translation.from_vector([1, 0, 0]))
    second = scene.add_group("Second", parent=first, transformation=Translation.from_vector([0, 2, 0]))
    child = scene.add(Box(), parent=second, transformation=Translation.from_vector([0, 0, 3]))

    restored = Scene.from_jsonstring(scene.to_jsonstring())

    restored_child = restored.object(child.guid)
    assert restored_child.parent.name == "Second"
    assert restored_child.parent.parent.name == "First"
    assert restored_child.worldtransformation == child.worldtransformation


def test_replace_item_and_shared_item_pruning():
    shared = Box(1)
    replacement = Box(2)
    scene = Scene()
    first = scene.add(shared)
    second = scene.add(shared)

    scene.replace_item(first, replacement)
    assert shared.guid in scene.item_store
    scene.remove(second)

    assert shared.guid not in scene.item_store
    assert first.item is replacement


def test_bind_many_is_atomic():
    first = Box(1)
    second = Box(2)
    unknown = Box(3)
    scene = Scene()
    scene.add(first)
    scene.add(second)
    restored = Scene.from_jsonstring(scene.to_jsonstring())

    with pytest.raises(KeyError):
        restored.bind_many([first, unknown])

    assert restored.item_store == {}


def test_bind_rejects_a_distinct_item_with_the_same_guid():
    item = Box(1)
    duplicate = Box(2)
    duplicate._guid = item.guid
    scene = Scene()
    scene.add(item)
    restored = Scene.from_jsonstring(scene.to_jsonstring())
    restored.bind(item)

    with pytest.raises(ValueError, match="different data item"):
        restored.bind(duplicate)


def test_type_specific_sceneobject_state_roundtrips():
    mesh = Mesh.from_vertices_and_faces([[0, 0, 0], [1, 0, 0], [0, 1, 0]], [[0, 1, 2]])
    graph = Graph()
    graph.add_node(0, x=0, y=0, z=0)
    graph.add_edge(("layer", 1), 0)
    volmesh = VolMesh.from_vertices_and_cells([[0, 0, 0]], [])
    scene = Scene()
    meshobject = scene.add(
        mesh,
        show_vertices=True,
        vertexsize=3.0,
        hide_coplanaredges=True,
        use_vertexcolors=True,
    )
    graphobject = scene.add(graph, show_nodes=False, nodekeys=[("layer", 1)], edgekeys=[(("layer", 1), 0)], edgewidth=2.0)
    volmeshobject = scene.add(volmesh, show_cells=False, cellkeys=[0], vertexkeys=[0], vertexsize=4.0)

    restored = Scene.from_jsonstring(scene.to_jsonstring())

    restored_mesh = restored.object(meshobject.guid)
    restored_graph = restored.object(graphobject.guid)
    restored_volmesh = restored.object(volmeshobject.guid)
    assert isinstance(restored_mesh, MeshObject)
    assert restored_mesh.show_vertices is True
    assert restored_mesh.vertexsize == 3.0
    assert restored_mesh.hide_coplanaredges is True
    assert restored_mesh.use_vertexcolors is True
    assert isinstance(restored_graph, GraphObject)
    assert restored_graph.show_nodes is False
    assert restored_graph.nodekeys == [("layer", 1)]
    assert restored_graph.edgekeys == [(("layer", 1), 0)]
    restored_graph.update_editable_attribute("show_nodes", True)
    assert restored_graph.nodekeys == [("layer", 1)]
    with pytest.raises(TypeError, match="requires a boolean"):
        restored_graph.update_editable_attribute("show_nodes", [0])
    assert restored_graph.edgewidth == 2.0
    assert isinstance(restored_volmesh, VolMeshObject)
    assert restored_volmesh.show_cells is False
    assert restored_volmesh.cellkeys == [0] and restored_volmesh.vertexkeys == [0]
    assert restored_volmesh.vertexsize == 4.0


@pytest.mark.parametrize(("attribute", "key"), [("facecolor", 0), ("edgecolor", (0, 1)), ("vertexcolor", 0)])
def test_mesh_color_overrides_roundtrip_without_explicit_color_keys(attribute, key):
    mesh = Mesh.from_vertices_and_faces([[0, 0, 0], [1, 0, 0], [0, 1, 0]], [[0, 1, 2]])
    scene = Scene()
    meshobject = scene.add(mesh, color=Color.blue(), **{attribute: Color.red()})

    restored = Scene.from_jsonstring(scene.to_jsonstring()).object(meshobject.guid)
    colors = getattr(restored, attribute)

    assert restored.color == Color.blue()
    assert colors.default == Color.red()
    assert colors[key] == Color.red()


@pytest.mark.parametrize("version", [6, 8])
def test_legacy_box_migration_preserves_occurrences_and_vertex_settings(version):
    from compas.geometry import Box
    from compas.geometry import Translation

    scene = Scene()
    box = Box(1, 2, 3)
    group = scene.add_group("Assembly")
    placement = Translation.from_vector([4, 5, 6])
    first = scene.add_object(ShapeObject(item=box, name="Left", show_fill=False, edgecolor=Color.green(), edgewidth=3, transformation=placement), parent=group)
    second = scene.add_object(ShapeObject(item=box, name="Right", show_edges=False))
    payload = json.loads(scene.to_jsonstring())
    payload["data"]["version"] = version
    if version == 6:
        del payload["data"]["annotation_groups"]
    record = next(record for record in payload["data"]["objects"] if record["guid"] == str(first.guid))
    record["data"]["extensions"]["compas.scene.GeometryObject"] = {
        "show_points": True,
        "pointsize": 9,
        "pointcolor": json.loads(json_dumps(Color.red())),
    }
    items = {box.guid: box}

    restored = Scene.from_legacy_data(payload, item_store=items)
    left, right = restored.object(first.guid), restored.object(second.guid)
    assert isinstance(left, BoxObject) and isinstance(right, BoxObject)
    assert left.box is right.box is box
    assert left.name == "Left" and left.parent.guid == group.guid and left.transformation == placement
    assert not left.show_fill and left.edgecolor == Color.green() and left.edgewidth == 3
    assert not right.show_edges and not right.show_vertices
    assert left.show_vertices and left.vertexsize == 9 and left.vertexcolor == Color.red()
    assert "show_vertices" in left.editable_attributes()
    assert "uresolution" not in left.editable_attributes() and "vresolution" not in left.editable_attributes()


@pytest.mark.parametrize("bind", [Scene.bind, lambda scene, item: scene.bind_many([item]), lambda scene, item: scene.attach_item_store({item.guid: item})])
def test_normal_scene_binding_preserves_generic_shape_occurrences(bind):
    scene = Scene()
    box = Box()
    original = scene.add_object(ShapeObject(item=box))

    restored = Scene.from_jsonstring(scene.to_jsonstring())
    occurrence = restored.object(original.guid)
    bind(restored, box)

    assert type(occurrence) is ShapeObject
    assert restored.object(original.guid) is occurrence
    assert occurrence.item is box


def test_geometry_specific_sceneobject_state_roundtrips():
    from compas.geometry import Box
    from compas.geometry import Frame
    from compas.geometry import PlanarSurface
    from compas.geometry import Plane
    from compas.geometry import Point
    from compas.geometry import Vector

    scene = Scene()
    shapeobject = scene.add(Box(), show_edges=False, show_vertices=True, vertexsize=9, vertexcolor=Color.red())
    surfaceobject = scene.add(PlanarSurface(), uresolution=5, vresolution=7, show_boundary=False, show_isocurves=True, isocurvecolor=Color.green())
    frameobject = scene.add(Frame.worldXY(), axislength=2.0, axiswidth=3, show_origin=True)
    planeobject = scene.add(Plane.worldXY(), basesize=3.0, boundarywidth=2, normalwidth=4)
    vectorobject = scene.add(Vector(1, 2, 3), anchor=Point(4, 5, 6))

    restored = Scene.from_jsonstring(scene.to_jsonstring())

    restored_shape = restored.object(shapeobject.guid)
    restored_surface = restored.object(surfaceobject.guid)
    restored_frame = restored.object(frameobject.guid)
    restored_plane = restored.object(planeobject.guid)
    restored_vector = restored.object(vectorobject.guid)
    assert isinstance(restored_shape, BoxObject)
    assert restored_shape.show_fill and not restored_shape.show_edges
    assert restored_shape.show_vertices and restored_shape.vertexsize == 9 and restored_shape.vertexcolor == Color.red()
    assert isinstance(restored_surface, SurfaceObject)
    assert (restored_surface.uresolution, restored_surface.vresolution) == (5, 7)
    assert not restored_surface.show_boundary and restored_surface.show_isocurves
    assert restored_surface.isocurvecolor == Color.green()
    assert isinstance(restored_frame, FrameObject)
    assert restored_frame.axislength == 2.0 and restored_frame.axiswidth == 3 and restored_frame.show_origin
    assert isinstance(restored_plane, PlaneObject)
    assert restored_plane.basesize == 3.0 and restored_plane.boundarywidth == 2 and restored_plane.normalwidth == 4
    assert isinstance(restored_vector, VectorObject)
    assert restored_vector.anchor == Point(4, 5, 6)


def test_scene_state_fields_compose_defaults_and_omitted_defaults():
    class BaseObject(SceneObject):
        __scene_state_namespace__ = "test.base"
        __scene_state_fields__ = (SceneStateField("size", int, default=1, required=False, omit_default=True),)

        def __init__(self, size=1, **kwargs):
            super().__init__(**kwargs)
            self.size = size

    class DerivedObject(BaseObject):
        __scene_state_namespace__ = "test.derived"
        __scene_state_fields__ = (SceneStateField("label", str, default="default", required=False),)

        def __init__(self, label="default", **kwargs):
            super().__init__(**kwargs)
            self.label = label

    original = DerivedObject(item_guid=uuid4(), label="kept")
    data = original.__data__
    assert data["extensions"] == {"test.derived": {"label": "kept"}}

    restored = DerivedObject.__from_data__(data)

    assert restored.size == 1
    assert restored.label == "kept"


def test_custom_geometry_retains_inherited_channels_alongside_its_own_fields():
    class CustomGeometry(GeometryObject):
        __scene_state_namespace__ = "test.geometry"
        __scene_state_fields__ = (SceneStateField("label", str),)

        def __init__(self, label, **kwargs):
            super().__init__(**kwargs)
            self.label = label

    original = CustomGeometry("Survey", pointsize=9, pointcolor=Color.red(), show_points=True)

    restored = CustomGeometry.__from_data__(original.__data__)

    assert restored.label == "Survey"
    assert restored.pointsize == 9 and restored.pointcolor == Color.red() and restored.show_points


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"unknown": True}, "Unknown scene fields"),
        ({"version": 999}, "Unsupported scene schema version"),
        ({"objects": ()}, "objects should be a list"),
        ({"name": None}, "name"),
    ],
)
def test_scene_rejects_invalid_closed_schema(change, message):
    data = Scene().__data__
    data.update(change)

    with pytest.raises((TypeError, ValueError), match=message):
        Scene.__from_data__(data)


def test_mesh_migrates_saved_component_lists_and_round_trips_hidden_subsets():
    mesh = Mesh.from_vertices_and_faces([[0, 0, 0], [1, 0, 0], [0, 1, 0]], [[0, 1, 2]])
    scene = Scene()
    target = scene.add(mesh)
    legacy = json.loads(scene.to_jsonstring())
    state = legacy["data"]["objects"][1]["data"]["extensions"]["compas.scene.MeshObject"]
    for key in ("vertexkeys", "edgekeys", "facekeys"):
        state.pop(key)
    state.update(show_vertices=[0], show_edges=[[0, 1]], show_faces=[])

    with pytest.raises(ValueError, match="Invalid scene-state field"):
        Scene.from_legacy_data(legacy)
    legacy["data"]["version"] = 6
    del legacy["data"]["annotation_groups"]
    restored = Scene.from_legacy_data(legacy).object(target.guid)
    assert restored.show_vertices is True and restored.vertexkeys == [0]
    assert restored.show_edges is True and restored.edgekeys == [(0, 1)]
    assert restored.show_faces is False and restored.facekeys == []
    restored.show_edges = False
    current = MeshObject.from_jsonstring(restored.to_jsonstring())
    assert current.show_edges is False and current.edgekeys == [(0, 1)]
    with pytest.raises(TypeError, match="requires a boolean"):
        current.update_editable_attribute("show_edges", [(0, 1)])
    assert current.show_edges is False

    with pytest.raises(TypeError):
        current.update_editable_attribute("edgekeys", [0, 1])
    assert current.edgekeys == [(0, 1)]


@pytest.mark.parametrize("version", [None, 6])
def test_migrate_scene_preserves_geometry_settings_and_ids(version):
    from compas.geometry import Frame
    from compas.geometry import Plane
    from compas.geometry import Vector

    scene = Scene("Survey")
    group = scene.add_group("Reference geometry", transformation=Translation.from_vector([1, 2, 3]))
    frame = scene.add(Frame.worldXY(), parent=group)
    plane = scene.add(Plane.worldXY(), parent=group)
    vector = scene.add(Vector(1, 0, 0), parent=group)
    data = json.loads(scene.to_jsonstring())
    del data["data"]["annotation_groups"]
    if version is None:
        del data["data"]["version"]
    else:
        data["data"]["version"] = version
    records = {record["guid"]: record["data"] for record in data["data"]["objects"]}
    point_color = json.loads(json_dumps(Color.red()))
    line_color = json.loads(json_dumps(Color.green()))
    surface_color = json.loads(json_dumps(Color.blue()))
    geometry = {"show_points": True, "pointcolor": point_color, "pointsize": 9, "linecolor": line_color, "linewidth": 3, "surfacecolor": surface_color}
    for obj, specific in (
        (frame, {"size": 4}),
        (plane, {"size": 5, "show_base": False, "show_normal": True}),
        (vector, {"anchor": records[str(vector.guid)]["extensions"]["compas.scene.VectorObject"]["anchor"]}),
    ):
        records[str(obj.guid)]["extensions"] = {
            f"compas.scene.{type(obj).__name__}": specific,
            "compas.scene.GeometryObject": {**geometry, "custom": 42},
            "app.settings": {"label": "keep"},
        }

    snapshot = json.dumps(data)
    restored = Scene.from_legacy_data(data)
    assert json.dumps(data) == snapshot and restored.guid == scene.guid
    assert restored.__data__["version"] == Scene.SCHEMA_VERSION
    restored.bind_many(scene.item_store.values())
    new_frame, new_plane, new_vector = (restored.object(obj.guid) for obj in (frame, plane, vector))
    assert new_frame.parent is new_plane.parent is new_vector.parent is restored.object(group.guid)
    assert new_frame.worldtransformation == frame.worldtransformation
    assert new_frame.axislength == 4 and new_frame.axiswidth == 3 and new_frame.show_origin
    assert new_frame.originsize == 9 and new_frame.origincolor == Color.red()
    assert new_plane.basesize == 5 and not new_plane.show_base and new_plane.show_normal
    assert new_plane.color == Color.blue() and new_plane.basepointcolor == Color.red()
    assert new_plane.boundarycolor == new_plane.normalcolor == Color.green()
    assert new_plane.boundarywidth == new_plane.normalwidth == 3
    assert new_vector.show_anchor and new_vector.anchorsize == 9
    assert new_vector.color == Color.green() and new_vector.linewidth == 3
    assert new_vector.item is vector.item
    state = new_vector.__data__["extensions"]
    assert state["compas.scene.GeometryObject"] == {"custom": 42}
    assert state["app.settings"] == {"label": "keep"}
    assert Scene.from_jsonstring(restored.to_jsonstring()).object(plane.guid).__data__ == new_plane.__data__


@pytest.mark.parametrize("with_envelope", [False, True])
def test_migrate_unversioned_tree_with_embedded_graph_and_shared_items(with_envelope):
    class ImportedScene(Scene):
        pass

    graph = Graph()
    graph.add_edge("a", "b")
    settings = {"show_nodes": ["a"], "show_edges": [], "nodesize": 7}
    children = [{"item": str(graph.guid), "settings": {**settings, "name": name}, "children": []} for name in ("First", "Second")]
    legacy = {
        "name": "Embedded",
        "root": {"settings": {}, "children": [{"settings": {"name": "Graphs"}, "children": children}]},
        "items": [graph],
    }

    scene = Scene()
    envelope = {"dtype": scene.__dtype__, "guid": str(scene.guid), "name": "Envelope title", "data": legacy}
    encoded = json_dumps(envelope if with_envelope else legacy)

    if with_envelope:
        with pytest.raises(ValueError, match="Unknown scene fields"):
            Scene.from_jsonstring(encoded)

    migrated = ImportedScene.from_legacy_data(json.loads(encoded))
    assert isinstance(migrated, ImportedScene)
    assert migrated.name == ("Envelope title" if with_envelope else "Embedded")
    if with_envelope:
        assert migrated.guid == scene.guid
    group, first, second = migrated.objects
    assert first.parent is second.parent is group
    assert first.item is second.item and first.item.guid == graph.guid
    assert first.show_nodes and first.nodekeys == ["a"] and first.nodesize == 7
    assert not first.show_edges and first.edgekeys == []
    assert migrated.__data__["version"] == Scene.SCHEMA_VERSION


def test_migrate_embedded_surface_and_box_preserves_legacy_channels():
    surface, box = PlanarSurface(), Box()
    surface_settings = {"show_surfaces": False, "surfacecolor": Color.red(), "linecolor": Color.green(), "boundarycolor": Color.blue()}
    box_settings = {"u": 8, "v": 12, "show_points": True, "pointcolor": Color.red(), "pointsize": 9}
    children = [{"item": str(item.guid), "settings": settings, "children": []} for item, settings in [(surface, surface_settings), (box, box_settings)]]
    payload = {"name": "Embedded", "root": {"settings": {}, "children": children}, "items": [surface, box]}

    scene = Scene.from_legacy_data(json.loads(json_dumps(payload)))
    surfaceobject, boxobject = scene.objects

    assert isinstance(surfaceobject, SurfaceObject)
    assert not surfaceobject.show_fill and surfaceobject.color == Color.red()
    assert surfaceobject.boundarycolor == Color.blue() and surfaceobject.isocurvecolor == Color.green()
    assert isinstance(boxobject, BoxObject)
    assert boxobject.show_vertices and boxobject.vertexcolor == Color.red() and boxobject.vertexsize == 9


@pytest.mark.parametrize(
    ("item", "expected"),
    [
        (Line([0, 0, 0], [1, 0, 0]), {"show": False, "linecolor": Color.green(), "linewidth": 2}),
        (Polyline([[0, 0, 0], [1, 0, 0]]), {"show": False, "linecolor": Color.green()}),
        (Polygon([[0, 0, 0], [1, 0, 0], [0, 1, 0]]), {"show_fill": False, "show_boundary": False, "boundarycolor": Color.green(), "boundarywidth": 4}),
        (Arc(2, 0, 1), {"show_endpoints": True, "endpointcolor": Color.red(), "endpointsize": 7}),
        (Bezier([[0, 0, 0], [1, 0, 0]]), {"show_lines": False, "show_endpoints": True, "endpointcolor": Color.red()}),
        (Circle(2), {"show_lines": False, "linecolor": Color.green(), "linewidth": 2}),
        (Point(0, 0, 0), {"color": Color.red(), "show": True, "pointsize": 7}),
        (Pointcloud([[0, 0, 0]]), {"color": Color.red(), "show_points": True, "pointsize": 7}),
        (Polyhedron.from_platonicsolid(4), {"show_vertices": True, "show_edges": False, "show_faces": False, "vertexsize": 7}),
        (Box(1).to_polygonal_surface(), {"show_vertices": True, "show_edges": False, "show_faces": False, "edgewidth": 2}),
    ],
)
def test_embedded_geometry_channels_survive_specialization_and_roundtrip(item, expected):
    settings = {
        "color": Color.blue(),
        "show_points": True,
        "show_lines": False,
        "show_surfaces": False,
        "pointcolor": Color.red(),
        "linecolor": Color.green(),
        "surfacecolor": Color.blue(),
        "pointsize": 7,
        "linewidth": 2,
    }
    if isinstance(item, Polygon):
        settings["boundarywidth"] = 4
    children = [{"item": str(item.guid), "settings": settings, "children": []}]
    payload = {"name": "Embedded", "root": {"settings": {}, "children": children}, "items": [item]}
    scene = Scene.from_legacy_data(json.loads(json_dumps(payload)))
    occurrence = scene.objects[0]
    restored = Scene.from_jsonstring(scene.to_jsonstring())
    restored.bind_many(scene.item_store.values())
    loaded = restored.object(occurrence.guid)

    assert loaded.item is occurrence.item
    for name, value in expected.items():
        assert getattr(occurrence, name) == getattr(loaded, name) == value


def test_mesh_constructor_and_current_schema_share_visibility_defaults():
    scene = Scene()
    meshobject = scene.add(Mesh())
    payload = json.loads(scene.to_jsonstring())
    record = next(record for record in payload["data"]["objects"] if record["guid"] == str(meshobject.guid))
    state = record["data"]["extensions"]["compas.scene.MeshObject"]
    del state["show_vertices"], state["show_edges"]

    restored = Scene.from_jsonstring(json.dumps(payload)).object(meshobject.guid)
    assert restored.show_vertices == meshobject.show_vertices is True
    assert restored.show_edges == meshobject.show_edges is True

    payload["data"]["version"] = 10
    legacy = Scene.from_legacy_data(payload).object(meshobject.guid)
    assert not legacy.show_vertices and not legacy.show_edges


def test_external_item_store_is_shared_and_controls_lifetime():
    item = Box(1)
    replacement = Box(2)
    store = {}
    first = Scene(item_store=store)
    second = Scene(item_store=store)
    occurrence = first.add(item)
    reference = second.add_reference(item.guid, name="Shared")

    first.replace_item(occurrence, replacement)
    first.clear(clear_context=False)
    second.remove(reference)

    assert first.item_store == second.item_store == {item.guid: item, replacement.guid: replacement}
    assert store[item.guid] is item
    assert reference.item is item


def test_attach_external_store_merges_and_resolves_items_without_copying():
    existing = Box(1)
    external = Box(2)
    scene = Scene()
    bound = scene.add(existing)
    reference = scene.add_reference(external.guid, name="External")
    store = {external.guid: external}

    assert scene.attach_item_store(store) is store
    assert scene.attach_item_store() is store
    assert store[existing.guid] is bound.item is existing
    assert reference.item is external
    with pytest.raises(ValueError, match="different external item store"):
        scene.attach_item_store({})


def test_external_store_attachment_and_binding_validate_before_writes():
    item = Box(1)
    duplicate = item.copy(copy_guid=True)
    missing = Box(2)
    scene = Scene()
    scene.add(item)
    scene.add_reference(missing.guid, name="Reference")

    with pytest.raises(ValueError, match="different data item"):
        scene.attach_item_store({item.guid: duplicate})
    assert scene.item_store == {item.guid: item}

    store = scene.attach_item_store({})
    with pytest.raises(KeyError, match="does not reference"):
        scene.bind_many([missing, Box(3)])
    assert store == {item.guid: item}

    scene.bind_many([missing])
    assert store[missing.guid] is missing


def test_external_store_checks_existing_reference_domains_and_normalizes_annotations():
    dimension = DistanceDimension(PointAnchor([0, 0, 0]), PointAnchor([1, 0, 0]))
    scene = Scene()
    entry = scene.add_annotation_reference(dimension.guid, name="Dimension")
    assert entry.style is None

    scene.attach_item_store({dimension.guid: dimension})
    assert entry.item is dimension
    assert isinstance(entry.style, DimensionStyle)
    assert isinstance(entry.layout, DistanceDimensionLayout)
    with pytest.raises(TypeError, match="Annotation items belong"):
        scene.add_reference(dimension.guid, name="Invalid spatial reference")


def test_automatic_mesh_channel_colors_and_overrides_round_trip():
    mesh = Box(1).to_polygonal_surface().to_mesh()
    occurrence = MeshObject(item=mesh, color=Color(0, 0, 0, 0.7))
    edge = next(mesh.edges())
    occurrence.edgecolor[edge] = Color.green()
    assert occurrence.show_faces and occurrence.show_edges and occurrence.show_vertices
    assert occurrence.vertexsize == 5.0 and occurrence.edgewidth == 2.0
    assert occurrence.facecolor.default == Color(0, 0, 0, 0.7)
    assert occurrence.edgecolor.default == Color(0.25, 0.25, 0.25, 0.7)
    assert occurrence.vertexcolor.default == Color(0.5, 0.5, 0.5, 0.7)
    occurrence.vertexcolor.default = Color.yellow()
    occurrence.show_edges = False

    restored = MeshObject.from_jsonstring(occurrence.to_jsonstring())
    restored.color = Color.white()
    assert restored.edgecolor.default == Color(0.6, 0.6, 0.6)
    assert restored.vertexsize == 5.0 and restored.edgewidth == 2.0
    restored.color = Color.blue()
    assert not restored.show_edges and restored.show_vertices
    assert restored.facecolor.default == Color.blue()
    assert restored.edgecolor.default == Color(0.25, 0.25, 1)
    assert restored.edgecolor[edge] == Color.green()
    assert restored.vertexcolor.default == Color.yellow()
    restored.vertexcolor.default = None
    assert restored.vertexcolor.default == Color(0.5, 0.5, 1)


def test_legacy_scene_preserves_saved_colors_and_visibility():
    scene = Scene()
    mesh = scene.add(Box(1).to_polygonal_surface().to_mesh(), facecolor=Color.cyan(), show_vertices=False, show_edges=False, vertexsize=1, edgewidth=1)
    box = scene.add(Box(1), color=Color.blue(), show_vertices=True)
    line = scene.add(Line([0, 0, 0], [1, 0, 0]), color=Color.red())
    note = scene.add_annotation(TextAnnotation("Survey", [0, 0, 0]))
    data = json.loads(scene.to_jsonstring())
    data["data"]["version"] = 8
    objects = {record["guid"]: record["data"]["extensions"] for record in data["data"]["objects"]}
    mesh_state = objects[str(mesh.guid)]["compas.scene.MeshObject"]
    for current, legacy in (("facecolor", "face_color"), ("vertexsize", "vertex_size"), ("edgewidth", "edge_width")):
        mesh_state[legacy] = mesh_state.pop(current)
    box_state = objects[str(box.guid)]["compas.scene.BoxObject"]
    box_state["vertex_color"] = box_state.pop("vertexcolor")
    del objects[str(line.guid)]["compas.scene.StrokeObject"]
    note_data = data["data"]["annotations"][0]["data"]
    note_data["version"] = 3
    del note_data["color"]

    restored = Scene.from_legacy_data(data)
    restored_mesh = restored.object(mesh.guid)
    assert restored_mesh.facecolor.default == Color.cyan()
    assert restored_mesh.vertexsize == 1 and restored_mesh.edgewidth == 1
    assert restored_mesh.show_faces and not restored_mesh.show_vertices and not restored_mesh.show_edges
    assert restored.object(box.guid).vertexcolor == Color.blue()
    assert restored.object(line.guid).linecolor == Color.red()
    assert restored.annotation(note.guid).color is None


def test_v9_scene_migrates_display_fields_with_current_annotations_and_automatic_colors():
    scene = Scene()
    box = scene.add(Box(), color=Color.blue(), show_vertices=True, vertexsize=9)
    note = scene.add_annotation(TextAnnotation("Survey", [0, 0, 0]))
    data = json.loads(scene.to_jsonstring())
    data["data"]["version"] = 9
    state = data["data"]["objects"][1]["data"]["extensions"]
    state["compas.scene.BoxObject"] = {"show_vertices": True, "vertex_size": 9, "vertex_color": None}
    state["app.settings"] = {"point_size": 4}

    snapshot = json.dumps(data)
    restored = Scene.from_legacy_data(data, item_store=dict(scene.item_store))
    target = restored.object(box.guid)
    assert target.show_vertices and target.vertexsize == 9
    assert target.vertexcolor is None and target.automatic_color("vertexcolor") == target.vertexcontrastcolor
    assert target.__data__["extensions"]["app.settings"] == {"point_size": 4}
    assert restored.annotation(note.guid).item_guid == note.item_guid
    assert json.dumps(data) == snapshot
    assert Scene.from_jsonstring(restored.to_jsonstring()).object(box.guid).vertexsize == 9


@pytest.mark.parametrize(("version", "width", "color"), [(9, "stroke_width", "stroke_color"), (10, "strokewidth", "strokecolor")])
def test_scene_migrates_previous_line_settings(version, width, color):
    scene = Scene()
    circle = scene.add(Circle(2), linewidth=7, linecolor=Color.red(), show_lines=False, show_center=True)
    data = json.loads(scene.to_jsonstring())
    data["data"]["version"] = version
    state = data["data"]["objects"][1]["data"]["extensions"]
    circle_state = state["compas.scene.CircleObject"]
    circle_state[width] = circle_state.pop("linewidth")
    circle_state["show_stroke"] = circle_state.pop("show_lines")
    line_state = state["compas.scene.StrokeObject"]
    line_state[color] = line_state.pop("linecolor")

    restored = Scene.from_legacy_data(data, item_store=dict(scene.item_store))
    occurrence = restored.object(circle.guid)
    assert occurrence.linewidth == 7 and occurrence.linecolor == Color.red()
    assert occurrence.show_center and not occurrence.show_lines
    saved = occurrence.__data__["extensions"]
    assert saved["compas.scene.StrokeObject"] == {"linecolor": Color.red()}
    assert {"linewidth", "show_lines"} <= saved["compas.scene.CircleObject"].keys()
