# Batch transformation benchmark

The baseline uses `ec180e7d01c`, with separate Python and NumPy functions.
The new run uses the unified implementation with `use_numpy` at `c1e98de79e5`.
Both ran on Apple Silicon (arm64) with Python 3.12.13, NumPy 2.5.4,
SciPy 1.18.1, and one BLAS thread configured.

The workloads use independently generated points and frame orientations,
an affine matrix with a translation, a projective matrix, and an oblique
coordinate system. Each reported time is the median of nine warmed samples.
Data generation is outside the timed call. Each route is checked against
the same numerical reference before timing. Encoding is timed at weight
one so both implementations encode the same rows. Decoding uses a mix
of zero and nonzero weights.

At 100,000 points, the affine transform was 6.13× faster with existing
arrays, 1.60× faster when converting a list to an array, and 1.29× faster
with lists at both ends. Large existing-array inputs took longer with the
new local-to-world and homogenization routines.

## Timings

Each cell shows the current time and the speedup against the matching
baseline. A ratio below 1× means the current implementation took longer.
For list output, the baseline is the faster of the previous Python route
and the previous NumPy route including conversion back to lists.

### Lists in and out with automatic dispatch

| Operation | 8 items | 1,024 items | 100,000 items |
| --- | ---: | ---: | ---: |
| points (affine) | 2.88 µs (4.36×) | 246.12 µs (1.43×) | 26.27 ms (1.29×) |
| vectors (affine) | 2.86 µs (4.34×) | 233.99 µs (1.44×) | 25.15 ms (1.32×) |
| frames (affine) | 9.45 µs (2.12×) | 938.80 µs (1.24×) | 97.24 ms (1.26×) |
| points (projective) | 3.51 µs (3.55×) | 260.02 µs (1.29×) | 27.78 ms (1.23×) |
| world to local | 6.89 µs (4.61×) | 239.09 µs (1.15×) | 25.26 ms (1.00×) |
| local to world | 3.47 µs (4.79×) | 243.00 µs (1.05×) | 24.60 ms (0.96×) |
| homogenize | 0.76 µs (1.01×) | 87.89 µs (1.07×) | 9.64 ms (1.06×) |
| dehomogenize | 0.81 µs (0.94×) | 107.32 µs (0.91×) | 12.01 ms (0.98×) |

### NumPy arrays in and out

| Operation | 8 items | 1,024 items | 100,000 items |
| --- | ---: | ---: | ---: |
| points (affine) | 3.98 µs (2.42×) | 17.25 µs (6.46×) | 1.70 ms (6.13×) |
| vectors (affine) | 2.64 µs (3.61×) | 10.20 µs (10.65×) | 1.08 ms (10.48×) |
| frames (affine) | 5.34 µs (2.46×) | 71.55 µs (4.28×) | 6.87 ms (4.91×) |
| points (projective) | 5.81 µs (1.68×) | 37.13 µs (3.00×) | 3.78 ms (3.04×) |
| world to local | 7.49 µs (3.72×) | 23.75 µs (1.78×) | 1.80 ms (1.28×) |
| local to world | 7.74 µs (1.74×) | 21.29 µs (1.19×) | 1.61 ms (0.65×) |
| homogenize | 1.78 µs (1.41×) | 7.21 µs (1.10×) | 946.62 µs (0.72×) |
| dehomogenize | 2.78 µs (2.28×) | 18.15 µs (4.90×) | 1.62 ms (5.24×) |

### Lists in and NumPy arrays out

The current implementation uses `use_numpy=True`. The baseline calls the
former `_numpy` operation directly with the same list input.

| Operation | 8 items | 1,024 items | 100,000 items |
| --- | ---: | ---: | ---: |
| points (affine) | 7.10 µs (1.69×) | 173.82 µs (1.52×) | 17.01 ms (1.60×) |
| vectors (affine) | 5.78 µs (2.07×) | 164.49 µs (1.60×) | 16.41 ms (1.59×) |
| frames (affine) | 11.61 µs (1.57×) | 645.23 µs (1.37×) | 63.16 ms (1.44×) |
| points (projective) | 8.92 µs (1.35×) | 193.70 µs (1.39×) | 18.87 ms (1.38×) |
| world to local | 6.24 µs (4.83×) | 172.53 µs (1.17×) | 16.79 ms (1.04×) |
| local to world | 7.86 µs (2.05×) | 173.39 µs (1.04×) | 17.20 ms (0.95×) |
| homogenize | 3.46 µs (1.15×) | 171.26 µs (0.92×) | 16.46 ms (0.97×) |
| dehomogenize | 4.50 µs (1.84×) | 200.05 µs (1.32×) | 19.44 ms (1.33×) |

### Geometry Core with lists in and out

| Operation | 8 items | 1,024 items | 100,000 items |
| --- | ---: | ---: | ---: |
| scale_points | 3.75 µs (4.91×) | 257.89 µs (7.99×) | 24.66 ms (8.25×) |
| rotate_points | 8.49 µs (2.80×) | 261.30 µs (7.90×) | 24.49 ms (8.40×) |

## Reproduce

From the repository root in the `compas3` environment, extract the baseline
source into a temporary directory and run both variants sequentially.

```sh
bench_dir=$(mktemp -d)
mkdir "$bench_dir/baseline"
git archive ec180e7d01c src | tar -xf - -C "$bench_dir/baseline"
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
PYTHONPATH="$bench_dir/baseline/src" python benchmarks/batch_transforms.py baseline "$bench_dir/baseline.csv"
PYTHONPATH="$PWD/src" python benchmarks/batch_transforms.py current "$bench_dir/current.csv"
```

Each CSV includes the median, minimum, and maximum per-call time in
microseconds and the number of calls in each sample.
