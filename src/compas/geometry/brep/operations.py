"""Pluggable operations for the backend-neutral Brep wrapper."""

from collections.abc import Sequence
from functools import wraps
from math import isfinite
from numbers import Real
from os import PathLike
from typing import TYPE_CHECKING
from typing import Any
from typing import Literal
from typing import Protocol
from typing import Union

from compas.plugins import PluginNotInstalledError
from compas.plugins import pluggable

if TYPE_CHECKING:
    from compas.datastructures import Mesh
    from compas.geometry import Box
    from compas.geometry import Cone
    from compas.geometry import Curve
    from compas.geometry import Cylinder
    from compas.geometry import Frame
    from compas.geometry import Plane
    from compas.geometry import Point
    from compas.geometry import Polygon
    from compas.geometry import Polyline
    from compas.geometry import Sphere
    from compas.geometry import Surface
    from compas.geometry import Tessellation
    from compas.geometry import Torus
    from compas.geometry import Transformation
    from compas.geometry import Vector

    from .brep import Brep
    from .edge import BrepEdge
    from .face import BrepFace
    from .loop import BrepLoop
    from .trim import BrepTrim
    from .vertex import BrepVertex


class _BrepTessellator(Protocol):
    def __call__(
        self,
        brep: "Brep",
        *,
        linear_deflection: float,
        angular_deflection: float,
    ) -> "Tessellation": ...


def _validate_brep_tessellation_control(value: object, name: str, *, maximum: Union[float, None] = None) -> float:
    if not isinstance(value, Real) or isinstance(value, bool):
        raise TypeError(f"{name} should be a real number.")
    checked = float(value)
    if not isfinite(checked) or checked <= 0 or maximum is not None and checked > maximum:
        requirement = "positive and finite" if maximum is None else f"positive, finite, and no greater than {maximum:g}"
        raise ValueError(f"{name} should be {requirement}.")
    return checked


def _guard_brep_tessellation_controls(operation: _BrepTessellator) -> _BrepTessellator:
    @wraps(operation)
    def guarded(
        brep: "Brep",
        *,
        linear_deflection: float,
        angular_deflection: float,
    ) -> "Tessellation":
        linear = _validate_brep_tessellation_control(linear_deflection, "linear_deflection")
        angular = _validate_brep_tessellation_control(angular_deflection, "angular_deflection", maximum=180)
        return operation(
            brep,
            linear_deflection=linear,
            angular_deflection=angular,
        )

    return guarded


@pluggable(category="brep-factories")
def from_box(box: "Box") -> "Brep":
    raise PluginNotInstalledError


@pluggable(category="brep-factories")
def from_brepfaces(faces: Sequence["BrepFace"]) -> "Brep":
    raise PluginNotInstalledError


@pluggable(category="brep-factories")
def from_breps(breps: Sequence["Brep"], *args: Any, **kwargs: Any) -> "Brep":
    raise PluginNotInstalledError


@pluggable(category="brep-factories")
def from_cone(cone: "Cone", *args: Any, **kwargs: Any) -> "Brep":
    raise PluginNotInstalledError


@pluggable(category="brep-factories")
def from_curves(curves: Sequence["Curve"]) -> "Brep":
    raise PluginNotInstalledError


@pluggable(category="brep-factories")
def from_cylinder(cylinder: "Cylinder") -> "Brep":
    raise PluginNotInstalledError


@pluggable(category="brep-factories")
def from_extrusion(curve: "Union[Curve, Polyline]", vector: "Vector", cap_ends: bool = True) -> "Brep":
    raise PluginNotInstalledError


@pluggable(category="brep-io")
def from_iges(filename: Union[str, PathLike[str]]) -> "Brep":
    raise PluginNotInstalledError


@pluggable(category="brep-factories")
def from_loft(curves: Sequence["Curve"]) -> "Brep":
    raise PluginNotInstalledError


@pluggable(category="brep-factories")
def from_mesh(mesh: "Mesh") -> "Brep":
    raise PluginNotInstalledError


@pluggable(category="brep-factories")
def from_native(native_brep: Any) -> "Brep":
    raise PluginNotInstalledError


@pluggable(category="brep-factories")
def from_pipe(path: "Curve", radius: float, *args: Any, **kwargs: Any) -> "Brep":
    raise PluginNotInstalledError


@pluggable(category="brep-factories")
def from_plane(plane: "Plane", domain_u: tuple[float, float] = (-1, 1), domain_v: tuple[float, float] = (-1, 1)) -> "Brep":
    raise PluginNotInstalledError


@pluggable(category="brep-factories")
def from_planes(planes: Sequence["Plane"]) -> "Brep":
    raise PluginNotInstalledError


@pluggable(category="brep-factories")
def from_polygons(polygons: Sequence["Polygon"], *args: Any, **kwargs: Any) -> "Brep":
    raise PluginNotInstalledError


@pluggable(category="brep-factories")
def from_polygon(polygon: "Polygon", holes: Sequence["Polygon"] = ()) -> "Brep":
    raise PluginNotInstalledError


@pluggable(category="brep-factories")
def from_sphere(sphere: "Sphere") -> "Brep":
    raise PluginNotInstalledError


@pluggable(category="brep-io")
def from_step(filename: Union[str, PathLike[str]]) -> "Brep":
    raise PluginNotInstalledError


@pluggable(category="brep-factories")
def from_sweep(profile: "Union[BrepEdge, BrepFace]", path: "BrepLoop", *args: Any, **kwargs: Any) -> "Brep":
    raise PluginNotInstalledError


@pluggable(category="brep-factories")
def from_torus(torus: "Torus") -> "Brep":
    raise PluginNotInstalledError


@pluggable(category="brep-operations")
def from_boolean_difference(brep_a: "Union[Brep, list[Brep]]", brep_b: "Union[Brep, list[Brep]]") -> "Brep":
    raise PluginNotInstalledError


@pluggable(category="brep-operations")
def from_boolean_intersection(brep_a: "Union[Brep, list[Brep]]", brep_b: "Union[Brep, list[Brep]]") -> "Brep":
    raise PluginNotInstalledError


@pluggable(category="brep-operations")
def from_boolean_union(brep_a: "Union[Brep, list[Brep]]", brep_b: "Union[Brep, list[Brep]]") -> "Brep":
    raise PluginNotInstalledError


@pluggable(category="brep-operations")
def brep_copy(brep: "Brep") -> "Brep":
    raise PluginNotInstalledError


@pluggable(category="brep-operations")
def brep_transform(brep: "Brep", transformation: "Transformation") -> None:
    raise PluginNotInstalledError


@pluggable(category="brep-queries")
def brep_area(brep: "Brep") -> float:
    raise PluginNotInstalledError


@pluggable(category="brep-queries")
def brep_aabb(brep: "Brep") -> "Box":
    raise PluginNotInstalledError


@pluggable(category="brep-queries")
def brep_centroid(brep: "Brep") -> "Point":
    raise PluginNotInstalledError


@pluggable(category="brep-queries")
def brep_orientation(brep: "Brep") -> Literal[0, 1, 2, 3]:
    raise PluginNotInstalledError


@pluggable(category="brep-queries")
def brep_frame(brep: "Brep") -> "Frame":
    raise PluginNotInstalledError


@pluggable(category="brep-queries")
def brep_obb(brep: "Brep") -> "Box":
    raise PluginNotInstalledError


@pluggable(category="brep-queries")
def brep_type(brep: "Brep") -> Literal[0, 1, 2, 3, 4, 5, 6, 7, 8]:
    raise PluginNotInstalledError


@pluggable(category="brep-queries")
def brep_is_valid(brep: "Brep") -> bool:
    raise PluginNotInstalledError


@pluggable(category="brep-queries")
def brep_is_orientable(brep: "Brep") -> bool:
    raise PluginNotInstalledError


@pluggable(category="brep-queries")
def brep_is_closed(brep: "Brep") -> bool:
    raise PluginNotInstalledError


@pluggable(category="brep-queries")
def brep_is_infinite(brep: "Brep") -> bool:
    raise PluginNotInstalledError


@pluggable(category="brep-queries")
def brep_is_convex(brep: "Brep") -> bool:
    raise PluginNotInstalledError


@pluggable(category="brep-queries")
def brep_is_manifold(brep: "Brep") -> bool:
    raise PluginNotInstalledError


@pluggable(category="brep-queries")
def brep_is_surface(brep: "Brep") -> bool:
    raise PluginNotInstalledError


@pluggable(category="brep-queries")
def brep_is_compound(brep: "Brep") -> bool:
    raise PluginNotInstalledError


@pluggable(category="brep-queries")
def brep_is_compoundsolid(brep: "Brep") -> bool:
    raise PluginNotInstalledError


@pluggable(category="brep-queries")
def brep_is_shell(brep: "Brep") -> bool:
    raise PluginNotInstalledError


@pluggable(category="brep-queries")
def brep_is_solid(brep: "Brep") -> bool:
    raise PluginNotInstalledError


@pluggable(category="brep-queries")
def brep_vertices(brep: "Brep") -> list["BrepVertex"]:
    raise PluginNotInstalledError


@pluggable(category="brep-queries")
def brep_edges(brep: "Brep") -> list["BrepEdge"]:
    raise PluginNotInstalledError


@pluggable(category="brep-queries")
def brep_trims(brep: "Brep") -> list["BrepTrim"]:
    raise PluginNotInstalledError


@pluggable(category="brep-queries")
def brep_loops(brep: "Brep") -> list["BrepLoop"]:
    raise PluginNotInstalledError


@pluggable(category="brep-queries")
def brep_faces(brep: "Brep") -> list["BrepFace"]:
    raise PluginNotInstalledError


@pluggable(category="brep-queries")
def brep_shells(brep: "Brep") -> list["Brep"]:
    raise PluginNotInstalledError


@pluggable(category="brep-queries")
def brep_solids(brep: "Brep") -> list["Brep"]:
    raise PluginNotInstalledError


@pluggable(category="brep-queries")
def brep_volume(brep: "Brep") -> float:
    raise PluginNotInstalledError


@pluggable(category="brep-operations")
def brep_contains(brep: "Brep", object: "Union[Point, Curve, Surface]") -> bool:
    raise PluginNotInstalledError


@pluggable(category="brep-operations")
def brep_distance(brep_a: "Brep", brep_b: "Brep") -> float:
    raise PluginNotInstalledError


@pluggable(category="brep-operations")
def brep_contours(brep: "Brep", planes: Sequence["Plane"]) -> list[list["Polyline"]]:
    raise PluginNotInstalledError


@_guard_brep_tessellation_controls
@pluggable(category="brep-operations")
def brep_to_tessellation(
    brep: "Brep",
    *,
    linear_deflection: float,
    angular_deflection: float,
) -> "Tessellation":
    raise PluginNotInstalledError


@pluggable(category="brep-operations")
def brep_cap_planar_holes(brep: "Brep", tolerance: Union[float, None] = None) -> "Brep":
    raise PluginNotInstalledError


@pluggable(category="brep-operations")
def brep_cull_unused_edges(brep: "Brep") -> "Brep":
    raise PluginNotInstalledError


@pluggable(category="brep-operations")
def brep_cull_unused_faces(brep: "Brep") -> "Brep":
    raise PluginNotInstalledError


@pluggable(category="brep-operations")
def brep_cull_unused_loops(brep: "Brep") -> "Brep":
    raise PluginNotInstalledError


@pluggable(category="brep-operations")
def brep_cull_unused_vertices(brep: "Brep") -> "Brep":
    raise PluginNotInstalledError


@pluggable(category="brep-operations")
def brep_fillet(brep: "Brep", radius: float, exclude: Union[Sequence["BrepEdge"], None] = None) -> "Brep":
    raise PluginNotInstalledError


@pluggable(category="brep-operations")
def brep_fix(brep: "Brep") -> "Brep":
    raise PluginNotInstalledError


@pluggable(category="brep-operations")
def brep_flip(brep: "Brep") -> "Brep":
    raise PluginNotInstalledError


@pluggable(category="brep-operations")
def brep_heal(brep: "Brep") -> "Brep":
    raise PluginNotInstalledError


@pluggable(category="brep-operations")
def brep_make_solid(brep: "Brep") -> "Brep":
    raise PluginNotInstalledError


@pluggable(category="brep-operations")
def brep_overlap(
    brep_a: "Brep",
    brep_b: "Brep",
    linear_deflection: Union[float, None] = None,
    angular_deflection: Union[float, None] = None,
    tolerance: float = 0.0,
    relative: bool = False,
) -> tuple[list["BrepFace"], list["BrepFace"]]:
    raise PluginNotInstalledError


@pluggable(category="brep-operations")
def brep_sew(brep: "Brep") -> "Brep":
    raise PluginNotInstalledError


@pluggable(category="brep-operations")
def brep_slice(brep: "Brep", plane: "Union[Plane, Frame]") -> "Union[Brep, None]":
    raise PluginNotInstalledError


@pluggable(category="brep-operations")
def brep_split(brep: "Brep", cutter: "Brep") -> list["Brep"]:
    raise PluginNotInstalledError


@pluggable(category="brep-operations")
def brep_trimmed(brep: "Brep", plane: "Union[Plane, Frame]") -> "Brep":
    raise PluginNotInstalledError


@pluggable(category="brep-io")
def brep_to_iges(brep: "Brep", filepath: Union[str, PathLike[str]]) -> bool:
    raise PluginNotInstalledError


@pluggable(category="brep-io")
def brep_to_step(brep: "Brep", filepath: Union[str, PathLike[str]]) -> None:
    raise PluginNotInstalledError


@pluggable(category="brep-io")
def brep_to_stl(brep: "Brep", filepath: Union[str, PathLike[str]]) -> bool:
    raise PluginNotInstalledError
