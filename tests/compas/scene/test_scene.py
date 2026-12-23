import subprocess
import sys
from typing import Any
from uuid import uuid4

import pytest

import compas.scene.context as scene_context
from compas.colors import Color
from compas.data import Data
from compas.datastructures import Graph
from compas.datastructures import Mesh
from compas.datastructures import VolMesh
from compas.geometry import Arc
from compas.geometry import Bezier
from compas.geometry import Box
from compas.geometry import Brep
from compas.geometry import Capsule
from compas.geometry import Circle
from compas.geometry import Cone
from compas.geometry import Cylinder
from compas.geometry import Ellipse
from compas.geometry import Frame
from compas.geometry import Geometry
from compas.geometry import Hyperbola
from compas.geometry import Line
from compas.geometry import LineCurve
from compas.geometry import Parabola
from compas.geometry import PlanarSurface
from compas.geometry import Plane
from compas.geometry import Point
from compas.geometry import Pointcloud
from compas.geometry import Polygon
from compas.geometry import PolygonalSurface
from compas.geometry import Polyline
from compas.geometry import Polyhedron
from compas.geometry import Shape
from compas.geometry import Sphere
from compas.geometry import Torus
from compas.geometry import Translation
from compas.geometry import Vector
from compas.scene import ArcObject
from compas.scene import AnnotationGroup
from compas.scene import BoxObject
from compas.scene import BrepObject
from compas.scene import CircleObject
from compas.scene import CurveObject
from compas.scene import EllipseObject
from compas.scene import FrameObject
from compas.scene import GeometryObject
from compas.scene import GraphObject
from compas.scene import HyperbolaObject
from compas.scene import LineObject
from compas.scene import MeshObject
from compas.scene import ParabolaObject
from compas.scene import PlaneObject
from compas.scene import PointObject
from compas.scene import PolygonalSurfaceObject
from compas.scene import PolygonObject
from compas.scene import PolylineObject
from compas.scene import Scene
from compas.scene import SceneAnnotation
from compas.scene import SceneNode
from compas.scene import SceneObject
from compas.scene import SceneOperationNotRegisteredError
from compas.scene import SceneStateError
from compas.scene import SceneStateField
from compas.scene import ShapeObject
from compas.scene import SurfaceObject
from compas.scene import TextAnnotation
from compas.scene import VectorObject
from compas.scene import VolMeshObject
from compas.scene import get_sceneobject_cls
from compas.scene import detect_current_context
from compas.scene import register_scene_context_detector
from compas.scene import register_scene_operation
from compas.scene.context import SCENE_CONTEXT_DETECTORS
from compas.scene.context import SCENE_OPERATIONS
from compas.scene.context import SCENEOBJECT_TYPES


@pytest.fixture
def operation_registry():
    original = {context: {cls: dict(operations) for cls, operations in types.items()} for context, types in SCENE_OPERATIONS.items()}
    detectors = dict(SCENE_CONTEXT_DETECTORS)
    discovered = scene_context._OPERATIONS_DISCOVERED
    SCENE_OPERATIONS.clear()
    SCENE_CONTEXT_DETECTORS.clear()
    scene_context._OPERATIONS_DISCOVERED = True
    yield
    SCENE_OPERATIONS.clear()
    SCENE_OPERATIONS.update(original)
    SCENE_CONTEXT_DETECTORS.clear()
    SCENE_CONTEXT_DETECTORS.update(detectors)
    scene_context._OPERATIONS_DISCOVERED = discovered


def test_scene_add_returns_a_stable_semantic_type():
    box = Box()
    scene = Scene(context="Viewer")

    sceneobject = scene.add(box)

    assert type(sceneobject) is BoxObject
    assert get_sceneobject_cls(box) is BoxObject
    assert sceneobject.item is box


@pytest.mark.parametrize(
    ("item", "sceneobject_type"),
    [
        (Point(1, 2, 3), PointObject),
        (Arc(1, 0, 1), ArcObject),
        (Circle(1), CircleObject),
        (Bezier([[0, 0, 0], [1, 2, 0], [2, 0, 0]]), CurveObject),
        (LineCurve([0, 0, 0], [1, 0, 0]), CurveObject),
        (Ellipse(2, 1), EllipseObject),
        (Hyperbola(2, 1), HyperbolaObject),
        (Parabola(1), ParabolaObject),
        (Line([0, 0, 0], [1, 0, 0]), LineObject),
        (Polygon([[0, 0, 0], [1, 0, 0], [0, 1, 0]]), PolygonObject),
        (Box(1).to_polygonal_surface(), PolygonalSurfaceObject),
        (Polyline([[0, 0, 0], [1, 0, 0]]), PolylineObject),
        (Box(), BoxObject),
        (Brep(), BrepObject),
        (PlanarSurface(), SurfaceObject),
        (Frame.worldXY(), FrameObject),
        (Plane.worldXY(), PlaneObject),
        (Vector(1, 2, 3), VectorObject),
    ],
)
def test_sceneobject_type_dispatch_is_exact_and_context_independent(item, sceneobject_type):
    assert get_sceneobject_cls(item) is sceneobject_type
    assert type(Scene(context="Viewer").add(item)) is sceneobject_type


def test_brep_object_settings_round_trip_with_shared_binding():
    brep = Brep()
    scene = Scene()
    filled = scene.add(brep)
    topology = scene.add(brep, show_fill=False, show_edges=True, vertexcolor=Color.red())
    topology.update_editable_attribute("show_vertices", True)
    topology.update_editable_attribute("edgewidth", 2.5)

    assert type(filled) is BrepObject
    assert filled.show_fill and not filled.show_edges and not filled.show_vertices
    restored = Scene.from_jsonstring(scene.to_jsonstring())
    restored.bind(brep)
    other = restored.object(topology.guid)
    assert other.brep is restored.object(filled.guid).brep is brep
    assert other.show_edges and other.show_vertices and not other.show_fill
    assert other.edgewidth == 2.5 and other.vertexcolor == Color.red()


def test_semantic_fields_are_not_added_to_generic_geometry_objects():
    sceneobject = Scene().add(Geometry())

    assert type(sceneobject) is GeometryObject
    assert not hasattr(sceneobject, "uresolution")
    assert not hasattr(sceneobject, "vresolution")


def test_curve_resolution_validates_complete_loops_and_round_trips():
    curve = Bezier([[0, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 0]])
    scene = Scene()
    target = scene.add(curve, resolution=12, show_endpoints=True, endpointcolor=Color.blue())
    assert target.curve is curve
    for invalid in (True, 1.5, 0, 2):
        with pytest.raises((TypeError, ValueError)):
            target.update_editable_attribute("resolution", invalid)
        assert target.resolution == 12
    target.update_editable_attribute("resolution", 3)
    restored = Scene.from_jsonstring(scene.to_jsonstring())
    restored.bind(curve)
    occurrence = restored.object(target.guid)
    assert occurrence.curve is curve and occurrence.resolution == 3
    assert occurrence.show_endpoints and occurrence.endpointcolor == Color.blue()
    line = Scene().add(LineCurve([0, 0, 0], [1, 0, 0]), resolution=1)
    assert line.resolution == 1


def test_point_object_uses_shared_color_and_visibility_and_validates_marker_size():
    point = Point(1, 2, 3)
    sceneobject = PointObject(point, color=Color.blue(), pointsize=8)
    assert sceneobject.point is point
    assert sceneobject.color == Color.blue()
    assert list(sceneobject.editable_attributes()) == ["name", "opacity", "show", "color", "pointsize"]
    sceneobject.update_editable_attribute("pointsize", 10)
    for invalid in (False, 0, -1, float("nan"), float("inf")):
        with pytest.raises((TypeError, ValueError)):
            sceneobject.update_editable_attribute("pointsize", invalid)
        assert sceneobject.pointsize == 10


def test_arc_object_uses_shared_color_and_validates_stroke_and_endpoint_settings():
    arc = Arc(2, 0.25, 1.75)
    occurrence = ArcObject(arc, color=Color.blue(), show=False)
    assert occurrence.arc is arc
    assert occurrence.color == Color.blue() and not occurrence.show
    assert list(occurrence.editable_attributes()) == ["name", "opacity", "show", "color", "linecolor", "linewidth", "show_endpoints", "endpointcolor", "endpointsize"]
    assert not occurrence.show_endpoints and occurrence.endpointsize == 6

    occurrence.update_editable_attribute("show_endpoints", True)
    assert occurrence.show_endpoints
    for name in ("linewidth", "endpointsize"):
        occurrence.update_editable_attribute(name, 3)
        for invalid in (False, 0, -1, float("nan"), float("inf")):
            with pytest.raises((TypeError, ValueError)):
                occurrence.update_editable_attribute(name, invalid)
            assert getattr(occurrence, name) == 3
    assert (arc.start_angle, arc.end_angle) == (0.25, 1.75)

    data = occurrence.__data__
    state = data["extensions"]["compas.scene.ArcObject"]
    del state["show_endpoints"]
    del state["endpointsize"]
    restored = ArcObject.__from_data__(data)
    assert restored.linewidth == 3 and not restored.show_endpoints and restored.endpointsize == 6


@pytest.mark.parametrize(("conic", "object_type", "attribute"), [(Circle(2), CircleObject, "circle"), (Ellipse(2, 1), EllipseObject, "ellipse")])
def test_closed_conic_owns_stroke_and_center_settings(conic, object_type, attribute):
    sceneobject = object_type(conic, color=Color.blue())
    assert getattr(sceneobject, attribute) is conic
    assert sceneobject.show_lines and not sceneobject.show_center
    assert sceneobject.centercolor == Color.blue()
    sceneobject.update_editable_attribute("centercolor", Color.red())
    assert sceneobject.centercolor == Color.red() and sceneobject.color == Color.blue()
    expected_namespace = f"compas.scene.{object_type.__name__}"
    data = sceneobject.__data__
    assert set(data["extensions"]) == {expected_namespace, "compas.scene.StrokeObject"}
    restored = object_type.__from_data__(data)
    assert restored.centercolor == Color.red() and restored.item_guid == conic.guid
    for name in ("linewidth", "centersize"):
        before = getattr(sceneobject, name)
        with pytest.raises(ValueError, match="positive finite"):
            sceneobject.update_editable_attribute(name, 0)
        assert getattr(sceneobject, name) == before


@pytest.mark.parametrize(("conic", "attribute"), [(Parabola(1), "parabola"), (Hyperbola(2, 1, branch=-1), "hyperbola")])
def test_unbounded_conic_display_domain_is_editable_and_roundtrips(conic, attribute):
    occurrence = Scene().add(conic, color=Color.red(), linewidth=3, show_endpoints=True, endpointsize=9)
    assert getattr(occurrence, attribute) is conic
    assert occurrence.display_domain == (-1.0, 1.0)
    assert {"startparameter", "endparameter", "linewidth", "show_endpoints", "endpointsize"} <= set(occurrence.editable_attributes())
    for invalid in (True, 1, float("inf"), float("nan"), 1e300):
        with pytest.raises((TypeError, ValueError)):
            occurrence.update_editable_attribute("startparameter", invalid)
        assert occurrence.display_domain == (-1.0, 1.0)
    occurrence.update_editable_attribute("startparameter", 2)
    occurrence.update_editable_attribute("endparameter", -1.5)
    restored = type(occurrence).__from_data__(occurrence.__data__)
    assert restored.item_guid == conic.guid
    assert restored.display_domain == (2.0, -1.5)
    assert restored.show_endpoints and restored.endpointsize == 9 and restored.linewidth == 3


@pytest.mark.parametrize(("item", "attribute"), [(Frame.worldXY(), "axislength"), (Plane.worldXY(), "basesize")])
def test_reference_geometry_display_size_is_editable(item, attribute):
    target = Scene().add(item)
    assert attribute in target.editable_attributes()
    target.update_editable_attribute(attribute, 2.5)
    assert getattr(target, attribute) == 2.5
    for invalid in (True, -1, float("inf")):
        with pytest.raises((TypeError, ValueError)):
            target.update_editable_attribute(attribute, invalid)
        assert getattr(target, attribute) == 2.5
    target.update_editable_attribute(attribute, 0)
    assert getattr(target, attribute) == 0.0


def test_vector_anchor_and_reference_channels_are_editable():
    target = Scene().add(Vector(1, 0, 0))
    anchor = Point(1, 2, 3)
    target.update_editable_attribute("anchor", anchor)
    assert target.anchor is anchor
    with pytest.raises(ValueError, match="finite coordinates"):
        target.update_editable_attribute("anchor", Point(float("inf"), 0, 0))
    assert target.anchor is anchor
    for kind in (FrameObject, VectorObject):
        assert "show_lines" not in kind.editable_attributes()
        assert "show_surfaces" not in kind.editable_attributes()
    assert {"axislength", "axiswidth", "origincolor", "originsize"} <= FrameObject.editable_attributes().keys()
    for kind, field in ((FrameObject, "show_origin"), (VectorObject, "show_anchor")):
        marker = kind(**{field: True})
        assert getattr(marker, field)
        assert field in marker.editable_attributes() and "show_points" not in marker.editable_attributes()
        assert getattr(kind.__from_data__(marker.__data__), field)
        marker.update_editable_attribute(field, False)
        assert not getattr(kind.__from_data__(marker.__data__), field)


def test_plane_base_and_normal_visibility_roundtrip_independently():
    plane = PlaneObject(show_base=False, show_normal=True)
    editable = plane.editable_attributes()
    assert {"show_base", "show_normal"} <= editable.keys()
    assert not {"show_lines", "show_surfaces", "show_points"} & editable.keys()
    assert plane.basepointsize == 6.0
    restored = PlaneObject.__from_data__(plane.__data__)
    assert not restored.show_base and restored.show_normal
    assert set(restored.__data__["extensions"]) == {"compas.scene.PlaneObject"}
    with pytest.raises(TypeError, match="boolean"):
        restored.update_editable_attribute("show_base", "no")
    assert not restored.show_base and restored.show_normal
    old_data = plane.__data__
    del old_data["extensions"]["compas.scene.PlaneObject"]["show_normal"]
    del old_data["extensions"]["compas.scene.PlaneObject"]["show_base"]
    older = PlaneObject.__from_data__(old_data)
    assert older.show_base and not older.show_normal


def test_geometry_object_preserves_released_channel_arguments():
    item = Point(1, 2, 3)
    occurrence = GeometryObject(Color.red(), Color.green(), Color.blue(), 5, 2, True, False, False, item=item)
    assert occurrence.geometry is item
    occurrence.pointcolor = Color.cyan()

    restored = GeometryObject.from_jsonstring(occurrence.to_jsonstring())
    assert restored.item_guid == item.guid
    assert (restored.pointcolor, restored.linecolor, restored.surfacecolor) == (Color.cyan(), Color.green(), Color.blue())
    assert (restored.pointsize, restored.linewidth) == (5, 2)
    assert (restored.show_points, restored.show_lines, restored.show_surfaces) == (True, False, False)
    assert GeometryObject(item).geometry is item


def test_point_object_accepts_released_point_channel_options():
    item = Point(1, 2, 3)
    with pytest.warns(DeprecationWarning, match="Use color"):
        occurrence = Scene().add(item, show_points=True, color=Color.blue(), pointcolor=Color.red(), linecolor=Color.green(), pointsize=7)

    assert occurrence.point is occurrence.geometry is item
    assert occurrence.color == Color.red()
    assert occurrence.show and occurrence.pointsize == 7
    assert not Scene().add(item, show_points=False).show
    restored = PointObject.from_jsonstring(occurrence.to_jsonstring())
    with pytest.warns(DeprecationWarning, match="Use color"):
        assert restored.pointcolor == Color.red()
        restored.pointcolor = Color.green()
    assert restored.color == Color.green()


def test_box_generic_channel_arguments_configure_semantic_display():
    with pytest.warns(DeprecationWarning):
        box = Scene().add(Box(), show_surfaces=False, show_lines=False, show_edges=True, show_points=True, pointcolor=Color.red(), pointsize=9)

    assert not box.show_fill and box.show_edges
    assert box.show_vertices and box.vertexcolor == Color.red() and box.vertexsize == 9
    with pytest.warns(DeprecationWarning, match="Use show_fill"):
        box.show_surfaces = True
    assert box.show_fill


@pytest.mark.parametrize(
    ("item", "accessor"),
    [
        (Line([0, 0, 0], [1, 0, 0]), "geometry"),
        (Polyline([[0, 0, 0], [1, 0, 0]]), "geometry"),
        (Circle(2), "geometry"),
        (Polygon([[0, 0, 0], [1, 0, 0], [0, 1, 0]]), "geometry"),
        (Pointcloud([[0, 0, 0]]), "geometry"),
        (Box(1).to_polygonal_surface(), "geometry"),
        (Polyhedron.from_platonicsolid(4), "geometry"),
        (Box(), "shape"),
    ],
)
def test_specialized_objects_preserve_read_only_geometry_accessors(item, accessor):
    occurrence = Scene().add(item)
    assert getattr(occurrence, accessor) is occurrence.item is item
    with pytest.raises(AttributeError):
        setattr(occurrence, accessor, item.copy())


@pytest.mark.parametrize(
    ("item", "old_name", "current_fields", "legacy", "modern"),
    [
        (Sphere(1), "show_surfaces", ("show_fill",), False, True),
        (PlanarSurface(), "show_lines", ("show_boundary", "show_isocurves"), True, False),
        (Frame.worldXY(), "show_points", ("show_origin",), True, False),
        (Plane.worldXY(), "linewidth", ("boundarywidth", "normalwidth"), 3, 5),
        (Vector(1, 0, 0), "linecolor", ("color",), Color.red(), Color.blue()),
    ],
)
def test_semantic_objects_share_state_with_released_display_aliases(item, old_name, current_fields, legacy, modern):
    scene = Scene()
    options = {old_name: legacy, current_fields[0]: modern}
    with pytest.warns(DeprecationWarning, match=current_fields[0]):
        occurrence = scene.add(item, **options)
    assert getattr(occurrence, current_fields[0]) == modern
    for field in current_fields[1:]:
        assert getattr(occurrence, field) == legacy

    with pytest.warns(DeprecationWarning, match=current_fields[0]):
        setattr(occurrence, old_name, legacy)
    for field in current_fields:
        assert getattr(occurrence, field) == legacy

    restored = Scene.from_jsonstring(scene.to_jsonstring()).object(occurrence.guid)
    with pytest.warns(DeprecationWarning, match=current_fields[0]):
        assert getattr(restored, old_name) == legacy
    assert all(getattr(restored, field) == legacy for field in current_fields)


def test_display_alias_respects_explicit_automatic_color_and_positional_width():
    with pytest.warns(DeprecationWarning, match="edgecolor"):
        shape = ShapeObject(item=Sphere(1), linecolor=Color.red(), edgecolor=None)
    assert shape.edgecolor is None

    with pytest.warns(DeprecationWarning, match="axiswidth"):
        frame = FrameObject(None, 3.0, linewidth=8, item=Frame.worldXY())
    assert frame.axiswidth == 3.0


@pytest.mark.parametrize(("kind", "setting"), [(FrameObject, "axislength"), (PlaneObject, "basesize")])
def test_reference_geometry_preserves_released_size(kind, setting):
    with pytest.warns(DeprecationWarning, match=setting):
        occurrence = kind(2)
    assert getattr(occurrence, setting) == 2
    with pytest.warns(DeprecationWarning, match=setting):
        occurrence.size = 3
    with pytest.warns(DeprecationWarning, match=setting):
        assert occurrence.size == 3
    assert getattr(kind.from_jsonstring(occurrence.to_jsonstring()), setting) == 3

    with pytest.warns(DeprecationWarning, match=setting):
        occurrence = kind(size=2, **{setting: 4})
    assert getattr(occurrence, setting) == 4


@pytest.mark.parametrize("kind", [ShapeObject, SurfaceObject])
def test_shape_and_surface_preserve_released_resolution(kind):
    with pytest.warns(DeprecationWarning) as warnings:
        occurrence = kind(8, 12, vresolution=24)
    assert [str(warning.message) for warning in warnings] == ["u is deprecated. Use uresolution instead.", "v is deprecated. Use vresolution instead."]
    assert (occurrence.uresolution, occurrence.vresolution) == (8, 24)

    with pytest.warns(DeprecationWarning, match="uresolution"):
        occurrence.u = 16
    with pytest.warns(DeprecationWarning, match="vresolution"):
        occurrence.v = 20
    restored = kind.from_jsonstring(occurrence.to_jsonstring())
    with pytest.warns(DeprecationWarning, match="uresolution"):
        assert restored.u == 16
    with pytest.warns(DeprecationWarning, match="vresolution"):
        assert restored.v == 20


def test_polygonal_surface_channels_select_source_components():
    surface = PolygonalSurface([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], [[0, 1, 2, 3]])
    target = Scene().add(surface, vertexkeys=[2, -1, 3], edgekeys=[(1, 0), (0, 2)], facekeys=[0, -1])
    assert target.surface is surface
    assert target.selected_vertices() == [2, 3]
    assert target.selected_edges() == [(1, 0)]
    assert target.selected_faces() == [0]
    assert target.show_faces and not target.show_edges and not target.show_vertices
    target.update_editable_attribute("show_edges", True)
    target.update_editable_attribute("edgekeys", [[0, 3]])
    target.update_editable_attribute("show_edges", False)
    assert target.edgekeys == [(0, 3)]
    data = target.__data__
    assert set(data["extensions"]) == {"compas.scene.PolygonalSurfaceObject"}
    restored = PolygonalSurfaceObject.__from_data__(data)
    assert restored.item_guid == surface.guid and restored.edgekeys == [(0, 3)]


def test_line_object_owns_stroke_settings():
    line = Line([0, 0, 0], [1, 0, 0])
    occurrence = LineObject(line, color=Color.blue(), show=False)
    assert occurrence.line is line
    assert occurrence.color == Color.blue() and not occurrence.show
    assert occurrence.linewidth == 1.0
    assert list(occurrence.editable_attributes()) == ["name", "opacity", "show", "color", "linecolor", "linewidth"]

    occurrence.update_editable_attribute("linewidth", 2)
    for invalid in (False, 0, -1, float("nan"), float("inf")):
        with pytest.raises((TypeError, ValueError)):
            occurrence.update_editable_attribute("linewidth", invalid)
        assert occurrence.linewidth == 2


def test_polyline_and_polygon_own_their_editable_display_settings():
    path = Polyline([[0, 0, 0], [1, 0, 0], [0, 1, 0]])
    polygon = Polygon(path.points)
    path_object = PolylineObject(path, linewidth=3)
    polygon_object = PolygonObject(polygon, color=Color.blue())

    assert path_object.polyline is path
    assert polygon_object.polygon is polygon
    assert polygon_object.boundarycolor is None
    assert polygon_object.automatic_color("boundarycolor") == Color(0.25, 0.25, 1.0)
    polygon_object.update_editable_attribute("show_fill", False)
    polygon_object.update_editable_attribute("boundarycolor", Color.red())
    assert not polygon_object.show_fill and polygon_object.show_boundary
    assert polygon_object.color == Color.blue() and polygon_object.boundarycolor == Color.red()

    for occurrence, width in ((path_object, "linewidth"), (polygon_object, "boundarywidth")):
        occurrence.update_editable_attribute(width, 2)
        with pytest.raises(ValueError, match="positive finite"):
            occurrence.update_editable_attribute(width, 0)
        assert getattr(occurrence, width) == 2


def test_plane_object_has_one_public_size_field():
    sceneobject = Scene().add(Plane.worldXY(), basesize=2.0)

    assert sceneobject.basesize == 2.0
    assert not hasattr(sceneobject, "planesize")


def test_scene_node_contains_hierarchy_only():
    scene = Scene()
    sceneobject = scene.add(Box(), name="Box", show=False)

    assert sceneobject.node.__data__ == {"object": str(sceneobject.guid), "children": []}
    assert not hasattr(sceneobject.node, "item_guid")
    assert not hasattr(sceneobject.node, "show")


def test_scene_uses_sceneobject_guid_as_sole_hierarchy_key():
    scene = Scene()
    parent = scene.add(Box())
    child = scene.add(Box(), parent=parent)

    assert scene.node(parent.guid).object_guid == parent.guid
    assert scene.node(child.guid).parent.object_guid == parent.guid
    assert child.parent is parent
    assert parent.children == (child,)


def test_scene_rejects_a_second_node_for_one_object():
    scene = Scene()
    sceneobject = scene.add(Box())

    with pytest.raises(ValueError, match="already belongs"):
        scene.add_object(sceneobject)


def test_remove_and_explicit_reattach_preserve_identity_and_state():
    scene = Scene()
    sceneobject = scene.add(Box(), name="Box", opacity=0.25, show=False)
    guid = sceneobject.guid

    scene.remove(sceneobject)
    assert sceneobject.scene is None
    assert sceneobject.guid == guid
    assert sceneobject.name == "Box"
    assert sceneobject.opacity == 0.25
    assert sceneobject.show is False

    other = Scene()
    other.add_object(sceneobject)
    assert sceneobject.scene is other
    assert sceneobject.guid == guid


def test_group_children_use_only_explicit_state():
    scene = Scene()
    group = scene.add_group("Group", show=False)
    child = group.add(Box())

    assert group.show is False
    assert child.show is True


def test_draw_and_clear_resolve_context_operations_by_mro(operation_registry):
    calls = []

    def draw(scene, sceneobject, runtime):
        calls.append(("draw", sceneobject.guid, runtime))
        return ["handle"]

    def clear(scene, sceneobject, runtime, resources):
        calls.append(("clear", sceneobject.guid, runtime, resources))

    register_scene_operation("Test", SceneObject, "draw", draw)
    register_scene_operation("Test", SceneObject, "clear", clear)
    scene = Scene(context="Test")
    sceneobject = scene.add(Box())

    assert sceneobject.draw(runtime="runtime") == ["handle"]
    sceneobject.clear(runtime="runtime")
    assert calls == [
        ("draw", sceneobject.guid, "runtime"),
        ("clear", sceneobject.guid, "runtime", ("handle",)),
    ]


@pytest.mark.parametrize("attached", [True, False])
def test_scene_draw_and_clear_require_an_owned_object(operation_registry, attached):
    owner = Scene(context="Test")
    sceneobject = owner.add(Box())
    if not attached:
        owner.remove(sceneobject)
    other = Scene(context="Test")

    def unexpected_operation(*args):
        pytest.fail("The backend ran for an object outside its owning scene.")

    register_scene_operation("Test", SceneObject, "draw", unexpected_operation)
    register_scene_operation("Test", SceneObject, "clear", unexpected_operation)

    with pytest.raises(ValueError, match="does not belong to this scene"):
        other.draw_object(sceneobject)
    with pytest.raises(ValueError, match="does not belong to this scene"):
        other.clear_object(sceneobject)
    assert other._resources == {}


def test_annotation_draw_and_clear_use_shared_context_registry(operation_registry):
    calls = []

    def draw(scene, entry, runtime):
        calls.append(("draw", entry.guid, runtime))
        return ["annotation-handle"]

    def clear(scene, entry, runtime, resources):
        calls.append(("clear", entry.guid, runtime, resources))

    register_scene_operation("Test", SceneAnnotation, "draw", draw)
    register_scene_operation("Test", SceneAnnotation, "clear", clear)
    scene = Scene(context="Test")
    entry = scene.add_annotation(TextAnnotation("A", [0, 0, 0]))

    assert entry.draw(runtime="runtime") == ["annotation-handle"]
    entry.clear(runtime="runtime")
    assert calls == [
        ("draw", entry.guid, "runtime"),
        ("clear", entry.guid, "runtime", ("annotation-handle",)),
    ]


def test_context_changes_do_not_replace_scene_objects(operation_registry):
    def draw(scene, sceneobject, runtime):
        return []

    register_scene_operation("A", SceneObject, "draw", draw)
    register_scene_operation("B", SceneObject, "draw", draw)
    scene = Scene(context="A")
    sceneobject = scene.add(Box())

    scene.draw(context="A")
    scene.draw(context="B")

    assert scene.object(sceneobject.guid) is sceneobject


def test_draw_skips_objects_below_hidden_ancestors(operation_registry):
    def draw(scene, sceneobject, runtime):
        return [sceneobject.guid]

    register_scene_operation("Test", SceneObject, "draw", draw)
    register_scene_operation("Test", SceneObject, "clear", lambda scene, sceneobject, runtime, resources: None)
    scene = Scene(context="Test")
    parent = scene.add_group("Hidden", show=False)
    child = scene.add(Box(), parent=parent)
    other = scene.add(Box())

    assert scene.draw() == [other.guid]
    parent.show = True
    assert scene.draw() == [parent.guid, child.guid, other.guid]


def test_draw_clears_hidden_resources_in_its_context(operation_registry):
    resources = set()

    def draw(scene, entry, runtime):
        handle = (runtime, entry.guid)
        resources.add(handle)
        return [handle]

    def clear(scene, entry, runtime, handles):
        assert handles == ((runtime, entry.guid),)
        resources.difference_update(handles)

    for context in ("Primary", "Other"):
        for entry_type in (SceneObject, SceneAnnotation):
            register_scene_operation(context, entry_type, "draw", draw)
            register_scene_operation(context, entry_type, "clear", clear)

    scene = Scene(context="Primary")
    group = scene.add_group("Model")
    child = scene.add(Box(), parent=group)
    note = scene.add_annotation(TextAnnotation("Note", [0, 0, 0]))
    scene.draw(runtime="original")
    scene.draw(context="Other", runtime="other")
    group.show = False
    scene.annotation_groups = (AnnotationGroup("Notes", (note.guid,), show=False),)

    assert scene.draw(runtime="new") == []
    assert scene.draw(runtime="new") == []
    assert resources == {("other", entry.guid) for entry in (group, child, note)}

    group.show = True
    scene.annotation_groups = (AnnotationGroup("Notes", (note.guid,)),)
    assert scene.draw(runtime="new") == [("new", entry.guid) for entry in (group, child, note)]


def test_duplicate_scene_operation_registration_fails(operation_registry):
    def first(*args):
        return []

    def second(*args):
        return []

    register_scene_operation("Test", SceneObject, "draw", first)
    with pytest.raises(ValueError, match="already registered"):
        register_scene_operation("Test", SceneObject, "draw", second)


def test_missing_scene_operation_names_context_type_and_operation(operation_registry):
    scene = Scene(context="Missing")
    sceneobject = scene.add(Box())

    with pytest.raises(SceneOperationNotRegisteredError, match="draw.*BoxObject.*Missing"):
        sceneobject.draw()


def test_scene_node_rejects_invalid_data():
    with pytest.raises(ValueError, match="Unknown scene-node fields: extra"):
        SceneNode.__from_data__({"object": str(uuid4()), "children": [], "extra": True})
    with pytest.raises(ValueError, match="Missing scene-node fields: children"):
        SceneNode.__from_data__({"object": str(uuid4())})
    with pytest.raises(ValueError, match="UUID string"):
        SceneNode.__from_data__({"object": "invalid", "children": []})
    with pytest.raises(TypeError, match="children"):
        SceneNode.__from_data__({"object": str(uuid4()), "children": ()})
    with pytest.raises(TypeError, match="object_guid should be a UUID"):
        invalid_guid: Any = "invalid"
        SceneNode(invalid_guid)


def test_remove_clears_resources_for_every_context(operation_registry):
    calls = []

    def draw(scene, sceneobject, runtime):
        return [f"{runtime}-handle"]

    def clear(scene, sceneobject, runtime, resources):
        calls.append((sceneobject.guid, runtime, resources))

    for context in ("A", "B"):
        register_scene_operation(context, SceneObject, "draw", draw)
        register_scene_operation(context, SceneObject, "clear", clear)
    scene = Scene(context=None, _detect_context=False)
    sceneobject = scene.add(Box())
    sceneobject.draw(context="A", runtime="a")
    sceneobject.draw(context="B", runtime="b")

    scene.remove(sceneobject)

    assert calls == [
        (sceneobject.guid, "a", ("a-handle",)),
        (sceneobject.guid, "b", ("b-handle",)),
    ]


def test_repeated_draw_clears_the_previous_resource_before_replacing_it(operation_registry):
    calls = []

    def draw(scene, sceneobject, runtime):
        calls.append(("draw", runtime))
        return [f"{runtime}-handle"]

    def clear(scene, sceneobject, runtime, resources):
        calls.append(("clear", runtime, resources))

    register_scene_operation("Test", SceneObject, "draw", draw)
    register_scene_operation("Test", SceneObject, "clear", clear)
    scene = Scene(context="Test")
    sceneobject = scene.add(Box())

    sceneobject.draw(runtime="first")
    sceneobject.draw(runtime="second")
    sceneobject.clear()

    assert calls == [
        ("draw", "first"),
        ("clear", "first", ("first-handle",)),
        ("draw", "second"),
        ("clear", "second", ("second-handle",)),
    ]


def test_clear_without_a_context_or_resources_is_backend_neutral():
    scene = Scene(context=None, _detect_context=False)
    scene.add(Box())
    scene.add_annotation(TextAnnotation("A", [0, 0, 0]))

    scene.clear()

    assert scene.objects == []
    assert scene.annotations == ()


def test_world_transformation_and_frame_setter_preserve_local_coordinates():
    scene = Scene()
    parent = scene.add(Box(), transformation=Translation.from_vector([1, 0, 0]))
    child = scene.add(Box(), parent=parent, transformation=Translation.from_vector([0, 2, 0]))
    assert child.frame.point == [1, 2, 0]

    child.frame = Frame([4, 5, 6], [1, 0, 0], [0, 1, 0])

    assert child.transformation.translation_vector == [3, 5, 6]
    assert child.frame.point == [4, 5, 6]


def test_graph_and_volmesh_coordinates_invalidate_on_ancestor_transform():
    graph = Graph()
    graph.add_node(0, x=0, y=0, z=0)
    volmesh = VolMesh.from_vertices_and_cells([[0, 0, 0]], [])
    scene = Scene()
    parent = scene.add_group("Parent")
    graphobject = scene.add(graph, parent=parent)
    volmeshobject = scene.add(volmesh, parent=parent)
    assert isinstance(graphobject, GraphObject)
    assert isinstance(volmeshobject, VolMeshObject)
    assert graphobject.node_xyz[0] == [0, 0, 0]
    assert volmeshobject.vertex_xyz[0] == [0, 0, 0]

    parent.transformation = Translation.from_vector([1, 2, 3])

    assert graphobject.node_xyz[0] == [1, 2, 3]
    assert volmeshobject.vertex_xyz[0] == [1, 2, 3]


def test_scene_state_field_declarations_are_fully_validated():
    invalid_editable: Any = "yes"
    invalid_update: Any = "update"

    class InvalidDefault(SceneObject):
        __scene_state_namespace__ = "test.invalid.default"
        __scene_state_fields__ = (SceneStateField("value", int, default=1),)

    class InvalidOmission(SceneObject):
        __scene_state_namespace__ = "test.invalid.omission"
        __scene_state_fields__ = (SceneStateField("value", int, required=False, omit_default=True),)

    class DuplicateAttribute(SceneObject):
        __scene_state_namespace__ = "test.duplicate.attribute"
        __scene_state_fields__ = (
            SceneStateField("one", int, attribute_name="value"),
            SceneStateField("two", int, attribute_name="value"),
        )

    class UpdateWithoutEditable(SceneObject):
        __scene_state_namespace__ = "test.update.without.editable"
        __scene_state_fields__ = (SceneStateField("value", int, update=lambda owner, value: None),)

    class InvalidEditable(SceneObject):
        __scene_state_namespace__ = "test.invalid.editable"
        __scene_state_fields__ = (SceneStateField("value", int, editable=invalid_editable),)

    class InvalidUpdate(SceneObject):
        __scene_state_namespace__ = "test.invalid.update"
        __scene_state_fields__ = (SceneStateField("value", int, editable=True, update=invalid_update),)

    with pytest.raises(SceneStateError, match="default and be required"):
        InvalidDefault.scene_state_fields()
    with pytest.raises(SceneStateError, match="undeclared default"):
        InvalidOmission.scene_state_fields()
    with pytest.raises(SceneStateError, match="Duplicate scene-state adapter attribute"):
        DuplicateAttribute.scene_state_fields()
    with pytest.raises(SceneStateError, match="cannot define update unless editable"):
        UpdateWithoutEditable.scene_state_fields()
    with pytest.raises(SceneStateError, match="Invalid editable flag"):
        InvalidEditable.scene_state_fields()
    with pytest.raises(SceneStateError, match="Invalid update callback"):
        InvalidUpdate.scene_state_fields()


def test_editable_attribute_declarations_compose_state_and_non_state_fields():
    def update_replaced(owner, value):
        owner.replaced = value

    class BaseObject(SceneObject):
        __editable_attributes__ = {
            "first": None,
            "replaced": None,
        }

        __scene_state_namespace__ = "test.editable.base"
        __scene_state_fields__ = (SceneStateField("state", int, required=False, editable=True),)

    class DerivedObject(BaseObject):
        __editable_attributes__ = {
            "replaced": update_replaced,
            "last": None,
        }

        __scene_state_namespace__ = "test.editable.derived"
        __scene_state_fields__ = (SceneStateField("derived_state", int, required=False, editable=True),)

    attributes = DerivedObject.editable_attributes()

    assert list(attributes) == ["name", "opacity", "show", "color", "first", "replaced", "state", "last", "derived_state"]
    assert attributes["replaced"] is update_replaced
    assert attributes["state"] is None
    with pytest.raises(TypeError):
        mutable_attributes: Any = attributes
        mutable_attributes["extra"] = None


def test_editable_attribute_declarations_are_fully_validated():
    class InvalidContainer(SceneObject):
        __editable_attributes__ = ()

    class InvalidName(SceneObject):
        __editable_attributes__ = {1: None}

    class EmptyName(SceneObject):
        __editable_attributes__ = {"": None}

    class InvalidUpdate(SceneObject):
        __editable_attributes__ = {"value": "invalid"}

    class DuplicateStateField(SceneObject):
        __editable_attributes__ = {"value": None}
        __scene_state_namespace__ = "test.editable.duplicate"
        __scene_state_fields__ = (SceneStateField("value", int, required=False, editable=True),)

    with pytest.raises(TypeError, match="InvalidContainer.*mapping"):
        InvalidContainer.editable_attributes()
    with pytest.raises(TypeError, match="names.*strings"):
        InvalidName.editable_attributes()
    with pytest.raises(ValueError, match="cannot be empty"):
        EmptyName.editable_attributes()
    with pytest.raises(TypeError, match="update.*callable or None"):
        InvalidUpdate.editable_attributes()
    with pytest.raises(SceneStateError, match="duplicates"):
        DuplicateStateField.editable_attributes()


def test_update_editable_attribute_uses_default_and_declared_data_mutation():
    calls = []

    def update_value(owner, value):
        calls.append((owner, value))
        owner.value = value * 2

    def reject_value(owner, value):
        raise ValueError("rejected")

    class EditableObject(SceneObject):
        __editable_attributes__ = {
            "name": None,
        }
        __scene_state_namespace__ = "test.editable.update"
        __scene_state_fields__ = (
            SceneStateField("value", (int, float), required=False, editable=True, update=update_value),
            SceneStateField("rejected", (int, float), required=False, editable=True, update=reject_value),
        )

        def __init__(self):
            super().__init__()
            self.value = 1
            self.rejected = 2

    sceneobject = EditableObject()
    sceneobject.update_editable_attribute("name", "Updated")
    sceneobject.update_editable_attribute("value", 3)

    assert sceneobject.name == "Updated"
    assert sceneobject.value == 6
    assert calls == [(sceneobject, 3)]
    with pytest.raises(ValueError, match="rejected"):
        sceneobject.update_editable_attribute("rejected", 4)
    assert sceneobject.rejected == 2
    sceneobject.update_editable_attribute("show", False)
    sceneobject.update_editable_attribute("color", "#ff0000")
    assert sceneobject.show is False
    assert sceneobject.color == Color.red()
    with pytest.raises(KeyError, match="not editable: transformation"):
        sceneobject.update_editable_attribute("transformation", None)


def test_builtin_editable_attributes_match_stable_object_state():
    assert list(SceneObject.editable_attributes()) == ["name", "opacity", "show", "color"]
    assert list(GeometryObject.editable_attributes()) == [
        "name",
        "opacity",
        "show",
        "color",
        "show_points",
        "show_lines",
        "show_surfaces",
        "pointcolor",
        "linecolor",
        "surfacecolor",
        "pointsize",
        "linewidth",
    ]
    geometry = GeometryObject()
    geometry.update_editable_attribute("linewidth", 2)
    assert GeometryObject.from_jsonstring(geometry.to_jsonstring()).linewidth == 2
    assert "linewidth" not in ShapeObject.editable_attributes()
    assert list(MeshObject.editable_attributes()) == [
        "name",
        "opacity",
        "show",
        "color",
        "show_vertices",
        "show_edges",
        "show_faces",
        "vertexkeys",
        "edgekeys",
        "facekeys",
        "vertexcolor",
        "edgecolor",
        "facecolor",
        "edgewidth",
        "vertexsize",
    ]
    assert list(GraphObject.editable_attributes()) == [
        "name",
        "opacity",
        "show",
        "color",
        "show_nodes",
        "show_edges",
        "nodekeys",
        "edgekeys",
        "nodecolor",
        "edgecolor",
        "edgewidth",
        "nodesize",
    ]
    assert list(ShapeObject.editable_attributes())[-2:] == ["uresolution", "vresolution"]
    assert list(SurfaceObject.editable_attributes())[-2:] == ["uresolution", "vresolution"]
    assert "hide_coplanaredges" not in MeshObject.editable_attributes()
    assert {"show_vertices", "vertexkeys", "show_cells", "cellkeys", "cellcolor"} <= VolMeshObject.editable_attributes().keys()
    assert "__editable_attributes__" not in GeometryObject.__dict__
    assert "__editable_attributes__" not in MeshObject.__dict__
    assert "__editable_attributes__" not in GraphObject.__dict__


@pytest.mark.parametrize("shape", [Cone(1, 2), Cylinder(1, 2), Sphere(1), Torus(2, 1), Capsule(1, 2)])
def test_shape_object_u_resolution_updates_atomically(shape):
    sceneobject = ShapeObject(item=shape)

    sceneobject.update_editable_attribute("uresolution", 24)

    assert sceneobject.uresolution == 24
    assert sceneobject.item is shape
    for value in (True, 3.5, 2):
        with pytest.raises((TypeError, ValueError)):
            sceneobject.update_editable_attribute("uresolution", value)
        assert sceneobject.uresolution == 24


@pytest.mark.parametrize("shape", [Sphere(1), Torus(2, 1)])
def test_shape_object_v_resolution_updates_atomically(shape):
    sceneobject = ShapeObject(item=shape)

    sceneobject.update_editable_attribute("vresolution", 24)

    assert sceneobject.vresolution == 24
    for value in (False, 3.5, 2):
        with pytest.raises((TypeError, ValueError)):
            sceneobject.update_editable_attribute("vresolution", value)
        assert sceneobject.vresolution == 24


def test_capsule_v_resolution_requires_an_even_value_at_least_four():
    sceneobject = ShapeObject(item=Capsule(1, 2))

    sceneobject.update_editable_attribute("vresolution", 24)

    for value in (True, 4.5, 2, 5):
        with pytest.raises((TypeError, ValueError)):
            sceneobject.update_editable_attribute("vresolution", value)
        assert sceneobject.vresolution == 24


@pytest.mark.parametrize(
    ("shape", "axis"),
    [(Box(), "uresolution"), (Box(), "vresolution"), (Shape(), "uresolution"), (Shape(), "vresolution"), (Cone(1, 2), "vresolution"), (Cylinder(1, 2), "vresolution")],
)
def test_shape_object_rejects_resolution_axes_unused_by_the_producer(shape, axis):
    sceneobject = ShapeObject(item=shape)

    with pytest.raises(ValueError, match=f"does not use {axis[0].upper()} resolution"):
        sceneobject.update_editable_attribute(axis, 24)

    assert getattr(sceneobject, axis) == 16


@pytest.mark.parametrize("axis", ["uresolution", "vresolution"])
def test_surface_object_resolution_updates_atomically(axis):
    surface = PlanarSurface()
    sceneobject = SurfaceObject(item=surface)

    sceneobject.update_editable_attribute(axis, 24)

    assert getattr(sceneobject, axis) == 24
    assert sceneobject.item is surface
    for value in (True, 3.5, 0):
        with pytest.raises((TypeError, ValueError)):
            sceneobject.update_editable_attribute(axis, value)
        assert getattr(sceneobject, axis) == 24


def test_editable_attribute_declarations_are_runtime_only_and_graphics_free():
    sceneobject = GeometryObject()

    assert "editable" not in sceneobject.__data__
    assert "update" not in sceneobject.__data__

    code = "import sys; import compas.scene; assert 'PySide6' not in sys.modules; assert 'OpenGL' not in sys.modules"
    subprocess.run([sys.executable, "-c", code], check=True)


def test_sceneobject_discovery_is_not_inferred_from_registry_emptiness(monkeypatch):
    class Item(Data):
        pass

    class ItemObject(SceneObject):
        pass

    original = dict(SCENEOBJECT_TYPES)
    discovered = scene_context._SCENEOBJECTS_DISCOVERED
    SCENEOBJECT_TYPES.clear()
    SCENEOBJECT_TYPES[Box] = GeometryObject
    scene_context._SCENEOBJECTS_DISCOVERED = False

    def discover():
        SCENEOBJECT_TYPES[Item] = ItemObject

    monkeypatch.setattr(scene_context, "register_scene_objects", discover)
    try:
        assert get_sceneobject_cls(Item()) is ItemObject
    finally:
        SCENEOBJECT_TYPES.clear()
        SCENEOBJECT_TYPES.update(original)
        scene_context._SCENEOBJECTS_DISCOVERED = discovered


def test_scene_add_object_at_index_preserves_sibling_order_and_identity():
    scene = Scene()
    group = scene.add_group("Assembly")
    first = group.add(Point(0, 0, 0))
    item = Point(1, 0, 0)
    middle = group.add(item)
    last = group.add(Point(2, 0, 0))
    scene.remove(middle)

    assert scene.add_object(middle, parent=group, index=1) is middle
    assert group.children == (first, middle, last)
    assert scene.object(middle.guid) is middle
    assert scene.item_store[item.guid] is item


def _draw_nothing(scene, sceneobject, runtime):
    return []


def test_a_single_registered_context_is_detected_without_a_detector(operation_registry):
    register_scene_operation("Only", SceneObject, "draw", _draw_nothing)

    assert detect_current_context() == "Only"
    assert Scene().context == "Only"


def test_detectors_select_the_running_context_among_several(operation_registry):
    running = {"Host": True, "Plugin": False}
    for context in running:
        register_scene_operation(context, SceneObject, "draw", _draw_nothing)
        register_scene_context_detector(context, lambda context=context: running[context])

    assert detect_current_context() == "Host"
    assert Scene().context == "Host"

    running.update(Host=False, Plugin=True)
    assert detect_current_context() == "Plugin"


@pytest.mark.parametrize("running", [(True, True), (False, False)])
def test_ambiguous_or_inactive_contexts_are_not_detected(operation_registry, running):
    for context, active in zip(("A", "B"), running):
        register_scene_operation(context, SceneObject, "draw", _draw_nothing)
        register_scene_context_detector(context, lambda active=active: active)

    assert detect_current_context() is None
    assert Scene().context is None


def test_contexts_without_a_detector_are_not_detected_among_several(operation_registry):
    register_scene_operation("Detected", SceneObject, "draw", _draw_nothing)
    register_scene_operation("Undetected", SceneObject, "draw", _draw_nothing)
    register_scene_context_detector("Detected", lambda: True)

    assert detect_current_context() == "Detected"


def test_a_context_accepts_only_one_detector(operation_registry):
    def detector():
        return True

    register_scene_context_detector("A", detector)
    register_scene_context_detector("A", detector)
    with pytest.raises(ValueError, match="already registered"):
        register_scene_context_detector("A", lambda: True)
    with pytest.raises(ValueError, match="non-empty"):
        register_scene_context_detector("", detector)


def test_an_item_shared_by_objects_stays_bound_until_the_last_one_is_removed():
    box = Box(1.0)
    scene = Scene(_detect_context=False)
    first = scene.add_object(SceneObject(item=box, name="first"))
    second = scene.add_object(SceneObject(item=box, name="second"))
    scene.remove(first)
    assert box.guid in scene.item_store
    scene.remove(second)
    assert box.guid not in scene.item_store
    with pytest.raises(KeyError):
        scene.bind(box)


def test_a_failed_bind_leaves_no_reference_behind():
    scene = Scene(_detect_context=False)
    box = Box(1.0)
    scene.add_object(SceneObject(item=box, name="box"))
    impostor = Box(2.0)
    impostor._guid = box.guid
    with pytest.raises(ValueError):
        scene.add_object(SceneObject(item=impostor, name="impostor"))
    assert scene._object_item_references == {box.guid: 1}


def test_replacing_an_item_moves_its_reference():
    scene = Scene(_detect_context=False)
    old, new = Box(1.0), Box(2.0)
    obj = scene.add_object(SceneObject(item=old, name="box"))
    scene.replace_item(obj, new)
    assert scene._object_item_references == {new.guid: 1}
    assert old.guid not in scene.item_store


@pytest.mark.parametrize(("item_type", "alias"), [(Mesh, "mesh"), (Graph, "graph"), (VolMesh, "volmesh")])
def test_scene_item_alias_assignment_is_deprecated(item_type, alias):
    scene = Scene()
    original, replacement = item_type(), item_type()
    placement = Translation.from_vector([1, 2, 3])
    obj = scene.add(original, transformation=placement)

    scene.replace_item(obj, replacement)
    assert getattr(obj, alias) is obj.item is replacement
    assert obj.transformation == placement

    with pytest.warns(DeprecationWarning, match=r"Scene\.replace_item"):
        setattr(obj, alias, original)
    assert getattr(obj, alias) is obj.item is original
    assert obj.transformation is None


def test_scene_node_finds_an_existing_child_through_its_parent():
    from uuid import uuid4

    from compas.scene import SceneNode

    parent, child = SceneNode(uuid4()), SceneNode(uuid4())
    assert parent.add(child) is child
    assert parent.add(child) is child
    assert tuple(parent.children) == (child,)
    assert parent._has_child(child) and not child._has_child(parent)
