from io import BytesIO
from math import pi

import numpy as np
import pytest

import compas
from compas.files import read_ply_arrays
from compas.files import write_ply_arrays
from compas.geometry import GaussianSplats
from compas.geometry import Reflection
from compas.geometry import Rotation
from compas.geometry import Scale
from compas.geometry import Transformation
from compas.geometry import Translation
from compas.geometry import Plane


def random_splats(count=20, degree=3, seed=1):
    rng = np.random.default_rng(seed)
    rotations = rng.normal(size=(count, 4))
    rotations /= np.linalg.norm(rotations, axis=1, keepdims=True)
    return GaussianSplats(
        positions=rng.normal(size=(count, 3)),
        scales=rng.uniform(0.01, 0.5, size=(count, 3)),
        rotations=rotations,
        opacities=rng.uniform(0.05, 0.95, size=count),
        sh=rng.normal(scale=0.3, size=(count, (degree + 1) ** 2, 3)),
    )


def rotation_matrices(quaternions):
    w, x, y, z = (quaternions / np.linalg.norm(quaternions, axis=1, keepdims=True)).T
    return np.stack(
        [
            np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], axis=-1),
            np.stack([2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], axis=-1),
            np.stack([2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], axis=-1),
        ],
        axis=1,
    )


def covariances(splats):
    rotations = rotation_matrices(splats.rotations)
    return rotations @ (splats.scales[:, :, None] ** 2 * np.transpose(rotations, (0, 2, 1)))


def evaluate_colors(sh, direction):
    """Evaluate spherical harmonic colors as in the reference implementation of 3D Gaussian splatting."""
    x, y, z = direction
    xx, yy, zz = x * x, y * y, z * z
    basis = [0.28209479177387814, -0.4886025119029199 * y, 0.4886025119029199 * z, -0.4886025119029199 * x]
    basis += [
        1.0925484305920792 * x * y,
        -1.0925484305920792 * y * z,
        0.31539156525252005 * (2 * zz - xx - yy),
        -1.0925484305920792 * x * z,
        0.5462742152960396 * (xx - yy),
    ]
    basis += [
        -0.5900435899266435 * y * (3 * xx - yy),
        2.890611442640554 * x * y * z,
        -0.4570457994644658 * y * (4 * zz - xx - yy),
        0.3731763325901154 * z * (2 * zz - 3 * xx - 3 * yy),
        -0.4570457994644658 * x * (4 * zz - xx - yy),
        1.445305721320277 * z * (xx - yy),
        -0.5900435899266435 * x * (xx - 3 * yy),
    ]
    return 0.5 + np.einsum("k,nkc->nc", np.array(basis[: sh.shape[1]]), sh)


SIMILARITIES = {
    "rotation": Rotation.from_axis_and_angle([1, 2, 3], 0.7),
    "rotation-scale-translation": Translation.from_vector([1, -2, 3]) * Rotation.from_axis_and_angle([0, 1, 1], 2.1) * Scale.from_factors([2.5, 2.5, 2.5]),
    "reflection": Reflection.from_plane(Plane([0, 0, 0], [1, 1, 0])),
    "point-reflection": Scale.from_factors([-1, -1, -1]),
}


def test_construction_validates_shapes():
    splats = random_splats(count=3, degree=1)
    with pytest.raises(ValueError, match="scales"):
        GaussianSplats(splats.positions, splats.scales[:2], splats.rotations, splats.opacities, splats.sh)
    with pytest.raises(ValueError, match="sh"):
        GaussianSplats(splats.positions, splats.scales, splats.rotations, splats.opacities, splats.sh[:, :3])


def test_properties():
    splats = random_splats(count=5, degree=2)
    assert len(splats) == 5
    assert splats.degree == 2
    assert splats.colors.shape == (5, 3)
    assert np.allclose(splats.colors, np.clip(0.5 + 0.28209479177387814 * splats.sh[:, 0], 0, 1))
    assert len(splats.to_pointcloud()) == 5
    box = splats.aabb
    assert np.allclose([box.xsize, box.ysize, box.zsize], np.ptp(splats.positions, axis=0))


def test_data_roundtrip():
    splats = random_splats(count=4, degree=1)
    splats.antialiased = True
    other = compas.json_loads(compas.json_dumps(splats))
    assert other == splats
    assert other.antialiased


def test_select():
    splats = random_splats(count=6)
    subset = splats.select(splats.opacities > 0.5)
    assert len(subset) == int(np.sum(splats.opacities > 0.5))
    assert np.array_equal(splats.select([4, 1]).positions, splats.positions[[4, 1]])


@pytest.mark.parametrize("name", list(SIMILARITIES))
def test_transform_maps_positions_and_covariances(name):
    T = SIMILARITIES[name]
    matrix = np.array(T.matrix)
    splats = random_splats()
    before = covariances(splats)
    positions = splats.positions.copy()
    splats.transform(T)
    assert np.allclose(splats.positions, positions @ matrix[:3, :3].T + matrix[:3, 3])
    expected = matrix[:3, :3] @ before @ matrix[:3, :3].T
    assert np.allclose(covariances(splats), expected)


@pytest.mark.parametrize("name", list(SIMILARITIES))
def test_transform_rotates_view_dependent_colors(name):
    T = SIMILARITIES[name]
    linear = np.array(T.matrix)[:3, :3]
    orthogonal = linear / np.cbrt(abs(np.linalg.det(linear)))
    splats = random_splats()
    sh = splats.sh.copy()
    splats.transform(T)
    for direction in np.random.default_rng(2).normal(size=(10, 3)):
        direction /= np.linalg.norm(direction)
        assert np.allclose(evaluate_colors(splats.sh, orthogonal @ direction), evaluate_colors(sh, direction))


def test_translation_keeps_rotations_and_colors():
    splats = random_splats()
    rotations, sh = splats.rotations.copy(), splats.sh.copy()
    splats.transform(Translation.from_vector([1, 2, 3]))
    assert np.array_equal(splats.rotations, rotations)
    assert np.array_equal(splats.sh, sh)


def test_transform_rejects_non_similarities():
    splats = random_splats()
    positions = splats.positions.copy()
    for T in (Scale.from_factors([1, 2, 1]), Transformation.from_matrix([[1, 0.5, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]])):
        with pytest.raises(ValueError):
            splats.transform(T)
    assert np.array_equal(splats.positions, positions)


def test_degree_four_colors_cannot_be_rotated_but_can_be_moved():
    splats = random_splats(degree=4)
    positions = splats.positions.copy()
    with pytest.raises(NotImplementedError):
        splats.transform(Rotation.from_axis_and_angle([0, 0, 1], pi / 3))
    assert np.array_equal(splats.positions, positions)
    splats.transform(Translation.from_vector([1, 0, 0]) * Scale.from_factors([2, 2, 2]))
    assert np.allclose(splats.positions, 2 * positions + [1, 0, 0])


@pytest.mark.parametrize("degree", [0, 1, 3])
def test_ply_roundtrip(degree):
    splats = random_splats(degree=degree)
    stream = BytesIO()
    splats.to_ply(stream)
    other = GaussianSplats.from_ply(BytesIO(stream.getvalue()))
    assert other.degree == degree
    for name in ("positions", "scales", "rotations", "opacities", "sh"):
        assert np.allclose(getattr(other, name), getattr(splats, name), rtol=1e-5, atol=1e-6), name


def test_ply_layout_of_reference_implementation():
    splats = random_splats(count=2, degree=1)
    stream = BytesIO()
    splats.to_ply(stream)
    vertices = read_ply_arrays(BytesIO(stream.getvalue()))["vertex"]
    names = list(vertices.dtype.names or ())
    assert names[:9] == ["x", "y", "z", "nx", "ny", "nz", "f_dc_0", "f_dc_1", "f_dc_2"]
    assert names[-8:] == ["opacity", "scale_0", "scale_1", "scale_2", "rot_0", "rot_1", "rot_2", "rot_3"]
    # The coefficients of the red channel come first, then green, then blue.
    assert np.allclose(vertices["f_rest_0"], splats.sh[:, 1, 0])
    assert np.allclose(vertices["f_rest_2"], splats.sh[:, 3, 0])
    assert np.allclose(vertices["f_rest_3"], splats.sh[:, 1, 1])
    assert np.allclose(vertices["f_rest_8"], splats.sh[:, 3, 2])
    assert np.allclose(vertices["scale_0"], np.log(splats.scales[:, 0]))
    assert np.allclose(vertices["opacity"], np.log(splats.opacities / (1 - splats.opacities)), atol=1e-5)


def test_ply_without_splat_properties_is_rejected():
    stream = BytesIO()
    write_ply_arrays(stream, {"vertex": np.zeros(2, dtype=[("x", "f4"), ("y", "f4"), ("z", "f4")])})
    with pytest.raises(ValueError, match="Missing vertex properties"):
        GaussianSplats.from_ply(BytesIO(stream.getvalue()))
