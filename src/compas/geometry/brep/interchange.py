"""Plain JSON interchange for boundary representations."""

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Literal
from typing import NotRequired
from typing import TypedDict
from typing import cast

from compas.plugins import ExtensionPoint
from compas.plugins import PluginImpl
from compas.plugins import PluginNotInstalledError
from compas.plugins import pluggable
from compas.plugins import plugin_manager

from ._interchange_validation import validate
from .errors import BrepInvalidError

__all__ = ["BrepInterchangeData", "brep_json_context"]

_brep_json_options = ContextVar[tuple[str | None, str | None]]("brep_json_options", default=(None, None))

type _BoundaryRole = Literal["outer", "inner"]
type _CurveData = _LineData | _NurbsCurveData
type _TrimData = _RegularTrimData | _SingularTrimData


class _TolerancesData(TypedDict):
    model: float
    uv: float


class _LineData(TypedDict):
    type: Literal["line"]
    points: list[list[float]]


class _NurbsCurveData(TypedDict):
    type: Literal["nurbs"]
    degree: int
    knots: list[float]
    points: list[list[float]]
    weights: list[float]


class _PlaneData(TypedDict):
    type: Literal["plane"]
    origin: list[float]
    xaxis: list[float]
    yaxis: list[float]


class _NurbsSurfaceData(TypedDict):
    type: Literal["nurbs"]
    degrees: list[int]
    knots: list[list[float]]
    points: list[list[list[float]]]
    weights: list[list[float]]
    periodic: list[bool]


class _EdgeData(TypedDict):
    vertices: list[int]
    domain: list[float]
    curve: _CurveData


class _RegularTrimData(TypedDict):
    edge: int
    reversed: bool
    domain: list[float]
    curve: _CurveData


class _SingularTrimData(TypedDict):
    edge: None
    vertex: int
    domain: list[float]
    curve: _CurveData


class _LoopData(TypedDict):
    role: _BoundaryRole
    trims: list[_TrimData]


class _FaceData(TypedDict):
    surface: _PlaneData | _NurbsSurfaceData
    uv_bounds: list[list[float]]
    reversed: bool
    loops: list[_LoopData]


class _ShellData(TypedDict):
    role: _BoundaryRole
    faces: list[int]


class _ComponentData(TypedDict):
    kind: Literal["face", "solid"]
    vertices: list[list[float]]
    edges: list[_EdgeData]
    faces: list[_FaceData]
    shells: NotRequired[list[_ShellData]]


class BrepInterchangeData(TypedDict):
    """Version 1 BRep interchange data consisting of plain JSON values."""

    schema: Literal["compas.brep.interchange"]
    version: Literal[1]
    kind: Literal["face", "solid", "compound"]
    units: str
    tolerances: _TolerancesData
    components: list[_ComponentData]


@contextmanager
def brep_json_context(*, backend: str | None = None, units: str | None = None) -> Iterator[None]:
    """Supply a receiving codec or model units for COMPAS BRep JSON.

    Applies to standalone and nested BReps. The default writer uses the
    native geometry's codec when the units are known and supported.

    Parameters
    ----------
    backend
        The receiving codec key for reading shared BRep payloads. Supply
        both `backend` and `units` to request a specific writer and
        require the shared format.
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
def writer_backend(native: object) -> str | None:
    """Return the backend key if this codec owns the native payload."""
    raise NotImplementedError


def _resolve_writer_backend(native: object) -> str | None:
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


def _read_interchange_data(data: object, *, backend: str) -> object:
    validate_brep_interchange_data(data)
    extension_point, codec = _select_codec(backend, "read")
    plugin_manager.validate_call(codec, extension_point, data)
    native = codec.method(data)
    if native is None:
        raise BrepInvalidError(f"The {backend!r} BRep interchange codec did not reconstruct a native object.")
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
