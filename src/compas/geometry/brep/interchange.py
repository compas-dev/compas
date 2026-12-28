"""Plain JSON interchange for boundary representations."""

from collections.abc import Generator
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Literal
from typing import TypedDict
from typing import Union
from typing import cast

from typing_extensions import NotRequired
from typing_extensions import TypeAlias

from compas.plugins import ExtensionPoint
from compas.plugins import PluginConflictError
from compas.plugins import PluginImpl
from compas.plugins import PluginNotInstalledError
from compas.plugins import pluggable
from compas.plugins import plugin_manager

from ._interchange_validation import validate
from .errors import BrepInvalidError

__all__ = ["BrepInterchangeData", "brep_json_context"]

_brep_json_options = ContextVar[tuple[Union[str, None], Union[str, None]]]("brep_json_options", default=(None, None))

_BoundaryRole: TypeAlias = Literal["outer", "inner"]
_EdgeCurveData: TypeAlias = Union["_LineData", "_NurbsCurveData", "_CircleData", "_ArcData"]
_TrimCurveData: TypeAlias = Union["_UVLineData", "_UVNurbsCurveData", "_CircleData", "_ArcData"]
_SurfaceData: TypeAlias = Union["_PlaneData", "_NurbsSurfaceData", "_RoundSurfaceData", "_ConeData", "_TorusData"]
_TrimData: TypeAlias = Union["_RegularTrimData", "_SingularTrimData"]


class _TolerancesData(TypedDict):
    model: float
    uv: float


class _UVLineData(TypedDict):
    type: Literal["line"]
    points: list[list[float]]


class _UVNurbsCurveData(TypedDict):
    type: Literal["nurbs"]
    degree: int
    knots: list[float]
    points: list[list[float]]
    weights: list[float]


class _FrameData(TypedDict):
    point: list[float]
    xaxis: list[float]
    yaxis: list[float]


class _LineGeometry(TypedDict):
    start: list[float]
    end: list[float]


class _LineData(TypedDict):
    type: Literal["line"]
    data: _LineGeometry


class _NurbsCurveGeometry(TypedDict):
    degree: int
    knots: list[float]
    multiplicities: list[int]
    points: list[list[float]]
    weights: list[float]
    is_periodic: bool


class _NurbsCurveData(TypedDict):
    type: Literal["nurbs"]
    data: _NurbsCurveGeometry


class _RoundGeometry(TypedDict):
    radius: float
    frame: _FrameData


class _ArcGeometry(_RoundGeometry):
    start_angle: float
    end_angle: float


class _CircleData(TypedDict):
    type: Literal["circle"]
    data: _RoundGeometry


class _ArcData(TypedDict):
    type: Literal["arc"]
    data: _ArcGeometry


class _PlaneGeometry(TypedDict):
    frame: _FrameData
    xsize: Literal[1]
    ysize: Literal[1]


class _PlaneData(TypedDict):
    type: Literal["plane"]
    data: _PlaneGeometry


class _NurbsSurfaceGeometry(TypedDict):
    degree_u: int
    degree_v: int
    knots_u: list[float]
    knots_v: list[float]
    mults_u: list[int]
    mults_v: list[int]
    control_points: list[list[list[float]]]
    weights: list[list[float]]
    is_periodic_u: bool
    is_periodic_v: bool


class _NurbsSurfaceData(TypedDict):
    type: Literal["nurbs"]
    data: _NurbsSurfaceGeometry


class _RoundSurfaceData(TypedDict):
    type: Literal["sphere", "cylinder"]
    data: _RoundGeometry


class _ConeGeometry(_RoundGeometry):
    height: float


class _ConeData(TypedDict):
    type: Literal["cone"]
    data: _ConeGeometry


class _TorusGeometry(TypedDict):
    radius_axis: float
    radius_pipe: float
    frame: _FrameData


class _TorusData(TypedDict):
    type: Literal["torus"]
    data: _TorusGeometry


class _EdgeData(TypedDict):
    vertices: list[int]
    domain: list[float]
    curve: _EdgeCurveData


class _RegularTrimData(TypedDict):
    edge: int
    reversed: bool
    domain: list[float]
    curve: _TrimCurveData


class _SingularTrimData(TypedDict):
    edge: None
    vertex: int
    domain: list[float]
    curve: _TrimCurveData


class _LoopData(TypedDict):
    role: _BoundaryRole
    trims: list[_TrimData]


class _FaceData(TypedDict):
    surface: _SurfaceData
    uv_bounds: list[list[float]]
    reversed: bool
    loops: list[_LoopData]


class _ShellData(TypedDict):
    role: _BoundaryRole
    faces: list[int]


class _ElementData(TypedDict):
    index: int
    id: str
    attributes_json: NotRequired[str]


class _ElementTables(TypedDict, total=False):
    vertices: list[_ElementData]
    edges: list[_ElementData]
    faces: list[_ElementData]


class _ComponentData(TypedDict):
    kind: Literal["face", "solid"]
    vertices: list[list[float]]
    edges: list[_EdgeData]
    faces: list[_FaceData]
    shells: NotRequired[list[_ShellData]]
    element_data: NotRequired[_ElementTables]


class BrepInterchangeData(TypedDict):
    """Version 1 BRep interchange data consisting of plain JSON values."""

    schema: Literal["compas.brep.interchange"]
    version: Literal[1]
    kind: Literal["face", "solid", "compound"]
    units: str
    tolerances: _TolerancesData
    components: list[_ComponentData]


@contextmanager
def brep_json_context(*, backend: Union[str, None] = None, units: Union[str, None] = None) -> Generator[None, None, None]:
    """Supply a receiving codec or model units for COMPAS BRep JSON.

    Applies to standalone and nested BReps. The writer uses the codec
    that owns the native geometry unless explicitly selected.

    Parameters
    ----------
    backend
        The receiving codec key. With `None`, use the available reader
        with the highest priority. Supply both `backend` and `units` to
        request a specific writer.
    units
        Authoritative model units for all BReps written in the scope. These
        must agree with units carried by the BRep. With `None`, use the
        units carried by each BRep.

    Raises
    ------
    ValueError
        If the backend key or a supplied unit declaration is empty.

    """
    if backend is not None and (not isinstance(backend, str) or not backend):
        raise ValueError("The BRep JSON context requires a nonempty backend key.")
    if units is not None and (not isinstance(units, str) or not units):
        raise ValueError("The BRep JSON context requires a nonempty unit declaration.")
    token = _brep_json_options.set((backend, units))
    try:
        yield
    finally:
        _brep_json_options.reset(token)


def validate_brep_interchange_data(data: object) -> None:
    """Validate plain data without selecting a backend."""
    validate(data)


@pluggable(category="brep-interchange", selector="collect_all")
def writer_backend(native: object) -> Union[str, None]:
    """Return the backend key if this codec owns the native payload."""
    raise NotImplementedError


def _resolve_writer_backend(native: object) -> Union[str, None]:
    owners = {backend for backend in writer_backend(native) if backend is not None}
    if len(owners) > 1:
        raise ValueError(f"Multiple BRep interchange writers claim the native payload: {', '.join(sorted(owners))}.")
    return next(iter(owners), None)


def _select_codec(backend: str, operation: Literal["read", "write"]) -> tuple[ExtensionPoint, PluginImpl]:
    extension_point = ExtensionPoint("https://plugins.compas.dev/", "brep-interchange", f"{backend}.{operation}")
    codec = plugin_manager.select(extension_point)
    if codec is None:
        raise PluginNotInstalledError(f"No BRep interchange {operation} codec is available for backend {backend!r}.")
    return extension_point, codec


def _select_default_reader() -> tuple[ExtensionPoint, PluginImpl]:
    # Named readers carry their own availability requirements and priority.
    readers = [
        (point, codec)
        for point in plugin_manager.registry
        if point.domain == "https://plugins.compas.dev/" and point.category == "brep-interchange" and point.name.endswith(".read")
        for codec in plugin_manager.collect(point)
    ]
    if not readers:
        raise PluginNotInstalledError("No BRep interchange reader is available.")
    priority = max(codec.priority for _, codec in readers)
    matches = [(point, codec) for point, codec in readers if codec.priority == priority]
    if len(matches) > 1:
        names = ", ".join(sorted(codec.id for _, codec in matches))
        raise PluginConflictError(f"Multiple BRep interchange readers have priority {priority}: {names}.")
    return matches[0]


def _read_interchange_data(data: object, *, backend: Union[str, None]) -> object:
    validate_brep_interchange_data(data)
    extension_point, codec = _select_default_reader() if backend is None else _select_codec(backend, "read")
    plugin_manager.validate_call(codec, extension_point, data)
    native = codec.method(data)
    if native is None:
        raise BrepInvalidError(f"The {extension_point.name!r} BRep interchange codec did not reconstruct a native object.")
    return native


def _write_interchange_data(native: object, *, backend: str, units: str) -> BrepInterchangeData:
    if not isinstance(units, str) or not units:
        raise ValueError("BRep interchange requires a nonempty model unit declaration.")
    extension_point, codec = _select_codec(backend, "write")
    plugin_manager.validate_call(codec, extension_point, native, units=units)
    data = codec.method(native, units=units)
    validate_brep_interchange_data(data)
    payload = cast(BrepInterchangeData, data)
    if payload["units"] != units:
        raise ValueError(f"BRep interchange codec declared {payload['units']!r} instead of {units!r}.")
    return payload
