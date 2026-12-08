import pytest

from compas.geometry import PlanarRegion
from compas.geometry import Pointcloud
from compas.geometry import Polyhedron
from compas.scene import PlanarRegionObject
from compas.scene import PointcloudObject
from compas.scene import PolyhedronObject
from compas.scene import Scene


@pytest.mark.parametrize(
    ("item", "object_type", "settings"),
    [
        (PlanarRegion([[0, 0, 0], [4, 0, 0], [0, 4, 0]]), PlanarRegionObject, {"show_fill": False, "boundary_width": 3.0}),
        (Polyhedron.from_platonicsolid(6), PolyhedronObject, {"show_edges": True, "edge_keys": [(0, 1)]}),
        (Pointcloud([[0, 0, 0], [1, 1, 1]]), PointcloudObject, {"show_points": False, "point_size": 8.0}),
    ],
)
def test_geometry_binding_and_display_settings_round_trip(item, object_type, settings):
    scene = Scene()
    first = scene.add(item, **settings)
    second = scene.add(item, parent=first)
    assert isinstance(first, object_type)
    assert first.item is second.item is item

    restored = Scene.from_jsonstring(scene.to_jsonstring())
    restored.bind(item)
    first_restored, second_restored = restored.objects
    assert type(first_restored) is type(second_restored) is object_type
    assert second_restored.parent is first_restored
    assert first_restored.item is second_restored.item is item
    assert {key: getattr(first_restored, key) for key in settings} == settings
    assert settings.keys() <= first_restored.editable_attributes().keys()
