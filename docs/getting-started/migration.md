# Upgrading from COMPAS 2

COMPAS 3 is a major release with breaking changes. Most of them remove
compatibility code for Python 2 and IronPython, move functionality to the
module where it belongs, or make the API more consistent. This page lists
the changes that affect existing code and what to use instead.

The detailed list of changes is in the
[changelog](https://github.com/compas-dev/compas/blob/main/CHANGELOG.md).

## Python and installation

- COMPAS 3 requires CPython 3.9.7 or newer. IronPython is no longer supported.
- The core package no longer contains the CAD integrations. `compas_rhino`,
  `compas_ghpython`, and `compas_blender` are separate packages, installed
  in addition to `compas`.
- The distributed packages no longer contain the sample data files.
  [`compas.get`][compas.get] returns a URL for those files, which the file
  readers of COMPAS accept, so examples using sample data need internet access
  when COMPAS is installed from PyPI.
- Importing `compas.geometry` or `compas.linalg` no longer imports SciPy.
  SciPy is still a dependency and is imported by the functions that use it.

## Removed modules

| COMPAS 2 | COMPAS 3 |
|---|---|
| `compas.rpc` | Removed. Run CPython code from the CAD host directly, which COMPAS 3 supports. |
| `compas.utilities` | Removed. See [Removed utilities](#removed-utilities). |
| `compas.datastructures.Assembly`, `Part`, `Feature` and their errors | Removed. |
| `compas.data` schema helpers: `compas_dataclasses`, `dataclass_dataschema`, `dataclass_jsonschema`, `dataclass_typeschema` | Removed. |
| Host detection: `compas.RHINO`, `compas.BLENDER`, `compas.IPY`, `compas.PY2`, `compas.PY3`, `compas.is_rhino()`, `compas.is_blender()`, `compas.is_grasshopper()`, `compas.is_ironpython()` | Removed. Host packages handle their own environment. |
| Platform flags: `compas.WINDOWS`, `compas.LINUX`, `compas.OSX`, `compas.MONO`, `compas.is_windows()`, `compas.is_linux()`, `compas.is_osx()`, `compas.is_mono()` | Removed. Use `sys.platform`. |

### Removed utilities

| COMPAS 2 | COMPAS 3 |
|---|---|
| `memoize` | `functools.cache` or `functools.lru_cache` |
| `print_profile` | `cProfile` and `pstats` |
| `abstractclassmethod`, `abstractstaticmethod` | `abc.abstractmethod` combined with `classmethod` or `staticmethod` |
| `timestamp`, `now` | `datetime.datetime.now()` |
| `await_callback` | Removed. |
| `SSH`, `download_file_from_remote` | Removed. Use `urllib.request` or a dedicated library. |

## Vector and matrix functions moved to `compas.linalg`

Functions that operate on raw vectors, matrices, and quaternions moved from
`compas.geometry` to [`compas.linalg`][compas.linalg]. They are not available
from `compas.geometry` anymore:

```python
# COMPAS 2
from compas.geometry import add_vectors, cross_vectors, matrix_from_frame

# COMPAS 3
from compas.linalg import add_vectors, cross_vectors, matrix_from_frame
```

This applies to these functions:

- **Vectors**: `add_vectors`, `subtract_vectors`, `multiply_vectors`,
  `divide_vectors`, `scale_vector`, `scale_vectors`, `cross_vectors`,
  `dot_vectors`, `length_vector`, `length_vector_sqrd`, `norm_vector`,
  `norm_vectors`, `normalize_vector`, `normalize_vectors`, `power_vector`,
  `power_vectors`, `square_vector`, `square_vectors`, `sum_vectors`,
  `vector_average`, `vector_component`, `vector_variance`,
  `vector_standard_deviation`, `orthonormalize_vectors`,
  `argmin`, `argmax`, and the
  `_xy` variants of these functions.
- **Matrices**: `identity_matrix`, `transpose_matrix`, `multiply_matrices`,
  `multiply_matrix_vector`, `matrix_determinant`, `matrix_inverse`,
  `matrix_minor`, `is_matrix_square`, `compose_matrix`, `decompose_matrix`,
  all `matrix_from_*` functions, `axis_and_angle_from_matrix`,
  `axis_angle_vector_from_matrix`, `basis_vectors_from_matrix`,
  and `euler_angles_from_matrix`.
- **Quaternions**: `quaternion_canonize`, `quaternion_conjugate`,
  `quaternion_from_axis_angle`, `quaternion_from_euler_angles`,
  `quaternion_from_matrix`, `quaternion_is_unit`, `quaternion_multiply`,
  `quaternion_norm`, `quaternion_unitize`, `axis_angle_from_quaternion`, and
  `euler_angles_from_quaternion`.

Geometric functions, such as `distance_point_point`, `angle_vectors`,
`centroid_points`, the intersection functions, and the transformation
classes, stay in `compas.geometry`.

### Batch transformations

Import the unified operations from `compas.linalg`. By default, NumPy arrays
produce NumPy arrays and Python sequences produce nested lists. Pass
`use_numpy=True` to force the NumPy path and get an array from either input.
Frame batches contain the origin, x-axis, and y-axis of each frame.

| Previous function | Import from `compas.linalg` |
| --- | --- |
| `transform_points`, `transform_points_numpy` | `transform_points` |
| `transform_vectors`, `transform_vectors_numpy` | `transform_vectors` |
| `transform_frames`, `transform_frames_numpy` | `transform_frames` |
| `world_to_local_coordinates`, `world_to_local_coordinates_numpy` | `world_to_local_coordinates` |
| `local_to_world_coordinates`, `local_to_world_coordinates_numpy` | `local_to_world_coordinates` |
| `homogenize_numpy`, `homogenize_vectors` | `homogenize` |
| `dehomogenize_numpy`, `dehomogenize_vectors` | `dehomogenize` |

The COMPAS 3.0.0 names still work at their original paths and emit a
`DeprecationWarning` when called. The unsuffixed functions in
`compas.geometry` always return lists, and `local_to_world_coordinates`
there accepts the `xyz` keyword. When moving to `compas.linalg`, use the
`rst` keyword and pass `use_numpy=True` when you require array output for
a Python sequence.

Frame packing is handled by `transform_frames`, which
replaces calls to `homogenize_and_flatten_frames_numpy` and
`dehomogenize_and_unflatten_frames_numpy` around a transformation.

`homogenize(xyz, w)` multiplies XYZ by nonzero `w`.
`dehomogenize(xyzw)` divides by nonzero `w`. A zero-weight row encodes a
direction and preserves XYZ in both operations.

The deprecated `homogenize_numpy` appends `w` without scaling XYZ.
The deprecated `homogenize_vectors` divides XYZ by `w`, and its counterpart
`dehomogenize_vectors` multiplies by `w`. Use the corresponding old decoder
when reading rows stored under a previous convention.

### Matrix modules

General operations, including matrix assembly, factorizations, and solvers,
are in `compas.linalg.matrices`. Homogeneous transformation matrix
constructors and extractors are in `compas.linalg.matrices4x4`. Import
`compose_matrix` and `decompose_matrix` from `compas.linalg`. Use
`translation_from_matrix4x4` in place of `translation_from_matrix`.

The old imports from `compas.linalg.decompositions`, `compas.linalg.operators`,
and `compas.linalg.solvers` remain available with deprecation warnings. Move
them to `compas.linalg.matrices`. `MatrixResult` is now `MatrixLike`.
Matrix functions previously imported from `compas.linalg.transformations`
also warn. Move `identity_matrix` to `compas.linalg.matrices` and use
`compas.linalg.matrices4x4` for the other old matrix functions.

## Renamed and removed functions

| COMPAS 2 | COMPAS 3 |
|---|---|
| `compas.geometry.close`, `allclose` | `TOL.is_close`, `TOL.is_allclose` from `compas.tolerance` |
| `pca_numpy`, `icp_numpy` | `pca`, `icp` |
| `bestfit_circle_numpy`, `bestfit_frame_numpy`, `bestfit_line_numpy`, `bestfit_plane_numpy`, `bestfit_sphere_numpy` | The same names without `_numpy` |
| `convex_hull_numpy`, `convex_hull_xy_numpy` | `convex_hull`, `convex_hull_xy` |
| `oriented_bounding_box_numpy`, `oriented_bounding_box_xy_numpy` | `oriented_bounding_box`, `oriented_bounding_box_xy` |
| `trimesh_descent_numpy`, `trimesh_gradient_numpy`, `trimesh_pull_points_numpy` | `trimesh_descent`, `trimesh_gradient`, `trimesh_pull_points` |
| `trimesh_samplepoints_numpy` | `trimesh_sample_points` |
| `trimesh_mean_curvature`, `trimesh_principal_curvature` | Removed. `trimesh_gaussian_curvature` remains. |
| Module paths such as `compas.geometry.rotation` or `compas.geometry.interpolation_coons` | Import from `compas.geometry` |
| `Tolerance.units` | `Tolerance.unit` |

## Geometry

### Shared type names

Import shared scalar and buffer types from `compas.typing`. The old type names
from COMPAS 3.0.0 still work at their original import paths. Accessing one
emits a `DeprecationWarning` with the replacement name.

| Previous name | Current name |
| --- | --- |
| `RealInput` | `RealNumber` |
| `IntegralInput` | `IntegralNumber` |
| `NumericArray` | `RealArray` |
| `FloatSequenceLike`, `PointLike`, `VectorLike` | `RealSequence` |
| `PointsLike` | `RealSequences` |
| `PointGroupsLike` | `RealSequenceGroups` |
| `IndicesLike` | `IndexSequence` |
| `IndexGroupsLike` | `IndexSequences` |
| `CoordinateProtocol` | `SliceableBufferProtocol` |
| `PointsProtocol` | `IndexedBufferProtocol[RealSequence]` |
| `PointGroupsProtocol` | `IndexedBufferProtocol[RealSequences]` |
| `IndicesProtocol` | `IndexedBufferProtocol[typing.SupportsIndex]` |
| `IndexGroupsProtocol` | `IndexedBufferProtocol[IndexSequence]` |

For `isinstance()` checks, replace `CoordinateProtocol` with
`SliceableBufferProtocol` and `PointsProtocol` with `IndexedBufferProtocol`.
Use the unsubscripted protocol in either check.

For geometry-specific annotations, use these replacements from
`compas.geometry._typing`.

| Previous name | Current name |
| --- | --- |
| `CircleType` | `CircleData` |
| `LineType` | `LineLike` |
| `PlaneType` | `PlaneLike` |
| `PolygonType`, `TriangleType` | `PolygonLike` |
| `PolylineType` | `PolylineLike` |
| `QuaternionType` | `QuaternionLike` |
| `TransformationType` | `TransformationLike` |

Replace `PointLike` from the `mesh.types`, `volmesh.types`, or
`cell_network.types` module under `compas.datastructures` with
`compas.typing.RealSequence`.

### Geometric measurement properties

Read whole-object measurements as properties, for example `polygon.area`,
`mesh.centroid`, `sphere.volume`, and `curve.length`. Queries that take a
key or parameter, such as `mesh.face_area(key)` and `surface.normal_at(u, v)`,
use method calls.

| COMPAS 2 | COMPAS 3 |
|---|---|
| `mesh.area()`, `mesh.centroid()`, `mesh.normal()`, `mesh.volume()` | `mesh.area`, `mesh.centroid`, `mesh.normal`, `mesh.volume` |
| `mesh.volume(copy=False, unify_cycles=False)` | `mesh.compute_volume(copy=False, unify_cycles=False)` |
| `volmesh.centroid()`, `cell_network.centroid()` | `volmesh.centroid`, `cell_network.centroid` |
| `polyhedron.is_closed()` | `polyhedron.is_closed` |
| `curve.length()` | `curve.length` |
| `mesh.aabb()`, `mesh.obb()`, and the same on `Graph` and `VolMesh` | `mesh.aabb`, `mesh.obb` |
| `polygon.bounding_box` | `polygon.aabb` |

### Shapes and surfaces: discretisation and tessellation

Shapes and surfaces no longer store a resolution or a cached discretisation.
Each conversion takes the resolution as an argument and returns a new
object.

| COMPAS 2 | COMPAS 3 |
|---|---|
| `shape.resolution_u = 16` then `shape.to_mesh()` | `shape.to_polygonal_surface(nu=16).to_mesh()` |
| `shape.to_mesh(triangulated=True)` | `shape.to_tessellation().to_mesh()` |
| `shape.to_vertices_and_faces()`, `shape.vertices`, `shape.faces` | `polygonal = shape.to_polygonal_surface()`, then `polygonal.vertices` and `polygonal.faces` |
| `shape.to_polyhedron()` | `shape.to_polygonal_surface()` |
| `Mesh.from_shape(shape)` | `shape.to_polygonal_surface().to_mesh()` |
| `surface.to_mesh()`, `to_vertices_and_faces()`, `to_triangles()`, `to_quads()` | `surface.to_polygonal_surface(nu=..., nv=...)` or `surface.to_tessellation(nu=..., nv=...)` |
| `polygon.to_mesh()` | `Mesh.from_polygons([polygon])`, or `polygon.triangulated().to_mesh()` for triangles |
| `brep.to_tesselation()`, `brep.to_viewmesh()`, `brep.to_meshes()` | `brep.to_tessellation()` |
| `box.xmin`, `box.xmax`, and the same for `y` and `z` | Compute from `box.points`, for example `min(point.x for point in box.points)` |

A [`Tessellation`][compas.geometry.Tessellation] contains triangles, with
normals and texture coordinates where available, and is meant for
visualisation. `to_polygonal_surface()` keeps the natural faces of the
geometry, such as quads. See
[Geometry Discretization and Tessellation](advanced.tessellation.md).

The `frame` of shapes, curves, and surfaces accepts a `Frame` or `None`.
Other values, such as tuples of point and axes, raise `TypeError`.

### Curves, surfaces, and Breps

- `Line` and `Polyline` are not `Curve` subclasses. Use `LineCurve` for a line
  with the parametric curve API. `Line.frame` and `Polyline.frame` were
  removed.
- `NurbsCurve`, `NurbsSurface`, and `Brep` are concrete classes of core, backed
  by plugins. Backends no longer substitute their own subclasses, so
  `isinstance(brep, Brep)` holds for every backend.
- `NurbsSurface.points` is `NurbsSurface.control_points`, indexed
  `control_points[v][u]`. Sample points on a surface with
  `surface.pointgrid(nu, nv)`.
- `NurbsCurve.insert_knot`, `refine_knot`, `remove_knot`, `elevate_degree`,
  and `reduce_degree` were removed.
- `Curve.offset`, `smooth`, `split`, `trim`, `fair`, and the
  `intersections_with_*` methods of `Plane` and `Surface` were removed. Use the
  intersection functions in `compas.geometry`, such as
  `intersection_line_surface` and `intersection_plane_brep`.

## Data structures

- `Tree` and `TreeNode` are generic. `TreeNode.children` is an immutable
  sequence: use `TreeNode.add` and `TreeNode.remove` to change it.
- `Mesh.quads_to_triangles()` was removed. Use `mesh.triangulated()`, which
  returns a new mesh.
- Some numerical results were corrected and differ from COMPAS 2: Gaussian
  curvature counts each corner once, and `vector_variance` returns the
  population variance.

## Files

The file classes `OBJ`, `PLY`, `OFF`, `STL`, `GLTF`, and `XML` were
replaced by reader, parser, document, and writer classes, and by functions
for the common cases. The `from_*` and `to_*` methods of the data structures,
such as `Mesh.from_obj` and `Mesh.to_ply`, are unchanged.

| COMPAS 2 | COMPAS 3 |
|---|---|
| `obj = OBJ(path); obj.read(); obj.vertices` | `data = obj_data(read_obj(path)); data.vertices` |
| `OBJ(path).write(...)` | `write_obj(path, data)` |
| `PLY(path)` | `read_ply(path)`, `ply_data(document)`, `write_ply(path, data)` |
| `OFF(path)` | `read_off(path)`, `write_off(path, data)` |
| `STL(path)` | `read_stl(path)`, `stl_data(document)`, `write_stl(path, data)` |
| `GLTF(path)` | `read_gltf(path)`, `write_gltf(path, document)`, `Scene.from_gltf(document)`, `scene.to_gltf()` |
| `XML.from_file(path)` | `read_xml(path)`, which returns an `xml.etree.ElementTree.Element` |
| `XML.from_string(text)` | `parse_xml(text)` |
| `prettify_string` | `xml_to_string(root, pretty=True)` |

All readers accept paths, URLs, and open text or binary streams.

## Serialised data

COMPAS 3 reads JSON written by COMPAS 2 for geometry, data structures, and
colors. Some data is completed or interpreted on reading:

- A COMPAS 2 `Hyperbola` contains both branches of the hyperbola. COMPAS 3
  reads it as the branch on the positive x-axis of its frame, which has the
  vertex of the COMPAS 2 hyperbola.
- The keys of a COMPAS 2 `ColorDict`, for example the vertex and face colors
  of a mesh, are strings, as when COMPAS 2 reads them. COMPAS 3 keeps integer
  and tuple keys when it writes and reads its own data.

Scenes and Breps are the exceptions. COMPAS 3 stores scenes in a new versioned
format and raises `ValueError` for a scene written by COMPAS 2. Breps use the
shared COMPAS BRep interchange format instead of the backend-specific data of
COMPAS 2, so Breps written by COMPAS 2 cannot be read.

Writing a Brep requires its model units, and reading one requires the backend
that rebuilds it:

```python
from compas.data import json_dump, json_load
from compas.geometry import brep_json_context

with brep_json_context(units="mm"):
    json_dump(brep, "brep.json")

with brep_json_context(backend="rhino"):
    brep = json_load("brep.json")
```

JSON written by COMPAS 3 is not guaranteed to be readable by COMPAS 2.

## Scenes

- A `Scene` is a `Data` object, not a `Tree`. Use `scene.objects`,
  `SceneObject.parent`, and `SceneObject.children` to traverse it.
- `Scene()` selects the running visualisation context automatically, as in
  COMPAS 2: in Rhino it uses `"Rhino"`, inside a Grasshopper component
  `"Grasshopper"`. Pass `Scene(context=...)` to choose one explicitly.
- `scene.add(item, ...)` accepts only the options of the core scene objects
  and raises `TypeError` for others. Host-specific options, such as `layer` in
  Rhino or `collection` in Blender, were removed.
- Read older scene files with the standard library's `json.load` and pass the
  dictionary to `Scene.from_legacy_data`. See [Migrating older scenes](basics.visualisation.md#migrating-older-scenes).

## Plugins

These changes affect packages that implement plugins:

- Plugin modules are no longer discovered by importing every installed
  `compas*` package. Declare them in the `compas.plugins` entry-point group,
  as described in [Plugins](../background/plugins.md).
- `tryfirst` and `trylast` were replaced by an integer `priority`. If several
  available plugins have the same highest priority, the call raises
  `PluginConflictError`.
- `__all_plugins__` is no longer used.
- Several extension points were renamed, split, or removed. For example,
  mesh Booleans are now implemented as `_boolean_union_mesh_mesh`, and the
  Brep queries are separate extension points such as `brep_vertices` and
  `brep_is_solid`. A plugin with an outdated name is never called. Check
  every plugin against [Extension Points](../background/extension-points.md).
- NURBS and Brep plugins implement operations on the core `NurbsCurve`,
  `NurbsSurface`, and `Brep` classes instead of providing subclasses.
- Triangle-mesh plugins receive and return `(vertices, faces)` pairs, which
  may be Python lists or NumPy arrays.
- Visualisation packages no longer register `SceneObject` subclasses with
  `compas.scene.register`, and the `clear`, `before_draw`, and `after_draw`
  plugins were removed. Register `draw` and `clear` operations for a context
  with `register_scene_operation` from a `register_scene_operations` plugin,
  and a context detector with `register_scene_context_detector`.
- Brep backends read and write the shared BRep interchange format through
  `brep-interchange` plugins: `<backend>.read`, `<backend>.write`, and
  `writer_backend`.
