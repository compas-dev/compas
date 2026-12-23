# Extension points

This page lists every extension point declared by the core package, for
authors of plugin packages such as backends for Breps, NURBS, Booleans, or
triangle-mesh processing. [Plugins](plugins.md) explains how to declare and
register a plugin package.

## Identity

An extension point is identified by its domain, its category, and its name.
All core extension points use the default domain `https://plugins.compas.dev/`.
The category is part of the identity: `from_step` in `brep-io`,
`nurbscurve-io`, and `nurbssurface-io` are three different extension points.

A plugin implements an extension point when its `category` and its name match.
The name is the name of the decorated function, unless `pluggable_name` is
given:

```python
from compas.plugins import plugin


@plugin(category="brep-queries", requires=["OCP"])
def brep_area(brep): ...


@plugin(category="booleans", pluggable_name="_boolean_union_mesh_mesh", requires=["compas_cgal"])
def boolean_union(A, B): ...
```

A plugin whose category or name matches no extension point is registered
without error but is never called. Check names against the tables below.

## Names with a leading underscore

Some operations validate or prepare their inputs in a public function and
dispatch to an extension point with the same name and a leading underscore.
For example, `boolean_union_mesh_mesh` calls the extension point
`_boolean_union_mesh_mesh`. Plugins implement the underscored name, with the
parameters listed in the tables. The Notes column names the public function
for each of these extension points.

## Parameters and defaults

The Parameters column lists the parameters of the extension point, without
annotations. A plugin is called with the same arguments as the extension point
and must accept them. The annotated signature and the documentation are in the
module that declares the extension point.

The Core default column states whether core implements the operation itself.
If it does not, and no plugin is installed, calling the operation raises
`PluginNotInstalledError`. A plugin replaces a core default when it is
available.

All extension points select one implementation, the available plugin with the
highest priority, except where the Notes column states that all plugins are
called.

## Return values

Plugin dispatch returns the implementation's result directly. Use the declared
return annotation and the documented shape and ordering for the operation.
Structural return types such as `VerticesFaces` and `RealSequences` accept
NumPy buffers alongside Python sequences. Where a return annotation includes a
SciPy sparse type, a plugin can return that representation directly. For
example, `trimesh_massmatrix` accepts either the per-vertex mass values or a
sparse diagonal matrix containing them.

## Extension points by category

### `booleans`

Declared in `compas.geometry.booleans`.

| Name | Parameters | Core default | Notes |
|---|---|---|---|
| `_boolean_union_mesh_mesh` | `A, B` | no | called by `boolean_union_mesh_mesh` |
| `_boolean_difference_mesh_mesh` | `A, B` | no | called by `boolean_difference_mesh_mesh` |
| `_boolean_intersection_mesh_mesh` | `A, B` | no | called by `boolean_intersection_mesh_mesh` |
| `boolean_union_polygon_polygon` | `A, B` | yes |  |
| `boolean_difference_polygon_polygon` | `A, B` | yes |  |
| `boolean_symmetric_difference_polygon_polygon` | `A, B` | yes |  |
| `boolean_intersection_polygon_polygon` | `A, B` | yes |  |

### `brep-factories`

Declared in `compas.geometry.brep.operations`.

| Name | Parameters | Core default | Notes |
|---|---|---|---|
| `from_box` | `box` | no |  |
| `from_brepfaces` | `faces` | no |  |
| `from_breps` | `breps, *args, **kwargs` | no |  |
| `from_cone` | `cone, *args, **kwargs` | no |  |
| `from_curves` | `curves` | no |  |
| `from_cylinder` | `cylinder` | no |  |
| `from_extrusion` | `curve, vector, cap_ends=True` | no |  |
| `from_loft` | `curves` | no |  |
| `from_mesh` | `mesh` | no |  |
| `from_native` | `native_brep` | no |  |
| `from_pipe` | `path, radius, *args, **kwargs` | no |  |
| `from_plane` | `plane, domain_u=(-1, 1), domain_v=(-1, 1)` | no |  |
| `from_planes` | `planes` | no |  |
| `from_polygon` | `polygon, holes=()` | no |  |
| `from_polygons` | `polygons, *args, **kwargs` | no |  |
| `from_sphere` | `sphere` | no |  |
| `from_sweep` | `profile, path, *args, **kwargs` | no |  |
| `from_torus` | `torus` | no |  |

### `brep-interchange`

Declared in `compas.geometry.brep.interchange`.

| Name | Parameters | Core default | Notes |
|---|---|---|---|
| `writer_backend` | `native` | no | all plugins are called |

### `brep-io`

Declared in `compas.geometry.brep.operations`.

| Name | Parameters | Core default | Notes |
|---|---|---|---|
| `from_iges` | `filename` | no |  |
| `from_step` | `filename` | no |  |
| `brep_to_iges` | `brep, filepath` | no |  |
| `brep_to_step` | `brep, filepath` | no |  |
| `brep_to_stl` | `brep, filepath` | no |  |

### `brep-operations`

Declared in `compas.geometry.brep.operations`.

| Name | Parameters | Core default | Notes |
|---|---|---|---|
| `from_boolean_difference` | `brep_a, brep_b` | no |  |
| `from_boolean_intersection` | `brep_a, brep_b` | no |  |
| `from_boolean_union` | `brep_a, brep_b` | no |  |
| `brep_copy` | `brep` | no |  |
| `brep_transform` | `brep, transformation` | no |  |
| `brep_contains` | `brep, object` | no |  |
| `brep_distance` | `brep_a, brep_b` | no |  |
| `brep_contours` | `brep, planes` | no |  |
| `brep_to_tessellation` | `brep, *, linear_deflection, angular_deflection` | no |  |
| `brep_cap_planar_holes` | `brep, tolerance=None` | no |  |
| `brep_cull_unused_edges` | `brep` | no |  |
| `brep_cull_unused_faces` | `brep` | no |  |
| `brep_cull_unused_loops` | `brep` | no |  |
| `brep_cull_unused_vertices` | `brep` | no |  |
| `brep_fillet` | `brep, radius, exclude=None` | no |  |
| `brep_fix` | `brep` | no |  |
| `brep_flip` | `brep` | no |  |
| `brep_heal` | `brep` | no |  |
| `brep_make_solid` | `brep` | no |  |
| `brep_overlap` | `brep_a, brep_b, linear_deflection=None, angular_deflection=None, tolerance=0.0, relative=False` | no |  |
| `brep_sew` | `brep` | no |  |
| `brep_slice` | `brep, plane` | no |  |
| `brep_split` | `brep, cutter` | no |  |
| `brep_trimmed` | `brep, plane` | no |  |

### `brep-queries`

Declared in `compas.geometry.brep.operations`.

| Name | Parameters | Core default | Notes |
|---|---|---|---|
| `brep_area` | `brep` | no |  |
| `brep_aabb` | `brep` | no |  |
| `brep_centroid` | `brep` | no |  |
| `brep_orientation` | `brep` | no |  |
| `brep_frame` | `brep` | no |  |
| `brep_obb` | `brep` | no |  |
| `brep_type` | `brep` | no |  |
| `brep_is_valid` | `brep` | no |  |
| `brep_is_orientable` | `brep` | no |  |
| `brep_is_closed` | `brep` | no |  |
| `brep_is_infinite` | `brep` | no |  |
| `brep_is_convex` | `brep` | no |  |
| `brep_is_manifold` | `brep` | no |  |
| `brep_is_surface` | `brep` | no |  |
| `brep_is_compound` | `brep` | no |  |
| `brep_is_compoundsolid` | `brep` | no |  |
| `brep_is_shell` | `brep` | no |  |
| `brep_is_solid` | `brep` | no |  |
| `brep_vertices` | `brep` | no |  |
| `brep_edges` | `brep` | no |  |
| `brep_trims` | `brep` | no |  |
| `brep_loops` | `brep` | no |  |
| `brep_faces` | `brep` | no |  |
| `brep_shells` | `brep` | no |  |
| `brep_solids` | `brep` | no |  |
| `brep_volume` | `brep` | no |  |

### `factories`

Declared in `compas.geometry.curves.curve`, `compas.geometry.surfaces.surface`, `compas.scene.context`.

| Name | Parameters | Core default | Notes |
|---|---|---|---|
| `curve_from_native` | `cls, *args, **kwargs` | no |  |
| `surface_from_native` | `cls, *args, **kwargs` | no |  |
| `register_scene_objects` | — | no | all plugins are called |
| `register_scene_operations` | — | no | all plugins are called |

### `geometry`

Declared in `compas.geometry.bbox`.

| Name | Parameters | Core default | Notes |
|---|---|---|---|
| `oriented_bounding_box` | `points, tol=None` | yes |  |

### `intersections`

Declared in `compas.geometry.intersections`.

| Name | Parameters | Core default | Notes |
|---|---|---|---|
| `intersection_line_surface` | `line, surface, tol=None` | no |  |
| `intersection_plane_surface` | `plane, surface, tol=None` | no |  |
| `intersection_curve_surface` | `curve, surface, tol=None` | no |  |
| `intersection_surface_surface` | `surface_a, surface_b, tol=None` | no |  |
| `intersection_line_brep` | `line, brep, tol=None` | no |  |
| `intersection_plane_brep` | `plane, brep, tol=None` | no |  |
| `intersection_curve_brep` | `curve, brep, tol=None` | no |  |
| `intersection_surface_brep` | `surface, brep, tol=None` | no |  |
| `_intersection_mesh_mesh` | `A, B` | no | called by `intersection_mesh_mesh` |
| `_intersection_ray_mesh` | `ray, mesh` | no | called by `intersection_ray_mesh` |

### `nurbscurve-evaluation`

Declared in `compas.geometry.curves.nurbs_operations`.

| Name | Parameters | Core default | Notes |
|---|---|---|---|
| `curve_point_at` | `curve, t, world=True` | no |  |
| `curve_normal_at` | `curve, t, world=True` | no |  |
| `curve_tangent_at` | `curve, t, world=True` | no |  |
| `curve_curvature_at` | `curve, t` | no |  |

### `nurbscurve-factories`

Declared in `compas.geometry.curves.nurbs_operations`.

| Name | Parameters | Core default | Notes |
|---|---|---|---|
| `from_arc` | `arc` | yes | Uses the backend's NURBS parameter constructor. |
| `from_interpolation` | `points, precision=0.001` | no |  |
| `from_native` | `native_curve` | no |  |
| `from_parameters` | `points, weights, knots, multiplicities, degree, is_periodic=False` | no |  |
| `from_points` | `points, degree=3, is_periodic=False` | no |  |

### `nurbscurve-io`

Declared in `compas.geometry.curves.nurbs_operations`.

| Name | Parameters | Core default | Notes |
|---|---|---|---|
| `from_step` | `filepath` | no |  |
| `curve_to_step` | `curve, filepath, schema='AP203'` | no |  |
| `curve_to_obj` | `curve, filepath` | no |  |

### `nurbscurve-operations`

Declared in `compas.geometry.curves.nurbs_operations`.

| Name | Parameters | Core default | Notes |
|---|---|---|---|
| `curve_transform` | `curve, transformation` | no |  |
| `curve_reverse` | `curve` | no |  |
| `curve_closest_point` | `curve, point, return_parameter=False` | no |  |
| `curve_divide_by_count` | `curve, count, return_points=False` | no |  |
| `curve_divide_by_length` | `curve, length, return_points=False` | no |  |

### `nurbscurve-queries`

Declared in `compas.geometry.curves.nurbs_operations`.

| Name | Parameters | Core default | Notes |
|---|---|---|---|
| `curve_points` | `curve` | no |  |
| `curve_weights` | `curve` | no |  |
| `curve_knots` | `curve` | no |  |
| `curve_multiplicities` | `curve` | no |  |
| `curve_continuity` | `curve` | no |  |
| `curve_degree` | `curve` | no |  |
| `curve_is_rational` | `curve` | no |  |
| `curve_domain` | `curve` | no |  |
| `curve_length` | `curve` | no |  |
| `curve_is_closed` | `curve` | no |  |
| `curve_is_periodic` | `curve` | no |  |

### `nurbssurface-evaluation`

Declared in `compas.geometry.surfaces.nurbs_operations`.

| Name | Parameters | Core default | Notes |
|---|---|---|---|
| `surface_isocurve_u` | `surface, u` | no |  |
| `surface_isocurve_v` | `surface, v` | no |  |
| `surface_boundary` | `surface` | no |  |
| `surface_point_at` | `surface, u, v` | no |  |
| `surface_normal_at` | `surface, u, v` | no |  |
| `surface_frame_at` | `surface, u, v` | no |  |
| `surface_closest_point` | `surface, point, return_parameters=False` | no |  |

### `nurbssurface-factories`

Declared in `compas.geometry.surfaces.nurbs_operations`.

| Name | Parameters | Core default | Notes |
|---|---|---|---|
| `from_cylinder` | `cylinder` | no |  |
| `from_extrusion` | `curve, vector` | no |  |
| `from_fill` | `curve1, curve2, curve3=None, curve4=None, style='stretch'` | no |  |
| `from_frame` | `frame` | no |  |
| `from_interpolation` | `points, precision=0.001` | no |  |
| `from_native` | `native_surface` | no |  |
| `from_parameters` | `points, weights, knots_u, knots_v, mults_u, mults_v, degree_u, degree_v, is_periodic_u=False, is_periodic_v=False` | no |  |
| `from_plane` | `plane` | no |  |
| `from_points` | `points, degree_u=3, degree_v=3` | no |  |
| `from_sphere` | `sphere` | no |  |
| `from_torus` | `torus` | no |  |

### `nurbssurface-io`

Declared in `compas.geometry.surfaces.nurbs_operations`.

| Name | Parameters | Core default | Notes |
|---|---|---|---|
| `from_step` | `filepath` | no |  |
| `surface_to_step` | `surface, filepath, schema='AP203'` | no |  |

### `nurbssurface-operations`

Declared in `compas.geometry.surfaces.nurbs_operations`.

| Name | Parameters | Core default | Notes |
|---|---|---|---|
| `surface_transform` | `surface, transformation` | no |  |
| `surface_to_brep` | `surface` | no |  |

### `nurbssurface-queries`

Declared in `compas.geometry.surfaces.nurbs_operations`.

| Name | Parameters | Core default | Notes |
|---|---|---|---|
| `surface_points` | `surface` | no |  |
| `surface_weights` | `surface` | no |  |
| `surface_knots_u` | `surface` | no |  |
| `surface_knots_v` | `surface` | no |  |
| `surface_mults_u` | `surface` | no |  |
| `surface_mults_v` | `surface` | no |  |
| `surface_degree_u` | `surface` | no |  |
| `surface_degree_v` | `surface` | no |  |
| `surface_domain_u` | `surface` | no |  |
| `surface_domain_v` | `surface` | no |  |
| `surface_is_periodic_u` | `surface` | no |  |
| `surface_is_periodic_v` | `surface` | no |  |

### `quadmesh`

Declared in `compas.geometry.quadmesh_planarize`.

| Name | Parameters | Core default | Notes |
|---|---|---|---|
| `quadmesh_planarize` | `M, kmax=500, maxdev=0.005` | yes |  |

### `triangulation`

Declared in `compas.geometry.triangulation_delaunay`.

| Name | Parameters | Core default | Notes |
|---|---|---|---|
| `_delaunay_triangulation` | `points, *, frame=None` | yes | called by `delaunay_triangulation` |
| `_constrained_delaunay_triangulation` | `boundary, *, holes=(), constraints=(), points=(), frame=None` | no | called by `constrained_delaunay_triangulation` |
| `_conforming_delaunay_triangulation` | `boundary, *, holes=(), constraints=(), points=(), max_edge_length=None, frame=None` | no | called by `conforming_delaunay_triangulation` |

### `trimesh`

Declared in `compas.geometry.trimesh.geodistance`, `compas.geometry.trimesh.isolines`, `compas.geometry.trimesh.matrices`, `compas.geometry.trimesh.parametrisation`, `compas.geometry.trimesh.remeshing`, `compas.geometry.trimesh.slicing`.

| Name | Parameters | Core default | Notes |
|---|---|---|---|
| `_trimesh_geodistance` | `mesh, source, method='exact'` | no | called by `trimesh_geodistance` |
| `_trimesh_isolines` | `mesh, scalarfield, number_of_isolines=50` | no | called by `trimesh_isolines` |
| `_trimesh_massmatrix` | `mesh` | no | called by `trimesh_massmatrix` |
| `_trimesh_harmonic` | `mesh` | no | called by `trimesh_harmonic` |
| `_trimesh_lscm` | `mesh` | no | called by `trimesh_lscm` |
| `_trimesh_remesh` | `mesh, target_edge_length, number_of_iterations=10, do_project=True` | no | called by `trimesh_remesh` |
| `_trimesh_remesh_constrained` | `mesh, target_edge_length, protected_edges, number_of_iterations=10, do_project=True` | no | called by `trimesh_remesh_constrained` |
| `_trimesh_remesh_along_isoline` | `mesh, scalarfield, scalar` | no | called by `trimesh_remesh_along_isoline` |
| `_trimesh_slice` | `mesh, planes` | no | called by `trimesh_slice` |
