"""Column-oriented reading and writing of PLY elements with NumPy."""

from collections.abc import Mapping
from collections.abc import Sequence
from typing import TYPE_CHECKING
from typing import Union

from compas import _iotools

from .ply_parser import PLYParseError
from .ply_parser import _parse_header
from .ply_parser import _split_header
from .ply_types import PLYFormat

if TYPE_CHECKING:
    import numpy

_NUMPY_TYPES = {
    "char": "i1",
    "int8": "i1",
    "uchar": "u1",
    "uint8": "u1",
    "short": "i2",
    "int16": "i2",
    "ushort": "u2",
    "uint16": "u2",
    "int": "i4",
    "int32": "i4",
    "uint": "u4",
    "uint32": "u4",
    "int64": "i8",
    "uint64": "u8",
    "float": "f4",
    "float32": "f4",
    "double": "f8",
    "float64": "f8",
}

_PLY_TYPES = {
    "i1": "char",
    "u1": "uchar",
    "i2": "short",
    "u2": "ushort",
    "i4": "int",
    "u4": "uint",
    "i8": "int64",
    "u8": "uint64",
    "f4": "float",
    "f8": "double",
}


def read_ply_arrays(source: _iotools.IOSource) -> dict[str, "numpy.ndarray"]:
    """Read the elements of a PLY source as NumPy structured arrays.

    Parameters
    ----------
    source
        Path, URL, text stream, or binary stream containing PLY data.

    Returns
    -------
    dict[str, numpy.ndarray]
        One structured array per element, in the order of the file. The fields
        of each array are the properties of the element, with their PLY types.

    Raises
    ------
    PLYParseError
        If the source is not valid PLY data, or if an element has a list
        property.

    Notes
    -----
    Unlike [`read_ply`][compas.files.read_ply], this function does not create a
    Python object per value. Use it for large elements with scalar properties
    only, such as point clouds and Gaussian splats. Elements with list
    properties, such as mesh faces, are not supported.

    Examples
    --------
    >>> from io import BytesIO
    >>> source = BytesIO(b"ply\\nformat ascii 1.0\\nelement vertex 2\\nproperty float x\\nproperty uchar red\\nend_header\\n0.5 255\\n1.5 0\\n")
    >>> vertices = read_ply_arrays(source)["vertex"]
    >>> vertices["x"].tolist()
    [0.5, 1.5]
    >>> vertices["red"].tolist()
    [255, 0]

    """
    import numpy as np

    header, body = _split_header(_iotools.read_bytes(source))
    document, counts = _parse_header(header)
    dtypes = []
    for element in document.elements:
        for prop in element.properties:
            if prop.is_list:
                raise PLYParseError(f"The PLY element {element.name} has the list property {prop.name}, which is not supported.")
        dtypes.append([(prop.name, _NUMPY_TYPES[prop.data_type]) for prop in element.properties])

    arrays = {}
    if document.format == "ascii":
        tokens = body.split()
        offset = 0
        for element, count, fields in zip(document.elements, counts, dtypes):
            size = count * len(fields)
            if offset + size > len(tokens):
                raise PLYParseError("Invalid ASCII PLY element data.")
            columns = np.array(tokens[offset : offset + size]).reshape(count, len(fields))
            dtype = np.dtype(fields)
            array = np.empty(count, dtype=dtype)
            try:
                for index, (name, _) in enumerate(fields):
                    array[name] = columns[:, index].astype(dtype[name])
            except ValueError as error:
                raise PLYParseError("Invalid ASCII PLY element data.") from error
            arrays[element.name] = array
            offset += size
        if offset != len(tokens):
            raise PLYParseError("ASCII PLY data contains unexpected trailing values.")
    else:
        byte_order = "<" if document.format == "binary_little_endian" else ">"
        offset = 0
        for element, count, fields in zip(document.elements, counts, dtypes):
            dtype = np.dtype([(name, byte_order + code) for name, code in fields])
            if offset + count * dtype.itemsize > len(body):
                raise PLYParseError("Invalid binary PLY element data.")
            array = np.frombuffer(body, dtype=dtype, count=count, offset=offset)
            arrays[element.name] = array.astype(np.dtype(fields))
            offset += count * dtype.itemsize
        if offset != len(body):
            raise PLYParseError("Binary PLY data contains unexpected trailing bytes.")
    return arrays


def write_ply_arrays(
    target: _iotools.IOTarget,
    elements: Mapping[str, "numpy.ndarray"],
    format: PLYFormat = "binary_little_endian",
    comments: Sequence[str] = (),
) -> None:
    """Write NumPy structured arrays as the elements of a PLY file.

    Parameters
    ----------
    target
        Path or writable text or binary stream.
    elements
        One structured array per element, in the order in which the elements
        are written. The fields of each array become the properties of the
        element.
    format
        PLY format of the output.
    comments
        Comment lines for the header.

    Raises
    ------
    ValueError
        If an array is not a one-dimensional structured array with scalar
        fields of a type supported by PLY.

    Examples
    --------
    >>> import numpy as np
    >>> from io import BytesIO
    >>> vertices = np.zeros(2, dtype=[("x", "f4"), ("y", "f4"), ("z", "f4")])
    >>> stream = BytesIO()
    >>> write_ply_arrays(stream, {"vertex": vertices})
    >>> read_ply_arrays(BytesIO(stream.getvalue()))["vertex"].shape
    (2,)

    """
    import numpy as np

    if format not in ("ascii", "binary_little_endian", "binary_big_endian"):
        raise ValueError(f"Unsupported PLY format: {format}")
    lines = ["ply", f"format {format} 1.0"]
    lines += [f"comment {comment}" for comment in comments]
    bodies = []
    for name, array in elements.items():
        if array.ndim != 1 or array.dtype.names is None:
            raise ValueError(f"The PLY element {name} should be a one-dimensional structured array.")
        fields = []
        for field in array.dtype.names:
            field_type = array.dtype[field]
            code = f"{field_type.kind}{field_type.itemsize}"
            if field_type.shape or code not in _PLY_TYPES:
                raise ValueError(f"The field {field} of the PLY element {name} has an unsupported type: {field_type}.")
            fields.append((field, code))
        lines.append(f"element {name} {len(array)}")
        lines += [f"property {_PLY_TYPES[code]} {field}" for field, code in fields]
        if format == "ascii":
            precision = {"f4": ".9g", "f8": ".17g"}
            rows = zip(*(array[field].tolist() for field, _ in fields)) if fields else [()] * len(array)
            text = "".join(" ".join(_format_value(value, precision.get(code)) for value, (_, code) in zip(row, fields)) + "\n" for row in rows)
            bodies.append(text.encode("ascii"))
        else:
            byte_order = "<" if format == "binary_little_endian" else ">"
            dtype = np.dtype([(field, byte_order + code) for field, code in fields])
            bodies.append(array.astype(dtype).tobytes())
    lines.append("end_header")
    _iotools.write_bytes(target, ("\n".join(lines) + "\n").encode("ascii") + b"".join(bodies), encoding="ascii")


def _format_value(value: object, spec: Union[str, None]) -> str:
    return format(value, spec) if spec else str(value)
