# Matrix consolidation and automatic batch transformations

**Status:** Implemented on `implementation/automatic-batch-transforms`

## Public API

The raw batch operations in `compas.linalg` are
`transform_points_with_matrix4x4`, `transform_vectors_with_matrix4x4`,
`transform_frames_with_matrix4x4`, `world_to_local_coordinates`,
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
functions remain available through `compas.linalg`, with the
transformation-specific renames below.

| Destination | Operations |
| --- | --- |
| [`matrices.py`](../src/compas/linalg/matrices.py) | Transpose, matrix products, square checks, minors, determinants, and inverses. Move `identity_matrix(dim)` here because it accepts arbitrary dimensions. |
| `matrices.py` | Dense and sparse matrix constructors formerly in `operators.py`, including adjacency, connectivity, degree, face, Laplacian, equilibrium, and mass. Their formats, `MatrixLike` type alias, and conversion helpers are defined here too. |
| `matrices.py` | Rank, nullspace, degrees of freedom, pivots, reduced row echelon form, Cholesky and LU helpers, row-wise array functions, and dense and sparse solves with known values formerly in `decompositions.py` and `solvers.py`. |
| [`matrices4x4.py`](../src/compas/linalg/matrices4x4.py) | Transformation-matrix constructors, change-of-basis matrices, conversions between matrices and rotation or translation representations, and transformation-matrix composition and decomposition. Rotation conversions retain support for standalone `3 × 3` blocks. |

`compose_matrix4x4` and `decompose_matrix4x4` compose or separate the
scale, shear, Euler rotation, translation, and perspective of a homogeneous
`4 × 4` transformation. `translation_from_matrix4x4` extracts its
translation column.

`matrices4x4.py` uses the arithmetic functions in `matrices.py`.
`transformations.py` applies matrices to coordinate batches and converts
coordinates using basis vectors. Quaternion operations use the
rotation-matrix conversions in `matrices4x4.py`. Geometry-specific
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

## Cutoffs for the implemented kernels

With the optimized kernels on the same machine, affine point and vector
transforms and local-to-world conversion favored Python at 64 rows. At
256 rows, NumPy was 1.10–1.16× faster, including conversion back to
lists. The frame transform was 1.28× faster with NumPy at 64 frames.
World-to-local conversion was 1.79× faster with NumPy at eight points.
These sizes are the dispatch cutoffs for raw sequences. Standalone
homogenization and dehomogenization keep the Python kernel for sequences.
On the 100,000-point affine workload, the array-to-array path took about
1.6 ms and the list-to-list path through NumPy took about 25 ms.

The [migration guide](../docs/getting-started/migration.md) maps the
previous function names to the implemented API and describes the
homogeneous-coordinate convention.
