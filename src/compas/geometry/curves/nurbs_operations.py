"""Pluggable operations for the backend-neutral NURBS curve wrapper."""

from collections.abc import Sequence
from math import ceil
from math import cos
from math import pi
from typing import TYPE_CHECKING
from typing import Union

from compas.geometry._typing import TransformationLike
from compas.plugins import PluginNotInstalledError
from compas.plugins import pluggable
from compas.typing import FilePath
from compas.typing import RealSequence

if TYPE_CHECKING:
    from compas.geometry import Arc
    from compas.geometry import Point
    from compas.geometry import Vector

    from .nurbs import NurbsCurve


@pluggable(category="nurbscurve-factories")
def from_arc(arc: "Arc") -> "NurbsCurve":
    from .nurbs import NurbsCurve

    sweep = arc.angle
    if sweep == 0:
        raise ValueError("An arc with zero sweep cannot be converted to a NURBS curve.")

    # Use rational quadratic spans with a middle control point at the
    # intersection of each pair of endpoint tangents.
    span_count = ceil(abs(sweep) / (pi / 2))
    weight = cos(sweep / (2 * span_count))
    center = arc.center
    points = [arc.point_at(0.0)]
    weights = [1.0]
    for span in range(span_count):
        midpoint = arc.point_at((span + 0.5) / span_count)
        points.extend([center + (midpoint - center) / weight, arc.point_at((span + 1) / span_count)])
        weights.extend([weight, 1.0])
    if abs(sweep) == 2 * pi:
        points[-1] = points[0].copy()

    knots = [span / span_count for span in range(span_count + 1)]
    multiplicities = [3] + [2] * (span_count - 1) + [3]
    return NurbsCurve.from_parameters(points, weights, knots, multiplicities, degree=2)


@pluggable(category="nurbscurve-factories")
def from_interpolation(points: Sequence[RealSequence], precision: float = 1e-3) -> "NurbsCurve":
    raise PluginNotInstalledError


@pluggable(category="nurbscurve-factories")
def from_native(native_curve: object) -> "NurbsCurve":
    raise PluginNotInstalledError


@pluggable(category="nurbscurve-factories")
def from_parameters(
    points: Sequence[RealSequence],
    weights: Sequence[float],
    knots: Sequence[float],
    multiplicities: Sequence[int],
    degree: int,
    is_periodic: bool = False,
) -> "NurbsCurve":
    raise PluginNotInstalledError


@pluggable(category="nurbscurve-factories")
def from_points(points: Sequence[RealSequence], degree: int = 3, is_periodic: bool = False) -> "NurbsCurve":
    raise PluginNotInstalledError


@pluggable(category="nurbscurve-io")
def from_step(filepath: FilePath) -> "NurbsCurve":
    raise PluginNotInstalledError


@pluggable(category="nurbscurve-queries")
def curve_points(curve: "NurbsCurve") -> list["Point"]:
    raise PluginNotInstalledError


@pluggable(category="nurbscurve-queries")
def curve_weights(curve: "NurbsCurve") -> list[float]:
    raise PluginNotInstalledError


@pluggable(category="nurbscurve-queries")
def curve_knots(curve: "NurbsCurve") -> list[float]:
    raise PluginNotInstalledError


@pluggable(category="nurbscurve-queries")
def curve_multiplicities(curve: "NurbsCurve") -> list[int]:
    raise PluginNotInstalledError


@pluggable(category="nurbscurve-queries")
def curve_continuity(curve: "NurbsCurve") -> int:
    raise PluginNotInstalledError


@pluggable(category="nurbscurve-queries")
def curve_degree(curve: "NurbsCurve") -> int:
    raise PluginNotInstalledError


@pluggable(category="nurbscurve-queries")
def curve_is_rational(curve: "NurbsCurve") -> bool:
    raise PluginNotInstalledError


@pluggable(category="nurbscurve-queries")
def curve_domain(curve: "NurbsCurve") -> tuple[float, float]:
    raise PluginNotInstalledError


@pluggable(category="nurbscurve-queries")
def curve_length(curve: "NurbsCurve") -> float:
    raise PluginNotInstalledError


@pluggable(category="nurbscurve-queries")
def curve_is_closed(curve: "NurbsCurve") -> bool:
    raise PluginNotInstalledError


@pluggable(category="nurbscurve-queries")
def curve_is_periodic(curve: "NurbsCurve") -> bool:
    raise PluginNotInstalledError


@pluggable(category="nurbscurve-evaluation")
def curve_point_at(curve: "NurbsCurve", t: float, world: bool = True) -> "Point":
    raise PluginNotInstalledError


@pluggable(category="nurbscurve-evaluation")
def curve_normal_at(curve: "NurbsCurve", t: float, world: bool = True) -> "Union[Vector, None]":
    raise PluginNotInstalledError


@pluggable(category="nurbscurve-evaluation")
def curve_tangent_at(curve: "NurbsCurve", t: float, world: bool = True) -> "Vector":
    raise PluginNotInstalledError


@pluggable(category="nurbscurve-evaluation")
def curve_curvature_at(curve: "NurbsCurve", t: float) -> "Vector":
    raise PluginNotInstalledError


@pluggable(category="nurbscurve-operations")
def curve_transform(curve: "NurbsCurve", transformation: TransformationLike) -> None:
    raise PluginNotInstalledError


@pluggable(category="nurbscurve-operations")
def curve_reverse(curve: "NurbsCurve") -> None:
    raise PluginNotInstalledError


@pluggable(category="nurbscurve-operations")
def curve_closest_point(curve: "NurbsCurve", point: RealSequence, return_parameter: bool = False) -> "Union[Point, tuple[Point, float]]":
    raise PluginNotInstalledError


@pluggable(category="nurbscurve-operations")
def curve_divide_by_count(curve: "NurbsCurve", count: int, return_points: bool = False) -> "Union[list[float], tuple[list[float], list[Point]]]":
    raise PluginNotInstalledError


@pluggable(category="nurbscurve-operations")
def curve_divide_by_length(curve: "NurbsCurve", length: float, return_points: bool = False) -> "Union[list[float], tuple[list[float], list[Point]]]":
    raise PluginNotInstalledError


@pluggable(category="nurbscurve-io")
def curve_to_step(curve: "NurbsCurve", filepath: FilePath, schema: str = "AP203") -> None:
    raise PluginNotInstalledError


@pluggable(category="nurbscurve-io")
def curve_to_obj(curve: "NurbsCurve", filepath: FilePath) -> None:
    raise PluginNotInstalledError
