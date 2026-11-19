"""Reading and writing Gaussian splats in the SPZ format.

SPZ is a compressed format for Gaussian splats by Niantic[^1]. Versions 2 and 3
compress the whole file with gzip. Version 4 compresses each attribute
separately with Zstandard.

[^1]: [https://github.com/nianticlabs/spz](https://github.com/nianticlabs/spz)

"""

import gzip
import struct
from collections.abc import Callable
from typing import TYPE_CHECKING

from compas import _iotools

if TYPE_CHECKING:
    import numpy

    from compas.geometry import GaussianSplats

MAGIC = 0x5053474E
LEGACY_HEADER = struct.Struct("<IIIBBBB")
HEADER = struct.Struct("<IIIBBBBI12s")
TOC_ENTRY = struct.Struct("<QQ")
COLOR_SCALE = 0.15
SQRT1_2 = 0.7071067811865476
FLAG_ANTIALIASED = 0x1


class SPZError(ValueError):
    """Error raised for invalid or unsupported SPZ data."""


def read_spz(source: _iotools.IOSource) -> "GaussianSplats":
    """Read Gaussian splats from an SPZ source.

    Parameters
    ----------
    source
        Path, URL, or binary stream containing SPZ data.

    Returns
    -------
    GaussianSplats
        The splats, with 32-bit floating-point values.

    Raises
    ------
    SPZError
        If the source is not valid SPZ data of version 2, 3, or 4.
    ImportError
        If the source is of version 4 and Zstandard is not available.

    Notes
    -----
    Version 4 uses Zstandard compression. It requires Python 3.14 or newer,
    or the [`zstandard`](https://pypi.org/project/zstandard/) package.

    Coordinates are read as stored, without conversion. SPZ files written by
    the tools of Niantic usually use the right-up-back convention of OpenGL,
    whereas PLY files of training tools usually use the right-down-forward
    convention of COLMAP. A rotation of 180 degrees about the X axis converts
    between the two.

    """
    data = _iotools.read_bytes(source)
    if data[:4] == struct.pack("<I", MAGIC):
        return _read_streams(data)
    if data[:2] == b"\x1f\x8b":
        try:
            data = gzip.decompress(data)
        except (OSError, EOFError) as error:
            raise SPZError("Invalid gzip-compressed SPZ data.") from error
        return _read_legacy(data)
    raise SPZError("Not an SPZ file.")


def write_spz(
    target: _iotools.IOTarget,
    splats: "GaussianSplats",
    version: int = 3,
    fractional_bits: int = 12,
    sh1_bits: int = 5,
    sh_rest_bits: int = 4,
) -> None:
    """Write Gaussian splats to an SPZ file.

    Parameters
    ----------
    target
        Path or writable binary stream.
    splats
        The splats to write.
    version
        The SPZ version, 2, 3, or 4. Versions 2 and 3 are readable by more
        applications. Version 4 requires Zstandard, see
        [`read_spz`][compas.files.read_spz].
    fractional_bits
        The number of fractional bits of the 24-bit fixed-point positions.
        With the default of 12 bits, positions have a resolution of 1/4096
        and coordinates must be smaller than 2048 in absolute value.
    sh1_bits
        The number of bits kept for the spherical harmonic coefficients of
        degree 1, between 1 and 8.
    sh_rest_bits
        The number of bits kept for the spherical harmonic coefficients of
        degrees 2 and higher, between 1 and 8.

    Raises
    ------
    ValueError
        If a parameter is out of range, or a position cannot be represented
        with the given number of fractional bits.
    ImportError
        If the version is 4 and Zstandard is not available.

    Notes
    -----
    SPZ is a lossy format. Positions are stored as fixed-point numbers, and the
    other values with 8 bits or less per component.

    """
    import numpy as np

    if version not in (2, 3, 4):
        raise ValueError(f"Unsupported SPZ version: {version}.")
    if not 0 <= fractional_bits <= 23:
        raise ValueError("fractional_bits should be between 0 and 23.")
    if not (1 <= sh1_bits <= 8 and 1 <= sh_rest_bits <= 8):
        raise ValueError("sh1_bits and sh_rest_bits should be between 1 and 8.")

    count, degree = len(splats), splats.degree
    fixed = _round(np.asarray(splats.positions, dtype=np.float64) * (1 << fractional_bits)).astype(np.int64)
    if fixed.size and (fixed.min() < -(1 << 23) or fixed.max() >= 1 << 23):
        limit = 2 ** (23 - fractional_bits)
        raise ValueError(f"Positions should be smaller than {limit} in absolute value with {fractional_bits} fractional bits.")
    fixed = fixed & 0xFFFFFF
    positions = np.stack([fixed & 0xFF, (fixed >> 8) & 0xFF, (fixed >> 16) & 0xFF], axis=-1).astype(np.uint8)

    sh = np.asarray(splats.sh[:, 1:, :], dtype=np.float64).reshape(count, 3 * ((degree + 1) ** 2 - 1))
    bits = np.full(sh.shape[1], sh_rest_bits)
    bits[:9] = sh1_bits
    streams = [
        positions.tobytes(),
        _to_uint8(np.asarray(splats.opacities, dtype=np.float64) * 255.0).tobytes(),
        _to_uint8(np.asarray(splats.sh[:, 0, :], dtype=np.float64) * (COLOR_SCALE * 255.0) + 127.5).tobytes(),
        _to_uint8((np.log(np.asarray(splats.scales, dtype=np.float64)) + 10.0) * 16.0).tobytes(),
        _pack_rotations_first_three(splats.rotations) if version == 2 else _pack_rotations_smallest_three(splats.rotations),
        _quantize_sh(sh, bits).tobytes(),
    ]
    flags = FLAG_ANTIALIASED if splats.antialiased else 0

    if version < 4:
        header = LEGACY_HEADER.pack(MAGIC, version, count, degree, fractional_bits, flags, 0)
        data = gzip.compress(header + b"".join(streams), mtime=0)
    else:
        compress, _ = _zstd()
        streams = [stream for stream in streams if stream]
        compressed = [compress(stream) for stream in streams]
        header = HEADER.pack(MAGIC, 4, count, degree, fractional_bits, flags, len(streams), HEADER.size, bytes(12))
        toc = b"".join(TOC_ENTRY.pack(len(c), len(s)) for c, s in zip(compressed, streams))
        data = header + toc + b"".join(compressed)
    _iotools.write_bytes(target, data)


# ==============================================================================
# Reading
# ==============================================================================


def _read_legacy(data: bytes) -> "GaussianSplats":
    if len(data) < LEGACY_HEADER.size:
        raise SPZError("SPZ data is too short for its header.")
    magic, version, count, degree, fractional_bits, flags, _ = LEGACY_HEADER.unpack_from(data)
    if magic != MAGIC:
        raise SPZError("Not an SPZ file.")
    if version not in (2, 3):
        raise SPZError(f"Unsupported SPZ version: {version}.")
    sizes = _stream_sizes(count, degree, version)
    if LEGACY_HEADER.size + sum(sizes) > len(data):
        raise SPZError("SPZ data is shorter than its header declares.")
    streams = []
    offset = LEGACY_HEADER.size
    for size in sizes:
        streams.append(data[offset : offset + size])
        offset += size
    return _decode(streams, count, degree, fractional_bits, flags, version)


def _read_streams(data: bytes) -> "GaussianSplats":
    if len(data) < HEADER.size:
        raise SPZError("SPZ data is too short for its header.")
    _, version, count, degree, fractional_bits, flags, stream_count, toc_offset, _ = HEADER.unpack_from(data)
    if version != 4:
        raise SPZError(f"Unsupported SPZ version: {version}.")
    sizes = _stream_sizes(count, degree, version)
    if stream_count != sum(1 for size in sizes if size):
        raise SPZError("The number of SPZ streams does not match the number of attributes.")
    offset = toc_offset + stream_count * TOC_ENTRY.size
    if toc_offset < HEADER.size or offset > len(data):
        raise SPZError("Invalid SPZ table of contents.")
    _, decompress = _zstd()
    decoded = []
    for index in range(stream_count):
        compressed_size, size = TOC_ENTRY.unpack_from(data, toc_offset + index * TOC_ENTRY.size)
        if offset + compressed_size > len(data):
            raise SPZError("SPZ data is shorter than its table of contents declares.")
        stream = decompress(data[offset : offset + compressed_size])
        if len(stream) != size:
            raise SPZError("An SPZ stream does not have the size declared in the table of contents.")
        decoded.append(stream)
        offset += compressed_size
    streams = [decoded.pop(0) if size else b"" for size in sizes]
    if [len(stream) for stream in streams] != sizes:
        raise SPZError("The sizes of the SPZ streams do not match the number of splats.")
    return _decode(streams, count, degree, fractional_bits, flags, version)


def _stream_sizes(count: int, degree: int, version: int) -> list[int]:
    if degree > 4:
        raise SPZError(f"Unsupported spherical harmonic degree: {degree}.")
    coefficients = (degree + 1) ** 2 - 1
    return [count * 9, count, count * 3, count * 3, count * (3 if version == 2 else 4), count * coefficients * 3]


def _decode(streams: list[bytes], count: int, degree: int, fractional_bits: int, flags: int, version: int) -> "GaussianSplats":
    import numpy as np

    from compas.geometry import GaussianSplats

    positions, alphas, colors, scales, rotations, sh = (np.frombuffer(stream, dtype=np.uint8) for stream in streams)
    fixed = positions.reshape(-1, 3).astype(np.int32)
    fixed = fixed[:, 0] | (fixed[:, 1] << 8) | (fixed[:, 2] << 16)
    fixed = np.where(fixed & 0x800000, fixed - (1 << 24), fixed)
    coefficients = np.empty((count, (degree + 1) ** 2, 3), dtype=np.float32)
    coefficients[:, 0, :] = (colors.reshape(count, 3) / 255.0 - 0.5) / COLOR_SCALE
    coefficients[:, 1:, :] = ((sh.astype(np.float32) - 128.0) / 128.0).reshape(count, (degree + 1) ** 2 - 1, 3)
    return GaussianSplats(
        positions=(fixed.reshape(count, 3) / float(1 << fractional_bits)).astype(np.float32),
        scales=np.exp(scales.reshape(count, 3) / 16.0 - 10.0).astype(np.float32),
        rotations=(_unpack_rotations_first_three(rotations) if version == 2 else _unpack_rotations_smallest_three(rotations)).astype(np.float32),
        opacities=(alphas / 255.0).astype(np.float32),
        sh=coefficients,
        antialiased=bool(flags & FLAG_ANTIALIASED),
    )


# ==============================================================================
# Encodings
# ==============================================================================


def _round(values: "numpy.ndarray") -> "numpy.ndarray":
    """Round half away from zero, as the reference implementation does."""
    import numpy as np

    return np.sign(values) * np.floor(np.abs(values) + 0.5)


def _to_uint8(values: "numpy.ndarray") -> "numpy.ndarray":
    import numpy as np

    return np.clip(_round(values), 0, 255).astype(np.uint8)


def _quantize_sh(values: "numpy.ndarray", bits: "numpy.ndarray") -> "numpy.ndarray":
    import numpy as np

    quantized = (_round(values * 128.0) + 128.0).astype(np.int64)
    bucket = (1 << (8 - bits)).astype(np.int64)
    quantized = (quantized + bucket // 2) // bucket * bucket
    return np.clip(quantized, 0, 255).astype(np.uint8)


def _xyzw(rotations: "numpy.ndarray") -> "numpy.ndarray":
    import numpy as np

    # Normalize in single precision, in the order of the reference implementation, so that
    # nearly equal components select the same largest component in the smallest-three encoding.
    x, y, z, w = np.asarray(rotations, dtype=np.float32)[:, [1, 2, 3, 0]].T
    norms = np.sqrt(x * x + y * y + z * z + w * w)
    quaternions = np.stack([x, y, z, w], axis=1)
    return quaternions / np.where(norms > 0, norms, np.float32(1.0))[:, None]


def _pack_rotations_first_three(rotations: "numpy.ndarray") -> bytes:
    import numpy as np

    quaternions = _xyzw(rotations)
    quaternions = quaternions * np.where(quaternions[:, 3:] < 0, -127.5, 127.5) + 127.5
    return _to_uint8(quaternions[:, :3]).tobytes()


def _unpack_rotations_first_three(data: "numpy.ndarray") -> "numpy.ndarray":
    import numpy as np

    xyz = data.reshape(-1, 3) / 127.5 - 1.0
    w = np.sqrt(np.maximum(0.0, 1.0 - np.sum(xyz * xyz, axis=1)))
    return np.column_stack([w, xyz])


def _pack_rotations_smallest_three(rotations: "numpy.ndarray") -> bytes:
    import numpy as np

    quaternions = _xyzw(rotations)
    largest = np.argmax(np.abs(quaternions), axis=1)
    negate = quaternions[np.arange(len(quaternions)), largest] < 0
    packed = largest.astype(np.uint32)
    for i in range(4):
        magnitude = np.clip(np.float32(511.0) * (np.abs(quaternions[:, i]) / np.float32(SQRT1_2)) + np.float32(0.5), 0, 511).astype(np.uint32)
        sign = ((quaternions[:, i] < 0) ^ negate).astype(np.uint32)
        packed = np.where(largest != i, (packed << 10) | (sign << 9) | magnitude, packed)
    return packed.astype("<u4").tobytes()


def _unpack_rotations_smallest_three(data: "numpy.ndarray") -> "numpy.ndarray":
    import numpy as np

    packed = data.view("<u4").astype(np.uint32)
    largest = packed >> 30
    quaternions = np.zeros((len(packed), 4))
    for i in (3, 2, 1, 0):
        other = largest != i
        value = SQRT1_2 * (packed & 511) / 511.0
        quaternions[:, i] = np.where(other, np.where((packed >> 9) & 1, -value, value), 0.0)
        packed = np.where(other, packed >> 10, packed)
    rest = np.sum(quaternions * quaternions, axis=1)
    quaternions[np.arange(len(packed)), largest] = np.sqrt(np.maximum(0.0, 1.0 - rest))
    return quaternions[:, [3, 0, 1, 2]]


def _zstd() -> tuple[Callable[[bytes], bytes], Callable[[bytes], bytes]]:
    """Return functions that compress data and decompress its first Zstandard frame."""
    try:
        from compression import zstd  # pyright: ignore[reportMissingImports]

        return zstd.compress, lambda data: zstd.ZstdDecompressor().decompress(data)
    except ImportError:
        pass
    try:
        import zstandard  # pyright: ignore[reportMissingImports]
    except ImportError:
        raise ImportError("SPZ version 4 uses Zstandard compression, which requires Python 3.14 or newer, or the zstandard package.") from None
    return zstandard.ZstdCompressor().compress, lambda data: zstandard.ZstdDecompressor().decompressobj().decompress(data)
