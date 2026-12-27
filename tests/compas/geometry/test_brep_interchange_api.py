import json
from importlib.resources import files
from types import ModuleType

import pytest

import compas
import compas.geometry.brep.interchange as interchange
import compas.plugins as plugins
from compas.datastructures import Graph
from compas.geometry import Brep
from compas.geometry import BrepEdge
from compas.geometry import BrepFace
from compas.geometry import BrepInterchangeData
from compas.geometry import BrepInvalidError
from compas.geometry import BrepVertex
from compas.geometry import Frame
from compas.geometry import Line
from compas.geometry import PlanarSurface
from compas.geometry import brep_json_context
from compas.plugins import PluginManager
from compas.plugins import PluginNotInstalledError
from compas.plugins import PluginValidationError
from compas.plugins import plugin


@pytest.fixture
def face_data() -> BrepInterchangeData:
    vertices = [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]]
    endpoints = [(0, 1), (1, 2), (2, 0)]
    return {
        "schema": "compas.brep.interchange",
        "version": 1,
        "kind": "face",
        "units": "mm",
        "tolerances": {"model": 1e-7, "uv": 1e-7},
        "components": [
            {
                "kind": "face",
                "vertices": vertices,
                "edges": [
                    {"vertices": [start, end], "domain": [0, 1], "curve": {"type": "line", "data": Line(vertices[start], vertices[end]).__data__}} for start, end in endpoints
                ],
                "faces": [
                    {
                        "surface": {"type": "plane", "data": PlanarSurface(1, 1, frame=Frame.worldXY()).__data__},
                        "uv_bounds": [[0, 1], [0, 1]],
                        "reversed": False,
                        "loops": [
                            {
                                "role": "outer",
                                "trims": [
                                    {
                                        "edge": index,
                                        "reversed": False,
                                        "domain": [0, 1],
                                        "curve": {"type": "line", "points": [vertices[start][:2], vertices[end][:2]]},
                                    }
                                    for index, (start, end) in enumerate(endpoints)
                                ],
                            }
                        ],
                    }
                ],
            }
        ],
    }


@pytest.fixture
def manager(monkeypatch):
    manager = PluginManager(entry_points_provider=lambda **_: [])
    monkeypatch.setattr(interchange, "plugin_manager", manager)
    monkeypatch.setattr(plugins, "plugin_manager", manager)
    return manager


def _register(manager, name, callback, *, priority=0, module_name=None):
    module = ModuleType(module_name or f"test_{name}")
    setattr(module, "codec", plugin(category="brep-interchange", pluggable_name=name, priority=priority)(callback))
    manager.register_module(module)


def test_explicit_writer_and_reader_preserve_the_native_payload(manager, face_data):
    native_rhino = object()
    native_occ = object()

    def write(native, *, units):
        assert native is native_rhino
        assert units == "mm"
        return face_data

    def read(data):
        assert data == face_data
        return native_occ

    def wrong_codec(*args, **kwargs):
        pytest.fail("The explicitly selected codec must receive the call")

    _register(manager, "rhino.write", write)
    _register(manager, "occ.read", read)
    _register(manager, "occ.write", wrong_codec, priority=10)
    _register(manager, "rhino.read", wrong_codec, priority=10)

    class CustomBrep(Brep):
        pass

    data = Brep(native_brep=native_rhino).to_interchange_data(backend="rhino", units="mm")
    made = CustomBrep.from_interchange_data(json.loads(json.dumps(data, allow_nan=False)), backend="occ")
    assert type(made) is CustomBrep
    assert made.native_brep is native_occ


def test_missing_backend_names_the_requested_codec(manager, face_data):
    _register(manager, "rhino.read", lambda data: object())
    with pytest.raises(PluginNotInstalledError, match="reader|read.*occ"):
        Brep.from_interchange_data(face_data, backend="occ")
    with pytest.raises(PluginNotInstalledError, match="writer|write.*occ"):
        Brep().to_interchange_data(backend="occ", units="mm")


def test_malformed_data_fails_before_plugin_selection(monkeypatch, face_data):
    face_data["components"][0]["edges"][0]["vertices"][1] = 10

    def select(extension_point):
        pytest.fail("Malformed data must fail before backend selection")

    monkeypatch.setattr(interchange.plugin_manager, "select", select)
    with pytest.raises(ValueError, match=r"edges\[0\]\.vertices\[1\].*index out of range"):
        Brep.from_interchange_data(face_data, backend="occ")


@pytest.mark.parametrize("units", ["cm", ""])
def test_writer_cannot_change_units(manager, face_data, units):
    _register(manager, "occ.write", lambda native, *, units: face_data)
    with pytest.raises(ValueError, match="units|unit|declared"):
        Brep().to_interchange_data(backend="occ", units=units)


def test_invalid_codec_output_is_rejected(manager, face_data):
    face_data["tolerances"]["uv"] = float("nan")
    _register(manager, "occ.write", lambda native, *, units: face_data)
    _register(manager, "rhino.read", lambda data: None)
    with pytest.raises(ValueError, match=r"tolerances\.uv"):
        Brep().to_interchange_data(backend="occ", units="mm")
    face_data["tolerances"]["uv"] = 1e-7
    with pytest.raises(BrepInvalidError, match="native object"):
        Brep.from_interchange_data(face_data, backend="rhino")


def test_codec_signature_is_checked(manager, face_data):
    _register(manager, "occ.write", lambda native: face_data)
    with pytest.raises(PluginValidationError, match="occ"):
        Brep().to_interchange_data(backend="occ", units="mm")


def test_interchange_schema_is_a_packaged_resource():
    resource = files("compas.geometry.brep").joinpath("brep-interchange-v1.schema.json")
    schema = json.loads(resource.read_text(encoding="utf-8"))
    assert schema["$id"] == "urn:compas:brep:interchange:1"


@pytest.mark.parametrize("element_class", [BrepVertex, BrepEdge, BrepFace])
def test_element_attributes_are_mutable_and_independent(element_class):
    first, second = element_class(), element_class()
    first.attributes["analysis"] = {"zones": [1, 3]}
    assert first.attributes == {"analysis": {"zones": [1, 3]}}
    assert second.attributes == {}
    assert first.guid != second.guid


def test_brep_metadata_keeps_compas_envelope_keys_as_attribute_data(manager, face_data):
    attributes = {"analysis": {"dtype": "compas.geometry/Point", "data": [1, 2, 3]}}
    face_data["components"][0]["element_data"] = {
        "faces": [{"index": 0, "id": "9ce80834-27a0-4105-9330-4329fced650e", "attributes_json": json.dumps(attributes)}],
    }
    restored_native = object()

    def read(data):
        record = data["components"][0]["element_data"]["faces"][0]
        assert json.loads(record["attributes_json"]) == attributes
        return restored_native

    _register(manager, "occ.write", lambda native, *, units: face_data)
    _register(manager, "occ.read", read)
    with brep_json_context(backend="occ", units="mm"):
        assert Brep.from_jsonstring(Brep().to_jsonstring()).native_brep is restored_native


@pytest.mark.parametrize(
    ("metadata", "message"),
    [
        ({"faces": [{"index": 1, "id": "9ce80834-27a0-4105-9330-4329fced650e"}]}, "index out of range"),
        ({"faces": [{"index": 0, "id": "face-1"}]}, "canonical UUID"),
        (
            {
                "vertices": [{"index": 0, "id": "9ce80834-27a0-4105-9330-4329fced650e"}],
                "faces": [{"index": 0, "id": "9ce80834-27a0-4105-9330-4329fced650e"}],
            },
            "duplicate element UUID",
        ),
        (
            {"faces": [{"index": 0, "id": "9ce80834-27a0-4105-9330-4329fced650e", "attributes_json": '{"zones": [1e999]}'}]},
            "finite number",
        ),
        (
            {"faces": [{"index": 0, "id": "9ce80834-27a0-4105-9330-4329fced650e", "attributes_json": "[]"}]},
            "expected a JSON object",
        ),
    ],
)
def test_invalid_element_metadata_is_rejected(face_data, metadata, message):
    face_data["components"][0]["element_data"] = metadata
    with pytest.raises(ValueError, match=message):
        interchange.validate_brep_interchange_data(face_data)


def test_brep_interchange_compas_json_file(manager, face_data, tmp_path):
    source = Brep(native_brep=object(), name="trimmed face")
    received = object()

    def write(native, *, units):
        assert native is source.native_brep
        assert units == "mm"
        return face_data

    _register(manager, "source.write", write)
    _register(manager, "target.read", lambda data: received)
    path = tmp_path / "brep.json"

    with brep_json_context(backend="source", units="mm"):
        source.to_json(path)
        assert source.__data__ == face_data
        minimal = json.loads(source.to_jsonstring(minimal=True))
    assert minimal == {"dtype": "compas.geometry/Brep", "data": face_data}
    assert json.loads(path.read_text(encoding="utf-8")) == {**minimal, "name": "trimmed face", "guid": str(source.guid)}
    restored = Brep.from_json(path)
    assert restored.native_brep is received
    assert restored.name == source.name
    assert restored.guid == source.guid


def test_default_reader_is_required(manager, face_data):
    with pytest.raises(PluginNotInstalledError, match="No BRep interchange reader"):
        Brep.from_interchange_data(face_data)


@pytest.mark.parametrize("rhino_available", [True, False])
def test_default_reader_respects_priority_and_availability(manager, face_data, rhino_available):
    occ_native = object()
    rhino_native = object()
    _register(manager, "occ.read", lambda data: occ_native, priority=10)
    module = ModuleType("rhino_reader")
    module.read = plugin(
        category="brep-interchange",
        pluggable_name="rhino.read",
        requires=[lambda: rhino_available],
        priority=100,
    )(lambda data: rhino_native)
    manager.register_module(module)

    source = json.dumps({"dtype": "compas.geometry/Brep", "data": face_data})
    expected = rhino_native if rhino_available else occ_native
    assert Brep.from_jsonstring(source).native_brep is expected
    assert Brep.from_interchange_data(face_data).native_brep is expected
    with brep_json_context(backend="occ"):
        assert Brep.from_jsonstring(source).native_brep is occ_native


def test_nested_brep_uses_compas_json_encoder_and_decoder(manager, face_data):
    source = Brep(native_brep=object(), name="node geometry")
    restored_native = object()
    graph = Graph()
    node = graph.add_node(geometry=source)
    other = graph.add_node(label="plain node")
    _register(manager, "source.write", lambda native, *, units: face_data)
    _register(manager, "target.read", lambda data: restored_native)

    with brep_json_context(backend="source", units="mm"):
        content = compas.json_dumps({"owners": [graph]})
    with brep_json_context(backend="target"):
        restored = compas.json_loads(content)["owners"][0]
    brep = restored.node_attribute(node, "geometry")
    assert isinstance(restored, Graph)
    assert isinstance(brep, Brep)
    assert brep.native_brep is restored_native
    assert (brep.guid, brep.name) == (source.guid, source.name)
    assert restored.node_attribute(other, "label") == "plain node"


def test_pre_interchange_payload_is_rejected_before_reconstruction(manager):
    def unexpected_reader(*args):
        pytest.fail("Legacy data must be rejected before reconstruction")

    _register(manager, "test.read", unexpected_reader)
    legacy = {"schema": "compas.brep", "version": 1, "units": None}
    content = json.dumps({"dtype": "compas.geometry/Brep", "data": legacy})
    with brep_json_context(backend="test"), pytest.raises(ValueError, match=r"\$"):
        Brep.from_jsonstring(content)


def test_unsupported_codec_geometry_and_invalid_payload_fail_explicitly(manager, face_data):
    def unsupported(native, *, units):
        raise NotImplementedError("Unsupported surface")

    def unexpected_reader(*args):
        pytest.fail("Invalid data must be rejected before reconstruction")

    _register(manager, "test.write", unsupported)
    _register(manager, "test.read", unexpected_reader)
    face_data["version"] = 99
    content = json.dumps({"dtype": "compas.geometry/Brep", "data": face_data})

    with brep_json_context(backend="test", units="mm"):
        with pytest.raises(NotImplementedError, match="Unsupported surface"):
            Brep().to_jsonstring()
        with pytest.raises(ValueError, match="version"):
            Brep.from_jsonstring(content)
    assert compas.json_loads(json.dumps(face_data)) == face_data


def test_default_writer_uses_native_owner_and_retains_received_units(manager, face_data, tmp_path):
    native = object()
    source = Brep(native_brep=native, units="mm")
    _register(manager, "writer_backend", lambda payload: "source" if payload is native else None)
    _register(manager, "writer_backend", lambda payload: None, priority=10, module_name="unrelated_owner")
    _register(manager, "source.write", lambda native, *, units: face_data)
    _register(manager, "target.read", lambda data: native)
    path = tmp_path / "default.json"

    source.to_json(path)
    assert json.loads(path.read_text())["data"] == face_data
    with brep_json_context(backend="target"):
        restored = Brep.from_json(path)
        assert json.loads(restored.to_jsonstring())["data"] == face_data
    assert (restored.native_brep, restored.units) == (native, "mm")


def test_document_units_enable_default_writer_and_conflicting_units_raise(manager, face_data):
    _register(manager, "writer_backend", lambda native: "source")
    _register(manager, "source.write", lambda native, *, units: face_data)
    source = Brep()
    with brep_json_context(units="mm"):
        assert json.loads(compas.json_dumps({"breps": [source]}))["breps"][0]["data"] == face_data
    assert source.units is None
    source.units = "cm"
    with brep_json_context(units="mm"), pytest.raises(ValueError, match="conflict"):
        source.to_jsonstring()
    with pytest.raises(ValueError, match="conflict"):
        source.to_interchange_data(backend="source", units="mm")


def test_nested_default_write_preserves_per_object_units(manager, face_data):
    _register(manager, "writer_backend", lambda native: "source")
    _register(manager, "source.write", lambda native, *, units: {**face_data, "units": units})
    _register(manager, "target.read", lambda data: object())
    source = {"breps": [Brep(units="mm"), Brep(units="cm")]}

    content = compas.json_dumps(source)
    with brep_json_context(backend="target"):
        restored = compas.json_loads(content)
    assert [brep.units for brep in restored["breps"]] == ["mm", "cm"]


def test_default_writer_requires_model_units(manager):
    def unexpected_writer(*args, **kwargs):
        pytest.fail("A writer cannot assume units")

    _register(manager, "writer_backend", lambda native: "test")
    _register(manager, "test.write", unexpected_writer)
    with pytest.raises(ValueError, match="Declare model units"):
        Brep().to_jsonstring()


def test_default_writer_requires_native_owner(manager):
    with pytest.raises(PluginNotInstalledError, match="claims the native payload"):
        Brep(units="mm").to_jsonstring()


def test_default_writer_requires_available_codec(manager):
    _register(manager, "writer_backend", lambda native: "missing")
    with pytest.raises(PluginNotInstalledError, match="write.*missing"):
        Brep(units="mm").to_jsonstring()


def test_ambiguous_owner_and_invalid_codec_state_fail_explicitly(manager, face_data):
    _register(manager, "writer_backend", lambda native: "first")
    _register(manager, "writer_backend", lambda native: "second", priority=10, module_name="another_owner")
    source = Brep(units="mm")
    with pytest.raises(ValueError, match="Multiple BRep interchange writers"):
        source.to_jsonstring()
    manager.reset()
    _register(manager, "writer_backend", lambda native: "first")
    face_data["tolerances"]["model"] = -1
    _register(manager, "first.write", lambda native, *, units: face_data)
    with pytest.raises(ValueError, match=r"tolerances\.model"):
        source.to_jsonstring()
