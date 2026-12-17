from types import SimpleNamespace

import pytest  # pyright: ignore[reportMissingImports]

import compas.plugins
from compas.geometry import Brep
from compas.geometry import Polygon
from compas.plugins import PluginNotInstalledError


@pytest.fixture
def plugins(monkeypatch):
    implementations = {}

    def select(extension_point):
        method = implementations.get(extension_point.name)
        if method is None:
            return None
        return SimpleNamespace(id="tests.fake_brep_operation", method=method)

    monkeypatch.setattr(compas.plugins.plugin_manager, "select", select)
    return implementations


def test_from_polygon_dispatches_polygon_and_holes(plugins):
    expected = Brep()
    polygon = Polygon([[0, 0, 0], [4, 0, 0], [4, 4, 0], [0, 4, 0]])
    hole = Polygon([[1, 1, 0], [1, 2, 0], [2, 2, 0], [2, 1, 0]])
    calls = []

    def from_polygon(polygon, holes):
        calls.append((polygon, holes))
        return expected

    plugins["from_polygon"] = from_polygon

    assert Brep.from_polygon(polygon, holes=[hole]) is expected
    assert Brep.from_polygon(polygon) is expected
    assert calls == [(polygon, [hole]), (polygon, ())]


def test_distance_to_brep_dispatches_both_breps(plugins):
    a = Brep()
    b = Brep()
    calls = []

    def brep_distance(brep_a, brep_b):
        calls.append((brep_a, brep_b))
        return 0.5

    plugins["brep_distance"] = brep_distance

    assert a.distance_to_brep(b) == 0.5
    assert calls == [(a, b)]


def test_new_operations_require_a_backend(plugins):
    with pytest.raises(PluginNotInstalledError):
        Brep.from_polygon(Polygon([[0, 0, 0], [1, 0, 0], [1, 1, 0]]))
    with pytest.raises(PluginNotInstalledError):
        Brep().distance_to_brep(Brep())
