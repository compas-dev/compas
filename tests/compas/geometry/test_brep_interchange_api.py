import json
from importlib.resources import files
from types import ModuleType

import pytest

import compas
import compas.geometry.brep.brep as brep_module
import compas.geometry.brep.interchange as interchange
import compas.plugins as plugins
from compas.datastructures import Graph
from compas.geometry import Brep
from compas.geometry import BrepInterchangeData
from compas.geometry import BrepInvalidError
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
                "edges": [{"vertices": [start, end], "domain": [0, 1], "curve": {"type": "line", "points": [vertices[start], vertices[end]]}} for start, end in endpoints],
                "faces": [
                    {
                        "surface": {"type": "plane", "origin": [0, 0, 0], "xaxis": [1, 0, 0], "yaxis": [0, 1, 0]},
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
        minimal = json.loads(source.to_jsonstring(minimal=True))
    assert minimal == {"dtype": "compas.geometry/Brep", "data": face_data}
    assert json.loads(path.read_text(encoding="utf-8")) == {**minimal, "name": "trimmed face", "guid": str(source.guid)}
    with pytest.raises(ValueError, match="Select a BRep JSON reader"):
        Brep.from_json(path)
    with brep_json_context(backend="target"):
        restored = Brep.from_json(path)
    assert restored.native_brep is received
    assert restored.name == source.name
    assert restored.guid == source.guid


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


def test_legacy_brep_json_remains_default_and_is_read_in_a_scope(monkeypatch, manager, face_data):
    legacy = {"schema": "compas.brep", "version": 1}
    native = object()
    monkeypatch.setattr(brep_module, "brep_to_data", lambda brep: legacy)

    def rebuild(brep, data):
        assert data == legacy
        brep._native_brep = native

    monkeypatch.setattr(brep_module, "brep_rebuild", rebuild)
    _register(manager, "test.write", lambda native, *, units: face_data)
    source = Brep(native_brep=native)
    baseline = source.to_jsonstring()
    assert json.loads(baseline)["data"] == legacy
    with brep_json_context(backend="test", units="mm"):
        assert source.__data__ == legacy
        assert json.loads(source.to_jsonstring())["data"] == face_data
        assert Brep.from_jsonstring(baseline).native_brep is native
        with brep_json_context(backend="read-only"):
            assert source.to_jsonstring() == baseline
        assert json.loads(source.to_jsonstring())["data"] == face_data
    assert source.to_jsonstring() == baseline


def test_invalid_shared_payload_and_unsupported_writer_do_not_fall_back(manager, face_data, monkeypatch):
    def unexpected_legacy(*args):
        pytest.fail("Opted-in interchange must fail explicitly")

    def unsupported(native, *, units):
        raise NotImplementedError("Unsupported surface")

    monkeypatch.setattr(brep_module, "brep_to_data", unexpected_legacy)
    monkeypatch.setattr(brep_module, "brep_rebuild", unexpected_legacy)
    _register(manager, "test.write", unsupported)
    _register(manager, "test.read", unexpected_legacy)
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


def test_nested_default_write_can_mix_shared_and_legacy_units(manager, monkeypatch, face_data):
    shared = Brep(units="mm")
    fallback = Brep(units="cm")
    legacy = {"schema": "compas.brep", "version": 1, "units": None}
    monkeypatch.setattr(brep_module, "brep_to_data", lambda brep: legacy)
    _register(manager, "writer_backend", lambda native: "source")

    def write(native, *, units):
        if units == "mm":
            return face_data
        raise NotImplementedError("Unsupported units")

    _register(manager, "source.write", write)
    shared_json, fallback_json = json.loads(compas.json_dumps({"breps": [shared, fallback]}))["breps"]
    assert shared_json["data"] == face_data
    assert fallback_json["data"] == {**legacy, "units": "cm"}
    assert legacy["units"] is None


@pytest.mark.parametrize("reason", ["unknown units", "unknown backend", "unavailable codec", "unsupported geometry"])
def test_legacy_fallback_for_unavailable_interchange(manager, monkeypatch, reason):
    legacy = {"schema": "compas.brep", "version": 1}
    monkeypatch.setattr(brep_module, "brep_to_data", lambda brep: legacy)
    if reason != "unknown backend":
        _register(manager, "writer_backend", lambda native: "source")
    if reason in {"unknown units", "unsupported geometry"}:

        def unsupported(native, *, units):
            if reason == "unknown units":
                pytest.fail("A writer cannot assume units")
            raise NotImplementedError("Unsupported geometry")

        _register(manager, "source.write", unsupported)
    source = Brep(units=None if reason == "unknown units" else "mm")
    assert json.loads(source.to_jsonstring())["data"] == legacy


def test_ambiguous_owner_and_invalid_codec_state_fail_explicitly(manager, monkeypatch, face_data):
    def unexpected_legacy(*args):
        pytest.fail("Invalid writer state must not fall back to legacy")

    monkeypatch.setattr(brep_module, "brep_to_data", unexpected_legacy)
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
