from io import BytesIO

import numpy as np
import pytest

from compas.files import read_ply
from compas.files import read_ply_arrays
from compas.files import write_ply_arrays
from compas.files.ply_parser import PLYParseError


def vertices():
    array = np.zeros(3, dtype=[("x", "f4"), ("y", "f8"), ("red", "u1"), ("index", "i4"), ("flag", "i1"), ("weight", "u2")])
    array["x"] = [0.5, -1.25, 3.0]
    array["y"] = [1 / 3, 2.0, -7.5]
    array["red"] = [0, 128, 255]
    array["index"] = [-2, 0, 2147483647]
    array["flag"] = [-128, 0, 127]
    array["weight"] = [0, 1, 65535]
    return array


def write(elements, **kwargs):
    stream = BytesIO()
    write_ply_arrays(stream, elements, **kwargs)
    return stream.getvalue()


@pytest.mark.parametrize("format", ["ascii", "binary_little_endian", "binary_big_endian"])
def test_roundtrip_preserves_values_and_types(format):
    source = vertices()
    result = read_ply_arrays(BytesIO(write({"vertex": source}, format=format)))["vertex"]
    assert result.dtype == source.dtype
    for name in source.dtype.names or ():
        assert result[name].tolist() == source[name].tolist()


def test_roundtrip_of_several_elements_keeps_their_order():
    first = np.zeros(4, dtype=[("a", "f4")])
    first["a"] = np.arange(4)
    second = np.zeros(2, dtype=[("b", "u1")])
    second["b"] = np.arange(2)
    result = read_ply_arrays(BytesIO(write({"first": first, "second": second})))
    assert list(result) == ["first", "second"]
    assert result["first"]["a"].tolist() == [0, 1, 2, 3]
    assert result["second"]["b"].tolist() == [0, 1]


def test_values_match_the_record_reader():
    data = write({"vertex": vertices()}, format="binary_big_endian")
    element = read_ply(BytesIO(data)).element("vertex")
    assert element is not None
    arrays = read_ply_arrays(BytesIO(data))["vertex"]
    for name in arrays.dtype.names or ():
        assert arrays[name].tolist() == [record[name] for record in element.data]


def test_header_contains_comments_and_ply_type_names():
    data = write({"vertex": vertices()}, comments=["created by test"])
    header = data.split(b"end_header")[0].decode("ascii")
    assert "comment created by test" in header
    assert "property float x" in header
    assert "property double y" in header
    assert "property uchar red" in header


def test_empty_element():
    empty = np.zeros(0, dtype=[("x", "f4")])
    for format in ("ascii", "binary_little_endian"):
        assert read_ply_arrays(BytesIO(write({"vertex": empty}, format=format)))["vertex"].shape == (0,)


def test_list_properties_are_rejected():
    source = b"ply\nformat ascii 1.0\nelement face 1\nproperty list uchar int vertex_indices\nend_header\n3 0 1 2\n"
    with pytest.raises(PLYParseError, match="list property"):
        read_ply_arrays(BytesIO(source))


def test_truncated_and_trailing_binary_data_are_rejected():
    data = write({"vertex": vertices()})
    with pytest.raises(PLYParseError):
        read_ply_arrays(BytesIO(data[:-1]))
    with pytest.raises(PLYParseError):
        read_ply_arrays(BytesIO(data + b"\x00"))


def test_truncated_and_trailing_ascii_data_are_rejected():
    data = write({"vertex": vertices()}, format="ascii")
    with pytest.raises(PLYParseError):
        read_ply_arrays(BytesIO(data.rsplit(b" ", 1)[0]))
    with pytest.raises(PLYParseError):
        read_ply_arrays(BytesIO(data + b"1\n"))


@pytest.mark.parametrize(
    "array",
    [
        np.zeros((2, 2), dtype=[("x", "f4")]),
        np.zeros(2, dtype="f4"),
        np.zeros(2, dtype=[("x", "f4", (3,))]),
        np.zeros(2, dtype=[("x", "c8")]),
    ],
    ids=["two-dimensional", "unstructured", "subarray", "complex"],
)
def test_unsupported_arrays_are_rejected(array):
    with pytest.raises(ValueError):
        write({"vertex": array})


def test_unsupported_format_is_rejected():
    with pytest.raises(ValueError):
        write({"vertex": vertices()}, format="binary")
