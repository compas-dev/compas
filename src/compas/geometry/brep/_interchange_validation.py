"""Validate shared BRep JSON structure and indexed topology without a native kernel."""

from __future__ import annotations

import json
from collections import defaultdict
from math import isclose
from math import tau
from sys import float_info
from typing import Union
from uuid import UUID

SCHEMA = "compas.brep.interchange"
VERSION = 1


def _require(condition: object, path: str, message: str) -> None:
    if not condition:
        raise ValueError(f"{path}: {message}")


def _record(value: object, path: str, fields: Union[str, None] = None, *, optional: str = "") -> dict[str, object]:
    if not isinstance(value, dict):
        raise ValueError(f"{path}: expected a JSON object")
    if fields is not None:
        required = set(fields.split())
        _require(required <= value.keys() <= required | set(optional.split()), path, f"expected fields {fields}")
    return value


def _array(value: object, path: str, size: Union[int, None] = None) -> list[object]:
    if not isinstance(value, list):
        raise ValueError(f"{path}: expected a JSON array")
    if size is not None:
        _require(len(value) == size, path, f"expected {size} entries")
    return value


def _number(value: object, path: str) -> float:
    if (type(value) is int or type(value) is float) and -float_info.max <= value <= float_info.max:
        return value
    raise ValueError(f"{path}: expected a finite number in the floating-point range")


def _positive(value: object, path: str) -> None:
    _require(_number(value, path) > 0, path, "expected a positive number")


def _flag(value: object, path: str) -> bool:
    if type(value) is not bool:
        raise ValueError(f"{path}: expected a boolean")
    return value


def _reference(value: object, size: int, path: str) -> int:
    if type(value) is not int or not 0 <= value < size:
        raise ValueError(f"{path}: index out of range")
    return value


def _coordinates(value: object, dimension: int, path: str) -> list[float]:
    return [_number(coordinate, f"{path}[{index}]") for index, coordinate in enumerate(_array(value, path, dimension))]


def _interval(value: object, path: str) -> tuple[float, float]:
    start, end = _coordinates(value, 2, path)
    _require(start < end, path, "expected an ascending interval")
    return start, end


def _knots(knots: object, degree: object, count: int, path: str) -> tuple[int, list[float]]:
    if type(degree) is not int or not 1 <= degree < count:
        raise ValueError(f"{path}: degree must be positive and less than the control point count")
    values = _coordinates(knots, count + degree + 1, path)
    _require(values == sorted(values), path, "knots must be nondecreasing")
    _require(values[degree] < values[count], path, "knot support must have positive length")
    return degree, values


def _weights(value: object, count: int, path: str) -> list[object]:
    weights = _array(value, path, count)
    for index, weight in enumerate(weights):
        _positive(weight, f"{path}[{index}]")
    return weights


def _native_knots(knots: object, mults: object, degree: object, count: int, path: str) -> tuple[int, list[float]]:
    values = _coordinates(knots, len(_array(knots, path)), path)
    _require(all(a < b for a, b in zip(values, values[1:])), path, "unique knots must increase")
    counts = _array(mults, f"{path} multiplicities", len(values))
    if type(degree) is not int or not 1 <= degree < count:
        raise ValueError(f"{path}: degree must be positive and less than the control point count")
    multiplicities: list[int] = []
    for value in counts:
        if type(value) is not int or not 1 <= value <= degree + 1:
            raise ValueError(f"{path}: invalid knot multiplicity")
        multiplicities.append(value)
    _require(sum(multiplicities) == count + degree + 1, path, "wrong expanded knot count")
    return _knots([knot for knot, mult in zip(values, multiplicities) for _ in range(mult)], degree, count, path)


def _frame(value: object, path: str, *, planar: bool = False) -> None:
    frame = _record(value, path, "point xaxis yaxis")
    point = _coordinates(frame["point"], 3, f"{path}.point")
    xaxis = _coordinates(frame["xaxis"], 3, f"{path}.xaxis")
    yaxis = _coordinates(frame["yaxis"], 3, f"{path}.yaxis")
    for key, axis in (("xaxis", xaxis), ("yaxis", yaxis)):
        _require(
            all(abs(value) <= 1.0 + 1e-9 for value in axis) and isclose(sum(value * value for value in axis), 1, rel_tol=0, abs_tol=1e-9),
            f"{path}.{key}",
            "expected a unit axis",
        )
    _require(abs(sum(x * y for x, y in zip(xaxis, yaxis))) <= 1e-9, path, "frame axes must be orthogonal")
    if planar:
        _require(all(abs(vector[2]) <= 1e-9 for vector in (point, xaxis, yaxis)), path, "a UV frame must lie in the XY plane")


def _circular_curve(curve: dict[str, object], domain: tuple[float, float], path: str, *, planar: bool) -> None:
    _record(curve, path, "type data")
    path = f"{path}.data"
    fields = "frame radius" if curve["type"] == "circle" else "frame radius start_angle end_angle"
    geometry = _record(curve["data"], path, fields)
    _frame(geometry["frame"], f"{path}.frame", planar=planar)
    _positive(geometry["radius"], f"{path}.radius")
    if curve["type"] == "circle":
        _require(domain[1] - domain[0] <= tau + 1e-9, path, "expected at most one full turn")
    else:
        start = _number(geometry["start_angle"], f"{path}.start_angle")
        end = _number(geometry["end_angle"], f"{path}.end_angle")
        _require(0 <= start < end <= tau, path, "expected increasing angles within [0, 2π]")
        _require(start - 1e-9 <= domain[0] < domain[1] <= end + 1e-9, path, "effective domain falls outside the arc")


def _curve(value: object, dimension: int, domain: tuple[float, float], path: str) -> None:
    curve = _record(value, path)
    kind = curve.get("type")
    if kind in ("circle", "arc"):
        _circular_curve(curve, domain, path, planar=dimension == 2)
        return
    if dimension == 3:
        _record(curve, path, "type data")
        path = f"{path}.data"
        geometry = _record(curve["data"], path)
        if kind == "line":
            _record(geometry, path, "start end")
            _coordinates(geometry["start"], 3, f"{path}.start")
            _coordinates(geometry["end"], 3, f"{path}.end")
            return
        _require(kind == "nurbs", path, "expected a line, NURBS, circle or arc")
        _record(geometry, path, "degree knots multiplicities points weights is_periodic")
        points = _array(geometry["points"], f"{path}.points")
        _flag(geometry["is_periodic"], f"{path}.is_periodic")
        degree, knots = _native_knots(geometry["knots"], geometry["multiplicities"], geometry["degree"], len(points), f"{path}.knots")
    elif kind == "line":
        _record(curve, path, "type points")
        for index, point in enumerate(_array(curve["points"], f"{path}.points", 2)):
            _coordinates(point, 2, f"{path}.points[{index}]")
        return
    else:
        _require(kind == "nurbs", path, "expected a line, NURBS, circle or arc")
        geometry = _record(curve, path, "type degree knots points weights")
        points = _array(geometry["points"], f"{path}.points")
        degree, knots = _knots(geometry["knots"], geometry["degree"], len(points), f"{path}.knots")
    _weights(geometry["weights"], len(points), f"{path}.weights")
    _require(knots[degree] <= domain[0] < domain[1] <= knots[len(points)], path, "effective domain falls outside the knot support")
    for index, point in enumerate(points):
        _coordinates(point, dimension, f"{path}.points[{index}]")


def _nurbs_surface(surface: object, path: str) -> None:
    geometry = _record(
        surface,
        path,
        "degree_u degree_v knots_u knots_v mults_u mults_v control_points weights is_periodic_u is_periodic_v",
    )
    points = _array(geometry["control_points"], f"{path}.control_points")
    _require(points, f"{path}.control_points", "expected a control net")
    count_u = len(_array(points[0], f"{path}.control_points[0]"))
    weights = _array(geometry["weights"], f"{path}.weights", len(points))
    point_rows = []
    weight_rows = []
    for v, (point_row, weight_row) in enumerate(zip(points, weights)):
        row = _array(point_row, f"{path}.control_points[{v}]", count_u)
        for u, point in enumerate(row):
            _coordinates(point, 3, f"{path}.control_points[{v}][{u}]")
        point_rows.append(row)
        weight_rows.append(_weights(weight_row, count_u, f"{path}.weights[{v}]"))
    for axis, count in (("u", count_u), ("v", len(points))):
        knot_path = f"{path}.knots_{axis}"
        degree, axis_knots = _native_knots(geometry[f"knots_{axis}"], geometry[f"mults_{axis}"], geometry[f"degree_{axis}"], count, knot_path)
        if _flag(geometry[f"is_periodic_{axis}"], f"{path}.is_periodic_{axis}"):
            shift = count - degree
            period = axis_knots[count] - axis_knots[degree]
            _require(
                0 < period <= float_info.max
                and all(delta <= float_info.max and isclose(delta, period, rel_tol=1e-9) for delta in (end - start for start, end in zip(axis_knots, axis_knots[shift:]))),
                knot_path,
                "periodic knots must repeat at the active period",
            )
            for key, net in (("control_points", point_rows), ("weights", weight_rows)):
                rows = net if axis == "u" else zip(*net)
                _require(
                    all(row[:degree] == row[-degree:] for row in rows),
                    f"{path}.{key}",
                    "periodic control rows must repeat the first degree-many entries",
                )


def _surface(data: object, path: str) -> None:
    surface = _record(data, path, "type data")
    kind = surface["type"]
    path = f"{path}.data"
    if kind == "nurbs":
        _nurbs_surface(surface["data"], path)
        return
    geometry = _record(surface["data"], path)
    if kind == "plane":
        _record(geometry, path, "frame xsize ysize")
        for key in ("xsize", "ysize"):
            _require(_number(geometry[key], f"{path}.{key}") == 1, f"{path}.{key}", "planar chart sizes must be one")
    elif kind == "torus":
        _record(geometry, path, "frame radius_axis radius_pipe")
        for key in ("radius_axis", "radius_pipe"):
            _positive(geometry[key], f"{path}.{key}")
        _require(_number(geometry["radius_axis"], path) > _number(geometry["radius_pipe"], path), path, "expected a ring torus")
    else:
        _require(kind in ("sphere", "cylinder", "cone"), path, "expected a supported analytic or NURBS surface")
        _record(geometry, path, "frame radius height" if kind == "cone" else "frame radius")
        _positive(geometry["radius"], f"{path}.radius")
        if kind == "cone":
            _positive(geometry["height"], f"{path}.height")
    _frame(geometry["frame"], f"{path}.frame")


def _edge(data: object, vertex_count: int, path: str) -> tuple[int, int]:
    edge = _record(data, path, "vertices domain curve")
    start, end = _array(edge["vertices"], f"{path}.vertices", 2)
    start = _reference(start, vertex_count, f"{path}.vertices[0]")
    end = _reference(end, vertex_count, f"{path}.vertices[1]")
    domain = _interval(edge["domain"], f"{path}.domain")
    _curve(edge["curve"], 3, domain, f"{path}.curve")
    return start, end


def _trim(data: object, edges: list[tuple[int, int]], vertex_count: int, path: str) -> tuple[tuple[int, int], Union[tuple[int, bool], None]]:
    trim = _record(data, path)
    if trim.get("edge") is None:
        _record(trim, path, "edge vertex domain curve")
        pole = _reference(trim["vertex"], vertex_count, f"{path}.vertex")
        endpoints = (pole, pole)
        use = None
    else:
        _record(trim, path, "edge reversed domain curve")
        edge = _reference(trim["edge"], len(edges), f"{path}.edge")
        reversed_trim = _flag(trim["reversed"], f"{path}.reversed")
        start, end = edges[edge]
        endpoints = (end, start) if reversed_trim else (start, end)
        use = edge, reversed_trim
    domain = _interval(trim["domain"], f"{path}.domain")
    _curve(trim["curve"], 2, domain, f"{path}.curve")
    return endpoints, use


def _face(data: object, edges: list[tuple[int, int]], vertex_count: int, path: str) -> tuple[dict[int, list[bool]], set[int]]:
    face = _record(data, path, "surface uv_bounds reversed loops")
    _surface(face["surface"], f"{path}.surface")
    for axis, bounds in enumerate(_array(face["uv_bounds"], f"{path}.uv_bounds", 2)):
        _interval(bounds, f"{path}.uv_bounds[{axis}]")
    reversed_face = _flag(face["reversed"], f"{path}.reversed")
    roles = []
    uses: dict[int, list[bool]] = defaultdict(list)
    singular_vertices: set[int] = set()
    for loop_index, loop in enumerate(_array(face["loops"], f"{path}.loops")):
        loop_path = f"{path}.loops[{loop_index}]"
        loop = _record(loop, loop_path, "role trims")
        _require(
            loop["role"] in ("outer", "inner"),
            loop_path,
            "expected an outer or inner loop",
        )
        roles.append(loop["role"])
        trims = _array(loop["trims"], f"{loop_path}.trims")
        _require(trims, loop_path, "a loop requires at least one trim")
        endpoints = []
        for index, trim in enumerate(trims):
            vertices, use = _trim(trim, edges, vertex_count, f"{loop_path}.trims[{index}]")
            endpoints.append(vertices)
            if use is None:
                singular_vertices.add(vertices[0])
            else:
                edge, reversed_trim = use
                uses[edge].append(reversed_trim != reversed_face)
        for index, (_, end) in enumerate(endpoints):
            _require(
                end == endpoints[(index + 1) % len(endpoints)][0],
                loop_path,
                "trim endpoints must form a continuous closed loop",
            )
    _require(roles.count("outer") == 1, path, "a face requires exactly one outer loop")
    for orientations in uses.values():
        _require(len(orientations) <= 2, path, "an edge has more than two uses on a face")
        if len(orientations) == 2:
            _require(
                orientations[0] != orientations[1],
                path,
                "paired seam trims must use opposite orientations",
            )
    return uses, singular_vertices


def _shells(shells: object, face_count: int, uses: dict[int, list[tuple[int, bool]]], path: str) -> None:
    face_owners: dict[int, int] = {}
    members: list[set[int]] = []
    roles = []
    for index, shell in enumerate(_array(shells, path)):
        shell_path = f"{path}[{index}]"
        shell = _record(shell, shell_path, "role faces")
        _require(
            shell["role"] in ("outer", "inner"),
            shell_path,
            "expected an outer or inner shell",
        )
        roles.append(shell["role"])
        faces = [_reference(face, face_count, f"{shell_path}.faces") for face in _array(shell["faces"], f"{shell_path}.faces")]
        _require(faces, shell_path, "a shell requires at least one face")
        for face in faces:
            _require(
                face not in face_owners,
                shell_path,
                "a face belongs to more than one shell",
            )
            face_owners[face] = index
        members.append(set(faces))
    _require(roles.count("outer") == 1, path, "a solid requires exactly one outer shell")
    _require(len(face_owners) == face_count, path, "shells must partition all solid faces")

    adjacent: dict[int, set[int]] = defaultdict(set)
    for incidences in uses.values():
        _require(len(incidences) == 2, path, "a shell edge requires two incidences")
        (first, forward), (second, backward) = incidences
        _require(
            face_owners[first] == face_owners[second],
            path,
            "an edge joins different shells",
        )
        _require(
            forward != backward,
            path,
            "shell edge incidences must have opposite orientations",
        )
        adjacent[first].add(second)
        adjacent[second].add(first)
    for index, faces in enumerate(members):
        pending = [min(faces)]
        visited = set()
        while pending:
            face = pending.pop()
            if face not in visited:
                visited.add(face)
                pending.extend(adjacent[face] - visited)
        _require(visited == faces, f"{path}[{index}]", "shell faces must be connected")


def _attribute_value(value: object, path: str) -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            _require(isinstance(key, str), path, "attribute keys must be strings")
            _attribute_value(item, f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            _attribute_value(item, f"{path}[{index}]")
    elif value is not None and not isinstance(value, (bool, str)):
        _number(value, path)


def _encode_element_attributes(attributes: object) -> str:
    record = _record(attributes, "BRep element attributes")
    try:
        _attribute_value(record, "BRep element attributes")
        return json.dumps(record, allow_nan=False, separators=(",", ":"))
    except RecursionError as error:
        raise ValueError("BRep element attributes must be finite, nested JSON values.") from error


def _element_metadata(data: object, counts: dict[str, int], identifiers: set[str], path: str) -> None:
    domains = _record(data, path)
    _require(domains.keys() <= counts.keys(), path, "expected vertex, edge, or face metadata")
    for domain, records in domains.items():
        domain_path = f"{path}.{domain}"
        indices: set[int] = set()
        for position, item in enumerate(_array(records, domain_path)):
            record_path = f"{domain_path}[{position}]"
            record = _record(item, record_path, "index id", optional="attributes_json")
            index = _reference(record["index"], counts[domain], f"{record_path}.index")
            _require(index not in indices, record_path, "duplicate element index")
            indices.add(index)
            identifier = record["id"]
            if not isinstance(identifier, str):
                raise ValueError(f"{record_path}.id: expected a canonical UUID")
            try:
                canonical = str(UUID(identifier))
            except ValueError as error:
                raise ValueError(f"{record_path}.id: expected a canonical UUID") from error
            _require(identifier == canonical, f"{record_path}.id", "expected a canonical UUID")
            _require(identifier not in identifiers, f"{record_path}.id", "duplicate element UUID")
            identifiers.add(identifier)
            if "attributes_json" in record:
                attrs_path = f"{record_path}.attributes_json"
                raw = record["attributes_json"]
                if not isinstance(raw, str):
                    raise ValueError(f"{attrs_path}: expected JSON text")
                try:
                    attributes = _record(json.loads(raw), attrs_path)
                    _attribute_value(attributes, attrs_path)
                except (json.JSONDecodeError, RecursionError) as error:
                    raise ValueError(f"{attrs_path}: expected JSON object text") from error


def _component(data: object, kind: object, identifiers: set[str], path: str) -> None:
    fields = "kind vertices edges faces shells" if kind == "solid" else "kind vertices edges faces"
    component = _record(data, path, fields, optional="element_data")
    _require(component["kind"] == kind, path, f"expected a {kind} component")
    vertices = _array(component["vertices"], f"{path}.vertices")
    _require(vertices, path, "a component requires at least one vertex")
    for index, vertex in enumerate(vertices):
        _coordinates(vertex, 3, f"{path}.vertices[{index}]")
    edges = [_edge(edge, len(vertices), f"{path}.edges[{index}]") for index, edge in enumerate(_array(component["edges"], f"{path}.edges"))]
    faces = _array(component["faces"], f"{path}.faces")
    if "element_data" in component:
        _element_metadata(component["element_data"], {"vertices": len(vertices), "edges": len(edges), "faces": len(faces)}, identifiers, f"{path}.element_data")
    if kind == "face":
        _require(len(faces) == 1, path, "a face component contains exactly one face")
    uses: dict[int, list[tuple[int, bool]]] = defaultdict(list)
    referenced_vertices = {vertex for edge in edges for vertex in edge}
    for face_index, face in enumerate(faces):
        face_uses, singular_vertices = _face(face, edges, len(vertices), f"{path}.faces[{face_index}]")
        referenced_vertices.update(singular_vertices)
        for edge, orientations in face_uses.items():
            uses[edge].extend((face_index, orientation) for orientation in orientations)
    _require(len(uses) == len(edges), path, "every edge must have a trim")
    _require(
        len(referenced_vertices) == len(vertices),
        f"{path}.vertices",
        "each vertex must be referenced by an edge or singular trim",
    )
    if kind == "solid":
        _shells(component["shells"], len(faces), uses, f"{path}.shells")


def validate(value: object) -> None:
    """Raise ValueError for malformed structure or invalid indexed topology."""
    data = _record(value, "$", "schema version units tolerances kind components")
    _require(data["schema"] == SCHEMA, "$.schema", "unsupported BRep interchange schema")
    _require(
        type(data["version"]) is int and data["version"] == VERSION,
        "$.version",
        "unsupported BRep interchange version",
    )
    units = data["units"]
    _require(isinstance(units, str) and bool(units), "$.units", "expected a unit name")
    tolerances = _record(data["tolerances"], "$.tolerances", "model uv")
    for key in ("model", "uv"):
        _positive(tolerances[key], f"$.tolerances.{key}")
    kind = data["kind"]
    _require(
        kind in ("face", "solid", "compound"),
        "$.kind",
        "expected a face, solid or compound",
    )
    components = _array(data["components"], "$.components")
    if kind == "compound":
        _require(
            len(components) >= 2,
            "$.components",
            "a compound requires at least two solids",
        )
        kind = "solid"
    else:
        _require(len(components) == 1, "$.components", "expected exactly one component")
    identifiers: set[str] = set()
    for index, component in enumerate(components):
        _component(component, kind, identifiers, f"$.components[{index}]")
