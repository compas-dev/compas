"""Compare the separate and unified COMPAS batch transformation kernels."""

import argparse
import csv
from math import cos
from math import sin
from statistics import median
from timeit import Timer

import numpy as np
import scipy

from compas.geometry._core import transformations as geometry
from compas.linalg import transformations as linalg


def transformed(data, matrix, weights):
    weights = np.broadcast_to(weights, data.shape[:-1])[..., None]
    xyzw = np.concatenate((data, weights), axis=-1) @ matrix.T
    w = xyzw[..., 3:]
    return xyzw[..., :3] / np.where(w == 0, 1, w)


def benchmark(operation):
    timer = Timer(operation)
    warm = timer.timeit(number=3) / 3
    iterations = max(1, min(10000, int(0.014 / warm)))
    times = [timer.timeit(number=iterations) * 1e6 / iterations for _ in range(9)]
    return median(times), min(times), max(times), iterations


def current_cases(name, call, as_list, data):
    return {
        "automatic_list": lambda: call(linalg, name, as_list, False),
        "native_array": lambda: call(linalg, name, data, True),
        "array_from_list": lambda: call(linalg, name, as_list, False, use_numpy=True),
    }


def baseline_cases(name, call, as_list, data):
    return {
        "python_list": lambda: call(geometry, name, as_list, False),
        "numpy_list": lambda: call(linalg, name + "_numpy", as_list, False).tolist(),
        "native_array": lambda: call(linalg, name + "_numpy", data, True),
        "array_from_list": lambda: call(linalg, name + "_numpy", as_list, False),
    }


def workloads(n):
    rng = np.random.default_rng(416)
    xyz = rng.uniform(-10.0, 10.0, size=(n, 3))
    angles = rng.uniform(-np.pi, np.pi, size=n)
    c, s, zero = np.cos(angles), np.sin(angles), np.zeros(n)
    frames = np.stack((xyz, np.stack((c, s, zero), axis=1), np.stack((-s, c, zero), axis=1)), axis=1)
    affine = np.array([[1.10, -0.30, 0.19, 4.5], [0.43, 0.89, 0.10, -2.1], [-0.17, 0.14, 0.82, 7.3], [0, 0, 0, 1]])
    projective = affine.copy()
    projective[-1] = [0.013, -0.009, 0.004, 1.0]
    frame = np.array([[3.1, 4.2, 5.3], [1.4, 0.3, -0.1], [0.2, 0.8, 0.4]])
    basis = np.stack((frame[1], frame[2], np.cross(frame[1], frame[2])), axis=1)
    weights = np.resize(np.array([1.0, 0.0, -2.0, 0.5]), n)
    xyzw = np.column_stack((xyz * np.where(weights == 0, 1, weights)[:, None], weights))

    def matrix_call(matrix):
        sequence = matrix.tolist()
        return lambda module, name, data, array, **kwargs: getattr(module, name)(data, matrix if array else sequence, **kwargs)

    frame_list = frame.tolist()

    def local_call(module, name, data, array, **kwargs):
        return getattr(module, name)(frame if array else frame_list, data, **kwargs)

    def simple_call(module, name, data, array, **kwargs):
        return getattr(module, name)(data, **kwargs)

    yield "points (affine)", "transform_points", matrix_call(affine), xyz, transformed(xyz, affine, 1.0)
    yield "vectors (affine)", "transform_vectors", matrix_call(affine), xyz, transformed(xyz, affine, 0.0)
    yield "frames (affine)", "transform_frames", matrix_call(affine), frames, transformed(frames, affine, [1, 0, 0])
    yield "points (projective)", "transform_points", matrix_call(projective), xyz, transformed(xyz, projective, 1.0)
    yield "world to local", "world_to_local_coordinates", local_call, xyz, np.linalg.solve(basis, (xyz - frame[0]).T).T
    yield "local to world", "local_to_world_coordinates", local_call, xyz, xyz @ basis.T + frame[0]
    yield "homogenize", "homogenize", simple_call, xyz, np.column_stack((xyz, np.ones(n)))
    yield "dehomogenize", "dehomogenize", simple_call, xyzw, xyz

    yield "geometry scale_points", "scale_points", lambda m, name, data, _: getattr(m, name)(data, 1.75), xyz, xyz * 1.75
    rotation = np.array([[cos(0.41), -sin(0.41), 0], [sin(0.41), cos(0.41), 0], [0, 0, 1]])
    origin = [3.0, 4.0, 5.0]
    yield "geometry rotate_points", "rotate_points", lambda m, name, data, _: getattr(m, name)(data, 0.41, [0, 0, 1], origin), xyz, (xyz - origin) @ rotation.T + origin


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("version", choices=("baseline", "current"))
    parser.add_argument("output")
    args = parser.parse_args()
    fields = ("version", "items", "operation", "route", "median_us", "min_us", "max_us", "calls_per_sample")

    print(f"NumPy {np.__version__}, SciPy {scipy.__version__}, COMPAS linalg from {linalg.__file__}", flush=True)
    with open(args.output, "w", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=fields)
        writer.writeheader()
        for n in (8, 1024, 100000):
            for title, name, call, data, expected in workloads(n):
                as_list = data.tolist()
                if title.startswith("geometry "):
                    cases = {"geometry_list": lambda: call(geometry, name, as_list, False)}
                elif args.version == "current":
                    cases = current_cases(name, call, as_list, data)
                else:
                    cases = baseline_cases(name, call, as_list, data)
                for route, run in cases.items():
                    result = run()
                    assert isinstance(result, np.ndarray if route in {"native_array", "array_from_list"} else list)
                    np.testing.assert_allclose(result, expected, rtol=1e-10, atol=1e-10)
                    del result
                    center, low, high, iterations = benchmark(run)
                    writer.writerow(dict(zip(fields, (args.version, n, title, route, center, low, high, iterations))))
                output.flush()
                print(f"{args.version:8} {n:6d}  {title}", flush=True)


if __name__ == "__main__":
    main()
