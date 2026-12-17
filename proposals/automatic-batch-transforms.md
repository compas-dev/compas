# Matrix consolidation and automatic batch transformations

**Status:** Proposed for review

## Public API

Put the raw batch operations in `compas.linalg`: `transform_points`,
`transform_vectors`, `transform_frames`, `world_to_local_coordinates`,
`local_to_world_coordinates`, `homogenize`, and `dehomogenize`. Each
operation has one public entry point with overloads for array and sequence inputs.
Implementation selection happens inside the operation.

`compas.geometry` owns geometry objects and operations such as
`Point.transform()`, `Frame.transform()`, and projection onto a plane.
Its implementations call the numerical operations in `compas.linalg` where
appropriate. The linalg operations consume raw coordinates, basis rows, and
matrices. Frame packing and unpacking are internal helpers.

## Matrix functions

Use `compas.linalg.matrices` for general matrix operations and add
`compas.linalg.matrices4x4` for homogeneous transformation matrices. Public
functions remain available through `compas.linalg`, with the two
transformation-specific renames below.

| Destination | Operations |
| --- | --- |
| [`matrices.py`](../src/compas/linalg/matrices.py) | Transpose, matrix products, square checks, minors, determinants, and inverses. Move `identity_matrix(dim)` here because it accepts arbitrary dimensions. |
| `matrices.py` | Dense and sparse matrix constructors from [`operators.py`](../src/compas/linalg/operators.py), including adjacency, connectivity, degree, face, Laplacian, equilibrium, and mass. Move their format selectors, result types, and conversion helpers with them. |
| `matrices.py` | Rank, nullspace, degrees of freedom, pivots, reduced row echelon form, Cholesky and LU helpers, and the existing row-wise array functions from [`decompositions.py`](../src/compas/linalg/decompositions.py). Move the dense and sparse solves with known values from [`solvers.py`](../src/compas/linalg/solvers.py) here as well. |
| `matrices4x4.py` | Transformation-matrix constructors, change-of-basis matrices, conversions between matrices and rotation or translation representations, and transformation-matrix composition and decomposition from [`transformations.py`](../src/compas/linalg/transformations.py). Rotation conversions retain support for standalone `3 × 3` blocks wherever they already accept them. |

Rename `compose_matrix` to `compose_transformation_matrix` and
`decompose_matrix` to `decompose_transformation_matrix`. These functions
compose or separate the scale, shear, Euler rotation, translation, and
perspective of a homogeneous `4 × 4` transformation. The names distinguish
them from general matrix multiplication and factorization.

`matrices4x4.py` uses the arithmetic functions in `matrices.py`.
`transformations.py` applies matrices to coordinate batches, using
`matrices4x4.py` for change-of-basis construction. Quaternion operations also
use the rotation-matrix conversions in `matrices4x4.py`. Geometry-specific
routines such as the triangular-mesh cotangent Laplacian retain their mesh
and plugin contracts in `compas.geometry` and use shared linalg operations
for their numerical work. Load SciPy inside the functions that need it and
guard SciPy types used for annotations.

## Mathematical contract

A Cartesian point `(x, y, z)` encoded at nonzero weight `w` is
`(w*x, w*y, w*z, w)`. Dehomogenization divides the first three components by
`w`. For a direction, the encoding is `(x, y, z, 0)`, and decoding preserves
the three direction components. Frame data uses weight 1 for the origin and
weight 0 for each of its two axes.

The two kernels use this convention for all supported weights. This is a
behavior change for `homogenize_numpy` with weights other than 0 and 1, and
for the reciprocal convention in `homogenize_vectors` and
`dehomogenize_vectors`.

For a transformation with final row `(0, 0, 0, 1)`, the array implementation
can apply the linear part directly to XYZ rows and add translation to points
and frame origins. The projective path retains the full four-component
calculation and division by the resulting weight. Frame coordinate conversions
retain their basis, orientation, and ordering contracts, including support
for nonsingular non-orthogonal bases.

## Dispatch and return types

The primary batch is the points, vectors, frames, or homogeneous rows. Its
representation determines the return type. The format of an accompanying
matrix or basis leaves that choice unchanged.

| Primary input | Return type | Initial dispatch policy |
| --- | --- | --- |
| Supported numerical NumPy array | NumPy array | Use the NumPy kernel and retain the array representation. |
| Python list or tuple of numeric rows | Python list | Use the Python kernel for small batches. Use NumPy when timed conversion in both directions still leaves a clear advantage. |
| Geometry objects or other structural sequences | Python list | Use the Python kernel as the default. Measure object conversion separately before introducing a crossover. |

Use per-operation cutoffs chosen from benchmarks. Selection should need only
the input kind and batch size. The decision is independent of the values and
requires no timed probe. Both kernels carry the same shape, ordering,
mutation, and failure contracts. Determine integer and floating-point
promotion, handling of empty buffers, and tolerance for numerical differences
before enabling automatic switching.

## Benchmark evidence

The local comparison used checkout `a5d1fb05eda` on Apple Silicon with Python
3.12.13, NumPy 2.5.4, and SciPy 1.18.1. It reports medians of seven warmed
timings. The table includes conversion from lists to arrays and back.

| Operation | 8 items | 1,024 items | 100,000 items |
| --- | --- | --- | --- |
| Transform points | NumPy 1.3× | NumPy 6.2× | NumPy 6.1× |
| Transform vectors | NumPy 1.3× | NumPy 5.9× | NumPy 5.7× |
| Transform frames | NumPy 2.6× | NumPy 5.5× | NumPy 5.1× |
| World to local | NumPy 3.2× | NumPy 8.0× | NumPy 7.7× |
| Local to world | NumPy 6.1× | NumPy 8.5× | NumPy 8.4× |
| Homogenize with `w=1` | Python 6.8× | Python 2.6× | Python 2.5× |
| Dehomogenize | Python 12.3× | Python 3.3× | Python 3.1× |
| Homogenize and flatten frames | Python 2.1× | Python 1.5× | Python 1.6× |
| Dehomogenize and unflatten frames | Python 6.5× | Python 3.2× | Python 2.9× |

At 100,000 points, transformation took about 205 ms in Python, 34 ms through
NumPy with lists at both ends, and 11 ms with arrays at both ends. When given
100,000 existing `Point`, `Vector`, or `Frame` objects, NumPy was 2.9–3.4×
faster including conversion back to lists. Current list-based point, vector,
and frame transforms already show a clear NumPy advantage at 32 inputs.
Standalone homogenization and dehomogenization favor Python when returning
lists. The current coordinate-system conversions favor NumPy even at one
point, so they warrant their own cutoffs.

These figures describe the existing kernels. Replacing the Python callback
in NumPy dehomogenization with masked array division and avoiding
intermediate homogeneous arrays for affine transforms can move the
crossovers. The existing NumPy world-to-local conversion includes a SciPy
linear solve. [Python implementations](../src/compas/geometry/_core/transformations.py)
and [NumPy implementations](../src/compas/linalg/transformations.py).

## Implementation and verification after review

1. Move the general matrix functions into `matrices.py` and the
   transformation-matrix functions into `matrices4x4.py`. Update direct imports
   and package exports. Check dense and sparse output formats, factorization
   reuse, existing rotation conversion shapes, and fresh-process imports of
   linalg and geometry. Apply the composition and decomposition renames with
   the caller updates and a migration note.
2. Define the shared numerical contract and cover points, directions, empty
   inputs, non-unit weights, affine and projective transformations, and
   degenerate and non-orthogonal bases. Check values, output representation,
   and input preservation for both kernels.
3. Move the raw implementations into `compas.linalg`. Replace the callback in
   NumPy dehomogenization with masked division. Check the affine fast path
   against the full projective calculation.
4. Benchmark both kernels with raw lists, existing arrays, and geometry
   objects. Include list-to-list timing around each crossover. Select
   conservative cutoffs where the gain repeats and confirm that workloads
   can retain arrays across consecutive operations.
5. Update Core callers, exports, tests, and the migration guide. Move callers
   of the five public `compas.geometry` batch transforms to `compas.linalg`
   and replace the suffixed NumPy exports with the corresponding unified
   operations. Migrate callers of the reciprocal homogenization pair
   explicitly. Record the switch to an array return for callers passing an
   array to a former sequence-returning operation.
