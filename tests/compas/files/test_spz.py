import gzip
import struct
from io import BytesIO

import numpy as np
import pytest

from compas.files import SPZError
from compas.files import read_spz
from compas.files import write_spz
from compas.geometry import GaussianSplats


def has_zstd():
    try:
        from compression import zstd  # noqa: F401  # pyright: ignore[reportMissingImports]
    except ImportError:
        try:
            import zstandard  # noqa: F401  # pyright: ignore[reportMissingImports]
        except ImportError:
            return False
    return True


requires_zstd = pytest.mark.skipif(not has_zstd(), reason="Requires Python 3.14 or the zstandard package.")


def random_splats(count=50, degree=3, seed=3):
    rng = np.random.default_rng(seed)
    rotations = rng.normal(size=(count, 4))
    rotations /= np.linalg.norm(rotations, axis=1, keepdims=True)
    return GaussianSplats(
        positions=rng.uniform(-100, 100, size=(count, 3)),
        scales=rng.uniform(0.001, 1.0, size=(count, 3)),
        rotations=rotations,
        opacities=rng.uniform(0, 1, size=count),
        sh=rng.uniform(-0.9, 0.9, size=(count, (degree + 1) ** 2, 3)),
    )


def roundtrip(splats, **kwargs):
    stream = BytesIO()
    write_spz(stream, splats, **kwargs)
    return read_spz(BytesIO(stream.getvalue()))


def rotation_error(a, b):
    return np.minimum(np.linalg.norm(a - b, axis=1), np.linalg.norm(a + b, axis=1)).max()


def assert_close_to_quantization(result, splats, rotation_tolerance):
    assert np.abs(result.positions - splats.positions).max() <= 0.5 / 4096 + 1e-6
    assert np.abs(np.log(result.scales) - np.log(splats.scales)).max() <= 0.5 / 16 + 1e-6
    assert np.abs(result.opacities - splats.opacities).max() <= 0.5 / 255 + 1e-6
    assert np.abs(result.sh[:, 0] - splats.sh[:, 0]).max() <= 0.5 / (0.15 * 255) + 1e-6
    # Coefficients are rounded to 1/128 and then to buckets of 8 or 16 steps for 5 or 4 bits.
    if splats.degree:
        assert np.abs(result.sh[:, 1:4] - splats.sh[:, 1:4]).max() <= 4.5 / 128 + 1e-6
    if splats.degree > 1:
        assert np.abs(result.sh[:, 4:] - splats.sh[:, 4:]).max() <= 8.5 / 128 + 1e-6
    assert rotation_error(result.rotations, splats.rotations) <= rotation_tolerance


@pytest.mark.parametrize("version, rotation_tolerance", [(2, 0.1), (3, 0.003)])
@pytest.mark.parametrize("degree", [0, 1, 2, 3, 4])
def test_legacy_roundtrip(version, rotation_tolerance, degree):
    splats = random_splats(degree=degree)
    result = roundtrip(splats, version=version)
    assert len(result) == len(splats)
    assert result.degree == degree
    assert_close_to_quantization(result, splats, rotation_tolerance)


@requires_zstd
@pytest.mark.parametrize("degree", [0, 3, 4])
def test_version_4_roundtrip_matches_version_3(degree):
    splats = random_splats(degree=degree)
    assert roundtrip(splats, version=4) == roundtrip(splats, version=3)


@requires_zstd
def test_version_4_ignores_extension_frames_after_a_stream():
    from compas.files.spz import HEADER
    from compas.files.spz import TOC_ENTRY

    stream = BytesIO()
    write_spz(stream, random_splats(count=5, degree=1), version=4)
    data = stream.getvalue()
    toc_offset = HEADER.unpack_from(data)[7]
    compressed_size, size = TOC_ENTRY.unpack_from(data, toc_offset)
    start = toc_offset + HEADER.unpack_from(data)[6] * TOC_ENTRY.size
    frame = struct.pack("<II", 0x184D2A53, 4) + b"meta"
    patched = (
        data[:toc_offset]
        + TOC_ENTRY.pack(compressed_size + len(frame), size)
        + data[toc_offset + TOC_ENTRY.size : start + compressed_size]
        + frame
        + data[start + compressed_size :]
    )
    assert read_spz(BytesIO(patched)) == read_spz(BytesIO(data))


@pytest.mark.skipif(has_zstd(), reason="Zstandard is available.")
def test_version_4_requires_zstd():
    with pytest.raises(ImportError, match="Zstandard"):
        write_spz(BytesIO(), random_splats(count=1), version=4)


def test_decoding_of_a_hand_assembled_version_3_file():
    # One splat at (1, -1, 0.5) with an opacity of 1, the base color (1, 1, 1),
    # unit scales, and a rotation about X with x = 0.5 in (x, y, z, w) order.
    header = struct.pack("<IIIBBBB", 0x5053474E, 3, 1, 0, 12, 1, 0)
    positions = bytes([0x00, 0x10, 0x00]) + bytes([0x00, 0xF0, 0xFF]) + bytes([0x00, 0x08, 0x00])
    alphas = bytes([255])
    color = round(0.5 / 0.28209479177387814 * 0.15 * 255 + 127.5)
    colors = bytes([color] * 3)
    scales = bytes([160] * 3)
    magnitude = int(511 * 0.5 / 0.7071067811865476 + 0.5)
    rotations = struct.pack("<I", (3 << 30) | (magnitude << 20))
    splats = read_spz(BytesIO(gzip.compress(header + positions + alphas + colors + scales + rotations)))

    assert splats.positions.tolist() == [[1.0, -1.0, 0.5]]
    assert splats.opacities.tolist() == [1.0]
    assert np.allclose(splats.colors, 1.0, atol=0.01)
    assert np.allclose(splats.scales, 1.0)
    x = 0.7071067811865476 * magnitude / 511
    assert np.allclose(splats.rotations, [[np.sqrt(1 - x * x), x, 0, 0]], atol=1e-6)
    assert splats.antialiased


def test_quaternion_sign_is_irrelevant():
    splats = random_splats(count=10, degree=0)
    flipped = GaussianSplats(splats.positions, splats.scales, -splats.rotations, splats.opacities, splats.sh)
    assert roundtrip(flipped) == roundtrip(splats)


def test_antialiased_flag_roundtrip():
    splats = random_splats(count=2, degree=0)
    assert not roundtrip(splats).antialiased
    splats.antialiased = True
    assert roundtrip(splats).antialiased


def test_empty_splats():
    empty = GaussianSplats(np.zeros((0, 3)), np.ones((0, 3)), np.zeros((0, 4)), np.zeros(0), np.zeros((0, 1, 3)))
    assert len(roundtrip(empty)) == 0


def test_class_methods(tmp_path):
    splats = random_splats(count=5)
    path = tmp_path / "splats.spz"
    splats.to_spz(path)
    assert GaussianSplats.from_spz(path) == read_spz(path)


def test_positions_outside_the_fixed_point_range_are_rejected():
    splats = random_splats(count=2)
    splats.positions[0, 0] = 2048
    with pytest.raises(ValueError, match="2048"):
        write_spz(BytesIO(), splats)
    write_spz(BytesIO(), splats, fractional_bits=10)


@pytest.mark.parametrize("kwargs", [{"version": 1}, {"version": 5}, {"fractional_bits": 24}, {"sh1_bits": 0}, {"sh_rest_bits": 9}])
def test_invalid_parameters_are_rejected(kwargs):
    with pytest.raises(ValueError):
        write_spz(BytesIO(), random_splats(count=1), **kwargs)


def test_invalid_data_is_rejected():
    valid = BytesIO()
    write_spz(valid, random_splats(count=3))
    data = gzip.decompress(valid.getvalue())
    for source in (
        b"not spz",
        b"\x1f\x8b broken",
        gzip.compress(data[:-1]),
        gzip.compress(struct.pack("<I", 1) + data[4:]),
        gzip.compress(data[:4] + struct.pack("<I", 1) + data[8:]),
    ):
        with pytest.raises(SPZError):
            read_spz(BytesIO(source))
