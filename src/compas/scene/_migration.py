"""Translate saved scene settings for explicit scene migration."""

import json
from typing import Any

from compas.data import json_loads

from .sceneannotation import DimensionStyle
from .sceneannotation import SceneAnnotation

_LEGACY_VERSIONS = {4, 5, 6, 7, 8}
_GEOMETRY_NAMESPACE = "compas.scene.GeometryObject"
_GEOMETRY_FIELDS = {"show_points", "show_lines", "show_surfaces", "pointcolor", "linecolor", "surfacecolor", "pointsize", "linewidth"}
_INDEXED_FIELDS = {
    "vertexcolor": "vertex_color",
    "edgecolor": "edge_color",
    "facecolor": "face_color",
    "cellcolor": "cell_color",
    "vertexsize": "vertex_size",
    "edgewidth": "edge_width",
    "hide_coplanaredges": "hide_coplanar_edges",
    "use_vertexcolors": "use_vertex_colors",
}
_RENAMED_FIELDS = {
    "PointObject": {"pointsize": "point_size"},
    "ArcObject": {"show_points": "show_endpoints", "pointsize": "endpoint_size"},
    "ParabolaObject": {"show_points": "show_endpoints", "pointsize": "endpoint_size"},
    "HyperbolaObject": {"show_points": "show_endpoints", "pointsize": "endpoint_size"},
    "PolygonObject": {"stroke_width": "boundary_width"},
    "FrameObject": {"size": "axis_length"},
    "PlaneObject": {"size": "base_size"},
    "ShapeObject": {"u": "u_resolution", "v": "v_resolution"},
    "SurfaceObject": {"u": "u_resolution", "v": "v_resolution"},
    "MeshObject": _INDEXED_FIELDS,
    "PolygonalSurfaceObject": _INDEXED_FIELDS,
    "VolMeshObject": _INDEXED_FIELDS,
    "GraphObject": {"nodecolor": "node_color", "nodesize": "node_size", "edgecolor": "edge_color", "edgewidth": "edge_width"},
}
_COMPONENT_SETS = {
    "GraphObject": {"show_nodes": "node_keys", "show_edges": "edge_keys"},
    "MeshObject": {"show_vertices": "vertex_keys", "show_edges": "edge_keys", "show_faces": "face_keys"},
    "PolygonalSurfaceObject": {"show_vertices": "vertex_keys", "show_edges": "edge_keys", "show_faces": "face_keys"},
    "VolMeshObject": {"show_vertices": "vertex_keys", "show_edges": "edge_keys", "show_faces": "face_keys", "show_cells": "cell_keys"},
}
_GEOMETRY_CHANNELS = {
    "VectorObject": {"show_anchor": "show_points", "anchor_color": "pointcolor", "anchor_size": "pointsize", "stroke_width": "linewidth"},
    "FrameObject": {"show_origin": "show_points", "origin_color": "pointcolor", "origin_size": "pointsize", "axis_width": "linewidth"},
    "PlaneObject": {
        "boundary_color": "linecolor",
        "normal_color": "linecolor",
        "boundary_width": "linewidth",
        "normal_width": "linewidth",
        "base_point_color": "pointcolor",
        "base_point_size": "pointsize",
    },
    "ShapeObject": {"show_fill": "show_surfaces", "show_edges": "show_lines", "edge_color": "linecolor", "edge_width": "linewidth"},
    "SurfaceObject": {
        "show_fill": "show_surfaces",
        "show_boundary": "show_lines",
        "show_isocurves": "show_lines",
        "boundary_color": "linecolor",
        "isocurve_color": "linecolor",
        "boundary_width": "linewidth",
        "isocurve_width": "linewidth",
    },
}


def _decode_scene_migration(data: dict[str, Any], current_version: int) -> dict[str, Any]:
    """Decode prepared object settings and validate the original annotation schema."""
    decoded = json_loads(json.dumps(_prepare_scene_data(data, current_version)))
    version = decoded.get("version")
    if version == current_version or version not in _LEGACY_VERSIONS:
        return decoded

    if version < 8:
        if "annotation_groups" in decoded:
            raise ValueError("Unknown scene fields: annotation_groups.")
        decoded["annotation_groups"] = []

    entries = decoded.get("annotations")
    if isinstance(entries, list) and all(isinstance(entry, SceneAnnotation) for entry in entries):
        if version >= 6:
            if any(entry._source_entry_version != 3 for entry in entries):
                raise ValueError(f"Scene schema version {version} requires current scene-annotation entries.")
            if any(entry.style is not None and entry.style._source_style_version != DimensionStyle.STYLE_SCHEMA_VERSION for entry in entries):
                raise ValueError(f"Scene schema version {version} requires current dimension-style payloads.")
        elif version == 5:
            if any(entry._source_entry_version != 2 for entry in entries):
                raise ValueError("Scene schema version 5 requires version 2 scene-annotation entries.")
            if any(entry.style is not None and entry.style._source_style_version is not None for entry in entries):
                raise ValueError("Scene schema version 5 requires legacy dimension-style payloads.")

        for entry in entries:
            entry._source_entry_version = SceneAnnotation.ENTRY_SCHEMA_VERSION
            if entry.style is not None:
                entry.style._source_style_version = DimensionStyle.STYLE_SCHEMA_VERSION

    decoded["version"] = current_version
    return decoded


def _prepare_scene_data(data: dict[str, Any], current_version: int) -> dict[str, Any]:
    """Translate old settings before their scene objects are constructed.

    Keep historical scene versions for annotation validation. The resulting
    scene writes the current version when saved.

    Parameters
    ----------
    data
        The scene payload with its typed values still encoded as JSON.
    current_version
        The schema version accepted by the scene constructor.

    Returns
    -------
    dict[str, Any]
        The payload with current object settings.

    Examples
    --------
    >>> _prepare_scene_data({"version": 7, "objects": []}, 9)
    {'version': 7, 'objects': []}

    """
    if "version" in data:
        version = data["version"]
        if type(version) is not int or (version != current_version and version not in _LEGACY_VERSIONS):
            raise ValueError(f"Unsupported scene schema version: {version}.")
        if version == current_version:
            return data
    elif "root" in data:
        return data
    else:
        entries = data.get("annotations", [])
        versions = {entry["data"].get("version") for entry in entries}
        version = 5 if versions == {2} else 4 if None in versions else 6
        data = {**data, "version": version, "annotations": entries}

    objects = data.get("objects")
    if not isinstance(objects, list):
        return data
    if version < 7:
        objects = [_migrate_object(obj) for obj in objects]
    return {**data, "objects": [_preserve_nullable_colors(obj) for obj in objects]}


def _preserve_nullable_colors(obj: Any) -> Any:
    """Keep the former base-color fallback of saved solid channels.

    Parameters
    ----------
    obj
        A serialized scene-object envelope.

    Returns
    -------
    Any
        The envelope with old automatic solid colors recorded explicitly.

    Examples
    --------
    >>> _preserve_nullable_colors({"data": {}})
    {'data': {}}

    """
    if not isinstance(obj, dict) or not isinstance(data := obj.get("data"), dict):
        return obj
    extensions = data.get("extensions")
    if not isinstance(extensions, dict) or data.get("color") is None:
        return obj
    for namespace, names in (
        ("compas.scene.BoxObject", ("vertex_color",)),
        ("compas.scene.BrepObject", ("edge_color", "vertex_color")),
    ):
        fields = extensions.get(namespace)
        if isinstance(fields, dict):
            replacement = {name: data["color"] for name in names if fields.get(name) is None}
            return {**obj, "data": {**data, "extensions": {**extensions, namespace: {**fields, **replacement}}}}
    return obj


def _migrate_object(obj: Any) -> Any:
    """Map the authored settings of one serialized scene object.

    Parameters
    ----------
    obj
        A scene-object envelope containing namespaced settings.

    Returns
    -------
    Any
        The envelope with current settings, or the original value if it has
        no scene-object extension data.

    Examples
    --------
    >>> record = {"data": {"extensions": {"compas.scene.PointObject": {"pointsize": 8}}}}
    >>> _migrate_object(record)["data"]["extensions"]
    {'compas.scene.PointObject': {'point_size': 8}}

    """
    if not isinstance(obj, dict) or not isinstance(data := obj.get("data"), dict) or not isinstance(extensions := data.get("extensions"), dict):
        return obj
    extensions = dict(extensions)
    data = {**data, "extensions": extensions}
    object_type = str(obj.get("dtype", "")).rsplit("/", 1)[-1]
    for namespace, fields in extensions.items():
        if namespace.startswith("compas.scene.") and isinstance(fields, dict):
            extensions[namespace] = _migrate_fields(namespace.removeprefix("compas.scene."), fields)

    geometry = extensions.get(_GEOMETRY_NAMESPACE)
    if isinstance(geometry, dict):
        for name, channels in _GEOMETRY_CHANNELS.items():
            namespace = f"compas.scene.{name}"
            if name != object_type and namespace not in extensions:
                continue
            local = extensions.get(namespace, {})
            if not isinstance(local, dict):
                break
            current = dict(local)
            for new, old in channels.items():
                if old in geometry:
                    current.setdefault(new, geometry[old])
            extensions[namespace] = current
            primary = "linecolor" if name == "VectorObject" else "surfacecolor" if name in {"PlaneObject", "ShapeObject", "SurfaceObject"} else None
            if primary and geometry.get(primary) is not None:
                data["color"] = geometry[primary]
            remaining = {key: value for key, value in geometry.items() if key not in _GEOMETRY_FIELDS}
            if remaining:
                extensions[_GEOMETRY_NAMESPACE] = remaining
            else:
                del extensions[_GEOMETRY_NAMESPACE]
            break
    return {**obj, "data": data}


def _migrate_fields(name: str, fields: dict[str, Any]) -> dict[str, Any]:
    """Translate the settings of one scene-object type.

    Parameters
    ----------
    name
        The Core scene-object class name.
    fields
        The authored settings in the legacy payload.

    Returns
    -------
    dict[str, Any]
        Canonical settings with independent selection and visibility.

    Examples
    --------
    >>> _migrate_fields("GraphObject", {"show_nodes": ["start"], "nodesize": 4})
    {'show_nodes': True, 'node_size': 4, 'node_keys': ['start']}

    """
    fields = dict(fields)
    for old, new in _RENAMED_FIELDS.get(name, {}).items():
        if old in fields:
            fields.setdefault(new, fields.pop(old))
    for show, keys in _COMPONENT_SETS.get(name, {}).items():
        selection = fields.get(show)
        if isinstance(selection, list):
            fields[show] = bool(selection)
            fields.setdefault(keys, selection)
        elif show in fields and selection is None:
            fields[show] = False
    return fields
