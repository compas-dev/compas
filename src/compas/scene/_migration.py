"""Translate saved scene settings for explicit scene migration."""

import json
from typing import Any

from compas.data import json_loads
from compas.data.encoders import cls_from_dtype

from .sceneannotation import DimensionStyle
from .sceneannotation import SceneAnnotation
from .sceneobject import SceneObject

_LEGACY_VERSIONS = {4, 5, 6, 7, 8, 9, 10}
_GEOMETRY_NAMESPACE = "compas.scene.GeometryObject"
_GEOMETRY_FIELDS = {"show_points", "show_lines", "show_surfaces", "pointcolor", "linecolor", "surfacecolor", "pointsize", "linewidth"}
_BOX_CORNERS = {"show_vertices": "show_points", "vertexcolor": "pointcolor", "vertexsize": "pointsize"}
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
    "BoxObject": {"show_fill": "show_surfaces", "show_edges": "show_lines", "edge_color": "linecolor", "edge_width": "linewidth", **_BOX_CORNERS},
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
_PRIMARY_GEOMETRY_COLORS = {
    "BoxObject": "surfacecolor",
    "PlaneObject": "surfacecolor",
    "ShapeObject": "surfacecolor",
    "SurfaceObject": "surfacecolor",
    "VectorObject": "linecolor",
}
_STROKE_CHANNELS = {"linecolor": "linecolor", "linewidth": "linewidth"}
_ENDPOINT_CHANNELS = {"show_endpoints": "show_points", "endpointcolor": "pointcolor", "endpointsize": "pointsize"}
_INDEXED_BOUNDARY_CHANNELS = {
    **_BOX_CORNERS,
    "show_edges": "show_lines",
    "edgecolor": "linecolor",
    "edgewidth": "linewidth",
    "show_faces": "show_surfaces",
    "facecolor": "surfacecolor",
}
_PLANAR_BOUNDARY_CHANNELS = {
    "show_fill": "show_surfaces",
    "color": "surfacecolor",
    "show_boundary": "show_lines",
    "boundarycolor": "linecolor",
    "boundarywidth": "linewidth",
}
# The old tree stored generic settings on each node. Reading it selects the
# current class from the embedded item, so these settings must fit that constructor.
_EMBEDDED_GEOMETRY_CHANNELS = {
    **_GEOMETRY_CHANNELS,
    **{name: _STROKE_CHANNELS for name in ("LineObject", "PolylineObject")},
    **{name: {**_STROKE_CHANNELS, **_ENDPOINT_CHANNELS} for name in ("ArcObject", "ParabolaObject", "HyperbolaObject")},
    **{name: {**_STROKE_CHANNELS, "show_lines": "show_lines"} for name in ("CircleObject", "EllipseObject")},
    "CurveObject": {**_STROKE_CHANNELS, **_ENDPOINT_CHANNELS, "show_lines": "show_lines"},
    "PointObject": {"pointsize": "pointsize", "show_points": "show_points"},
    "PointcloudObject": {"pointsize": "pointsize", "show_points": "show_points"},
    "BrepObject": {**_GEOMETRY_CHANNELS["BoxObject"], "color": "surfacecolor"},
    "PolyhedronObject": _INDEXED_BOUNDARY_CHANNELS,
    "PolygonalSurfaceObject": _INDEXED_BOUNDARY_CHANNELS,
    "PolygonObject": _PLANAR_BOUNDARY_CHANNELS,
    "PlanarRegionObject": _PLANAR_BOUNDARY_CHANNELS,
}
_SINGLE_STROKE_OBJECTS = {"LineObject", "PolylineObject", "ArcObject", "ParabolaObject", "HyperbolaObject"}

_DISPLAY_FIELD_NAMES = {
    "anchor_color": "anchorcolor",
    "anchor_size": "anchorsize",
    "axis_length": "axislength",
    "axis_width": "axiswidth",
    "base_point_color": "basepointcolor",
    "base_point_size": "basepointsize",
    "base_size": "basesize",
    "boundary_color": "boundarycolor",
    "boundary_width": "boundarywidth",
    "cell_color": "cellcolor",
    "cell_keys": "cellkeys",
    "center_color": "centercolor",
    "center_size": "centersize",
    "edge_color": "edgecolor",
    "edge_keys": "edgekeys",
    "edge_width": "edgewidth",
    "end_parameter": "endparameter",
    "endpoint_color": "endpointcolor",
    "endpoint_size": "endpointsize",
    "face_color": "facecolor",
    "face_keys": "facekeys",
    "hide_coplanar_edges": "hide_coplanaredges",
    "isocurve_color": "isocurvecolor",
    "isocurve_width": "isocurvewidth",
    "node_color": "nodecolor",
    "node_keys": "nodekeys",
    "node_size": "nodesize",
    "normal_color": "normalcolor",
    "normal_width": "normalwidth",
    "origin_color": "origincolor",
    "origin_size": "originsize",
    "point_size": "pointsize",
    "show_stroke": "show_lines",
    "start_parameter": "startparameter",
    "stroke_color": "linecolor",
    "stroke_width": "linewidth",
    "strokecolor": "linecolor",
    "strokewidth": "linewidth",
    "u_resolution": "uresolution",
    "use_vertex_colors": "use_vertexcolors",
    "v_resolution": "vresolution",
    "vertex_color": "vertexcolor",
    "vertex_keys": "vertexkeys",
    "vertex_size": "vertexsize",
}


def _decode_scene_migration(data: dict[str, Any], current_version: int) -> dict[str, Any]:
    """Decode prepared object settings and validate the original annotation schema.

    Parameters
    ----------
    data
        The scene payload with its typed values still encoded as JSON.
    current_version
        The schema version accepted by the scene constructor.

    Returns
    -------
    dict[str, Any]
        The scene payload with decoded entries and the current schema version.

    Examples
    --------
    >>> _decode_scene_migration({"version": 10, "objects": []}, 11)
    {'version': 11, 'objects': []}

    """
    decoded = json_loads(json.dumps(_prepare_scene_data(data, current_version)))
    version = decoded.get("version")
    if version == current_version or version not in _LEGACY_VERSIONS:
        return decoded

    if version < 8:
        if "annotation_groups" in decoded:
            raise ValueError("Unknown scene fields: annotation_groups.")
        decoded["annotation_groups"] = []

    entries = decoded.get("annotations")
    if version < 9 and isinstance(entries, list) and all(isinstance(entry, SceneAnnotation) for entry in entries):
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
    >>> _prepare_scene_data({"version": 7, "objects": []}, 11)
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
    if version < 9:
        objects = [_preserve_nullable_colors(obj) for obj in objects]
    return {**data, "objects": [_rename_display_fields(obj) for obj in objects]}


def _rename_display_fields(obj: Any) -> Any:
    """Rename declared Core display settings in a serialized scene object.

    Keep the historical mesh visibility defaults when the source omits those fields.

    Parameters
    ----------
    obj
        The object envelope containing its type and namespaced scene state.

    Returns
    -------
    Any
        The envelope with current setting names and any unknown fields preserved.

    Examples
    --------
    >>> record = {"dtype": "compas.scene/PointObject", "data": {"extensions": {"compas.scene.PointObject": {"point_size": 8}}}}
    >>> _rename_display_fields(record)["data"]["extensions"]
    {'compas.scene.PointObject': {'pointsize': 8}}

    """
    if not isinstance(obj, dict) or not isinstance(data := obj.get("data"), dict) or not isinstance(extensions := data.get("extensions"), dict):
        return obj
    if not isinstance(dtype := obj.get("dtype"), str):
        return obj
    cls = cls_from_dtype(dtype, obj.get("inheritance"))
    if not issubclass(cls, SceneObject):
        return obj
    extensions = dict(extensions)
    for namespace, declarations in cls.scene_state_fields().items():
        fields = extensions.get(namespace, {} if namespace == "compas.scene.MeshObject" else None)
        if not namespace.startswith("compas.scene.") or not isinstance(fields, dict):
            continue
        fields = dict(fields)
        declared_names = {field.name for field in declarations}
        for old in tuple(fields):
            new = _DISPLAY_FIELD_NAMES.get(old)
            if new is not None and new in declared_names:
                fields.setdefault(new, fields.pop(old))
        if namespace == "compas.scene.MeshObject":
            fields.setdefault("show_vertices", False)
            fields.setdefault("show_edges", False)
        extensions[namespace] = fields
    return {**obj, "data": {**data, "extensions": extensions}}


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
        for name in _GEOMETRY_CHANNELS:
            namespace = f"compas.scene.{name}"
            if name != object_type and namespace not in extensions:
                continue
            local = extensions.get(namespace, {})
            if not isinstance(local, dict):
                break
            extensions[namespace] = {**_legacy_geometry_channels(name, geometry), **local}
            primary = _PRIMARY_GEOMETRY_COLORS.get(name)
            if primary and geometry.get(primary) is not None:
                data["color"] = geometry[primary]
            # A shape's item may be supplied separately and promote it to a box.
            consumed = _GEOMETRY_FIELDS.difference(_BOX_CORNERS.values()) if name == "ShapeObject" else _GEOMETRY_FIELDS
            remaining = {key: value for key, value in geometry.items() if key not in consumed}
            if remaining:
                extensions[_GEOMETRY_NAMESPACE] = remaining
            else:
                del extensions[_GEOMETRY_NAMESPACE]
            break
    return {**obj, "data": data}


def _legacy_geometry_channels(name: str, geometry: dict[str, Any]) -> dict[str, Any]:
    """Translate generic geometry settings to the represented components."""
    return {new: geometry[old] for new, old in _GEOMETRY_CHANNELS.get(name, {}).items() if old in geometry}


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


def _migrate_tree_settings(name: str, fields: dict[str, Any]) -> dict[str, Any]:
    """Translate settings from an unversioned scene tree for construction.

    Parameters
    ----------
    name
        The Core scene-object class name.
    fields
        The authored settings from the embedded tree.

    Returns
    -------
    dict[str, Any]
        The settings accepted by the current scene-object constructor.

    Examples
    --------
    >>> _migrate_tree_settings("GraphObject", {"show_nodes": ["start"], "nodesize": 4})
    {'show_nodes': True, 'nodesize': 4, 'nodekeys': ['start']}

    """
    settings = _migrate_fields(name, fields)
    # Start with current names so explicit settings win when an older name is also present.
    current = {key: value for key, value in settings.items() if key not in _DISPLAY_FIELD_NAMES}
    for key, value in settings.items():
        current.setdefault(_DISPLAY_FIELD_NAMES.get(key, key), value)
    if name in _EMBEDDED_GEOMETRY_CHANNELS:
        channels = {_DISPLAY_FIELD_NAMES.get(key, key): old for key, old in _EMBEDDED_GEOMETRY_CHANNELS[name].items()}
        # Consume only known generic fields. Other settings still reach the constructor.
        for key in _GEOMETRY_FIELDS.difference(channels):
            current.pop(key, None)
        for key, old in channels.items():
            if old in fields:
                current.setdefault(key, fields[old])
    primary = _PRIMARY_GEOMETRY_COLORS.get(name)
    if primary and fields.get(primary) is not None:
        current.setdefault("color", fields[primary])
    if name in {"PointObject", "PointcloudObject"} and fields.get("pointcolor") is not None:
        current["color"] = fields["pointcolor"]
    # These types use object visibility for the stroke. Visible endpoint
    # markers need the object to stay visible even when the old stroke was hidden.
    if name in _SINGLE_STROKE_OBJECTS and fields.get("show_lines") is False and not current.get("show_endpoints", False):
        current["show"] = False
    if name == "BoxObject":
        for key in ("u", "v", "uresolution", "vresolution"):
            current.pop(key, None)
    return current
