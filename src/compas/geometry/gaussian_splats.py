from typing import TYPE_CHECKING
from typing import Any
from typing import Union

from typing_extensions import Self

from compas import _iotools
from compas.geometry import Geometry
from compas.tolerance import TOL

if TYPE_CHECKING:
    import numpy

    from compas.files.ply_types import PLYFormat
    from compas.geometry import Box
    from compas.geometry import Pointcloud
    from compas.geometry import Transformation

SH_C0 = 0.28209479177387814
"""Normalization constant of the zeroth spherical harmonic, $1 / (2 \\sqrt{\\pi})$."""


class GaussianSplats(Geometry):
    r"""A set of 3D Gaussian splats, as used in Gaussian splatting.

    Each splat is an anisotropic 3D Gaussian with a position, a scale along
    each of its local axes, an orientation, an opacity, and a view-dependent
    color represented by spherical harmonics.

    Parameters
    ----------
    positions
        The centers of the splats, an array of shape `(n, 3)`.
    scales
        The standard deviations of the splats along their local axes, an array
        of shape `(n, 3)` with positive values.
    rotations
        The orientations of the splats as unit quaternions $(w, x, y, z)$, an
        array of shape `(n, 4)`.
    opacities
        The opacities of the splats, between 0 and 1, an array of shape `(n,)`.
    sh
        The spherical harmonic coefficients of the colors of the splats, an
        array of shape `(n, k, 3)`, with one coefficient per basis function and
        color channel. `k` is $(d + 1)^2$ for degree $d$ between 0 and 4. The
        first coefficient is the view-independent base color.
    antialiased
        Whether the splats were trained with antialiasing, as in Mip-Splatting.
        Renderers need this to display the splats correctly.
    name
        The name of the splats.

    Notes
    -----
    The arrays are stored as floating-point NumPy arrays without copying them
    when possible. Their values are those used for rendering: scales and
    opacities are not stored in the logarithmic and logit forms in which most
    files and training tools store them.

    The color of a splat seen from direction $\mathbf{d}$ is
    $0.5 + \sum_{i} c_i Y_i(\mathbf{d})$ for the real spherical harmonics $Y_i$
    used by the reference implementation of 3D Gaussian splatting[^1]. In
    particular, the base color is $0.5 + C_0 c_0$ with $C_0 = 1 / (2 \sqrt{\pi})$.

    Splats have no inherent coordinate system convention. Splats trained from
    photographs are often in the right-down-forward convention of COLMAP, with
    the Y axis pointing down. Transform them to bring them into the coordinate
    system of a model.

    [^1]: B. Kerbl, G. Kopanas, T. Leimkühler, and G. Drettakis, *3D Gaussian
        Splatting for Real-Time Radiance Field Rendering*, ACM Transactions on
        Graphics 42(4), 2023.

    Examples
    --------
    >>> splats = GaussianSplats(
    ...     positions=[[0, 0, 0], [1, 0, 0]],
    ...     scales=[[0.1, 0.1, 0.1], [0.2, 0.1, 0.05]],
    ...     rotations=[[1, 0, 0, 0], [1, 0, 0, 0]],
    ...     opacities=[1.0, 0.5],
    ...     sh=[[[0, 0, 0]], [[1, 0, 0]]],
    ... )
    >>> len(splats)
    2
    >>> splats.degree
    0

    """

    # ==========================================================================
    # Data
    # ==========================================================================

    @property
    def __data__(self) -> dict[str, Any]:
        return {
            "positions": self.positions.tolist(),
            "scales": self.scales.tolist(),
            "rotations": self.rotations.tolist(),
            "opacities": self.opacities.tolist(),
            "sh": self.sh.tolist(),
            "antialiased": self.antialiased,
        }

    @classmethod
    def __from_data__(cls, data: dict[str, Any]) -> Self:
        return cls(
            data["positions"],
            data["scales"],
            data["rotations"],
            data["opacities"],
            data["sh"],
            antialiased=data.get("antialiased", False),
        )

    # ==========================================================================
    # Dunder methods
    # ==========================================================================

    def __init__(
        self,
        positions: "numpy.typing.ArrayLike",
        scales: "numpy.typing.ArrayLike",
        rotations: "numpy.typing.ArrayLike",
        opacities: "numpy.typing.ArrayLike",
        sh: "numpy.typing.ArrayLike",
        antialiased: bool = False,
        name: Union[str, None] = None,
    ) -> None:
        super().__init__(name=name)
        positions = _float_array(positions)
        count = len(positions)
        self._positions = _check_shape(positions, (count, 3), "positions")
        self._scales = _check_shape(_float_array(scales), (count, 3), "scales")
        self._rotations = _check_shape(_float_array(rotations), (count, 4), "rotations")
        self._opacities = _check_shape(_float_array(opacities), (count,), "opacities")
        sh = _float_array(sh)
        if sh.ndim != 3 or sh.shape[0] != count or sh.shape[2] != 3 or sh.shape[1] not in (1, 4, 9, 16, 25):
            raise ValueError(f"sh should have the shape (n, k, 3) with n = {count} and k one of 1, 4, 9, 16, 25, not {sh.shape}.")
        self._sh = sh
        self.antialiased = antialiased

    def __repr__(self) -> str:
        return f"{type(self).__name__}(<{len(self)} splats>, degree={self.degree})"

    def __len__(self) -> int:
        return len(self._positions)

    def __eq__(self, other: object) -> bool:
        import numpy as np

        if not isinstance(other, GaussianSplats):
            return NotImplemented
        return (
            self.antialiased == other.antialiased
            and self.sh.shape == other.sh.shape
            and all(
                np.array_equal(a, b)
                for a, b in (
                    (self.positions, other.positions),
                    (self.scales, other.scales),
                    (self.rotations, other.rotations),
                    (self.opacities, other.opacities),
                    (self.sh, other.sh),
                )
            )
        )

    # ==========================================================================
    # Properties
    # ==========================================================================

    @property
    def positions(self) -> "numpy.ndarray":
        """The centers of the splats, an array of shape `(n, 3)`."""
        return self._positions

    @property
    def scales(self) -> "numpy.ndarray":
        """The standard deviations of the splats along their local axes, an array of shape `(n, 3)`."""
        return self._scales

    @property
    def rotations(self) -> "numpy.ndarray":
        """The orientations of the splats as quaternions $(w, x, y, z)$, an array of shape `(n, 4)`."""
        return self._rotations

    @property
    def opacities(self) -> "numpy.ndarray":
        """The opacities of the splats, between 0 and 1, an array of shape `(n,)`."""
        return self._opacities

    @property
    def sh(self) -> "numpy.ndarray":
        """The spherical harmonic color coefficients, an array of shape `(n, k, 3)`."""
        return self._sh

    @property
    def degree(self) -> int:
        """The degree of the spherical harmonics of the colors, between 0 and 4."""
        return round(self._sh.shape[1] ** 0.5) - 1

    @property
    def colors(self) -> "numpy.ndarray":
        """The view-independent base colors of the splats, as RGB values between 0 and 1.

        Notes
        -----
        The base color is computed from the first spherical harmonic
        coefficient and clipped to the valid range. The colors are a new array:
        changing them does not change the splats.

        """
        import numpy as np

        return np.clip(0.5 + SH_C0 * self._sh[:, 0, :], 0.0, 1.0)

    @property
    def aabb(self) -> "Box":
        """The axis-aligned bounding box of the centers of the splats."""
        from compas.geometry import Box

        return Box.from_bounding_box(_box_corners(self._positions.min(axis=0), self._positions.max(axis=0)))

    @property
    def obb(self) -> "Box":
        """The oriented bounding box of the centers of the splats."""
        from compas.geometry import Box
        from compas.geometry import oriented_bounding_box

        return Box.from_bounding_box(oriented_bounding_box(self._positions))

    # ==========================================================================
    # Constructors
    # ==========================================================================

    @classmethod
    def from_ply(cls, filepath: _iotools.IOSource) -> Self:
        """Construct splats from a PLY file in the layout of 3D Gaussian splatting.

        Parameters
        ----------
        filepath
            Path, URL, or binary stream of the PLY file.

        Returns
        -------
        Self
            The splats.

        Raises
        ------
        ValueError
            If the file has no `vertex` element with the properties of Gaussian
            splats.

        Notes
        -----
        The `vertex` element must have the properties `x`, `y`, `z`,
        `scale_0` to `scale_2`, `rot_0` to `rot_3`, `opacity`, and `f_dc_0`
        to `f_dc_2`, and may have the properties `f_rest_0` and following for
        higher degrees of spherical harmonics. Scales are stored as natural
        logarithms and opacities as logits, as written by the reference
        implementation of 3D Gaussian splatting and most tools derived from it.

        """
        import numpy as np

        from compas.files import read_ply_arrays

        vertices = read_ply_arrays(filepath).get("vertex")
        names = set(vertices.dtype.names or ()) if vertices is not None else set()
        required = ["x", "y", "z", "opacity"] + [f"scale_{i}" for i in range(3)] + [f"rot_{i}" for i in range(4)] + [f"f_dc_{i}" for i in range(3)]
        missing = [name for name in required if name not in names]
        if vertices is None or missing:
            raise ValueError(f"The PLY file is not in the Gaussian splat layout. Missing vertex properties: {', '.join(missing or required)}.")

        def columns(*fields: str) -> "numpy.ndarray":
            return np.stack([vertices[field] for field in fields], axis=-1)

        rest = sorted((name for name in names if name.startswith("f_rest_")), key=lambda name: int(name[7:]))
        k = len(rest) // 3 + 1
        if len(rest) % 3 or k not in (1, 4, 9, 16, 25):
            raise ValueError(f"The PLY file has {len(rest)} f_rest properties, which is not a valid number of spherical harmonic coefficients.")
        sh = np.empty((len(vertices), k, 3), dtype=np.float32)
        sh[:, 0, :] = columns("f_dc_0", "f_dc_1", "f_dc_2")
        if rest:
            # The reference layout stores all coefficients of a color channel together.
            sh[:, 1:, :] = columns(*rest).reshape(len(vertices), 3, k - 1).transpose(0, 2, 1)
        return cls(
            positions=columns("x", "y", "z"),
            scales=np.exp(columns("scale_0", "scale_1", "scale_2")),
            rotations=columns("rot_0", "rot_1", "rot_2", "rot_3"),
            opacities=1.0 / (1.0 + np.exp(-vertices["opacity"].astype(np.float32))),
            sh=sh,
        )

    @classmethod
    def from_spz(cls, filepath: _iotools.IOSource) -> Self:
        """Construct splats from an SPZ file.

        Parameters
        ----------
        filepath
            Path, URL, or binary stream of the SPZ file.

        Returns
        -------
        Self
            The splats.

        See Also
        --------
        [`read_spz`][compas.files.read_spz]

        """
        from compas.files import read_spz

        splats = read_spz(filepath)
        return cls(splats.positions, splats.scales, splats.rotations, splats.opacities, splats.sh, antialiased=splats.antialiased)

    # ==========================================================================
    # Conversions
    # ==========================================================================

    def to_ply(self, filepath: _iotools.IOTarget, format: "PLYFormat" = "binary_little_endian") -> None:
        """Write the splats to a PLY file in the layout of 3D Gaussian splatting.

        Parameters
        ----------
        filepath
            Path or binary stream of the PLY file.
        format
            PLY format of the file.

        Notes
        -----
        All properties are written as 32-bit floats, with scales as natural
        logarithms and opacities as logits, which is the layout read by most
        Gaussian splatting tools.

        """
        import numpy as np

        from compas.files import write_ply_arrays

        count, k = len(self), self._sh.shape[1]
        fields = ["x", "y", "z", "nx", "ny", "nz"] + [f"f_dc_{i}" for i in range(3)] + [f"f_rest_{i}" for i in range(3 * (k - 1))]
        fields += ["opacity"] + [f"scale_{i}" for i in range(3)] + [f"rot_{i}" for i in range(4)]
        values = np.zeros((count, len(fields)), dtype=np.float32)
        values[:, 0:3] = self._positions
        values[:, 6:9] = self._sh[:, 0, :]
        values[:, 9 : 9 + 3 * (k - 1)] = self._sh[:, 1:, :].transpose(0, 2, 1).reshape(count, -1)
        opacities = np.clip(self._opacities, 1e-7, 1 - 1e-7)
        start = 9 + 3 * (k - 1)
        values[:, start] = np.log(opacities / (1 - opacities))
        values[:, start + 1 : start + 4] = np.log(self._scales)
        values[:, start + 4 : start + 8] = self._rotations
        vertices = np.ascontiguousarray(values).view(np.dtype([(field, "f4") for field in fields])).reshape(count)
        write_ply_arrays(filepath, {"vertex": vertices}, format=format)

    def to_spz(self, filepath: _iotools.IOTarget, version: int = 3) -> None:
        """Write the splats to an SPZ file.

        Parameters
        ----------
        filepath
            Path or binary stream of the SPZ file.
        version
            The SPZ version, 2, 3, or 4.

        See Also
        --------
        [`write_spz`][compas.files.write_spz]

        """
        from compas.files import write_spz

        write_spz(filepath, self, version=version)

    def to_pointcloud(self) -> "Pointcloud":
        """Convert the centers of the splats to a point cloud.

        Returns
        -------
        Pointcloud
            A point cloud with the centers of the splats.

        """
        from compas.geometry import Pointcloud

        return Pointcloud(self._positions.tolist())

    # ==========================================================================
    # Methods
    # ==========================================================================

    def select(self, indices: "numpy.typing.ArrayLike") -> Self:
        """Select a subset of the splats.

        Parameters
        ----------
        indices
            The indices of the selected splats, or a boolean mask with one value
            per splat.

        Returns
        -------
        Self
            New splats with copies of the selected values.

        Examples
        --------
        Select the splats with an opacity of at least 0.5.

        >>> splats = GaussianSplats([[0, 0, 0], [1, 0, 0]], [[1, 1, 1]] * 2, [[1, 0, 0, 0]] * 2, [0.2, 0.8], [[[0, 0, 0]]] * 2)
        >>> len(splats.select(splats.opacities >= 0.5))
        1

        """
        import numpy as np

        indices = np.asarray(indices)
        return type(self)(
            self._positions[indices],
            self._scales[indices],
            self._rotations[indices],
            self._opacities[indices],
            self._sh[indices],
            antialiased=self.antialiased,
        )

    # ==========================================================================
    # Transformations
    # ==========================================================================

    def transform(self, transformation: "Transformation") -> None:
        """Transform the splats.

        Parameters
        ----------
        transformation
            A similarity transformation: a combination of translations,
            rotations, reflections, and uniform scaling.

        Raises
        ------
        ValueError
            If the transformation is not a similarity transformation.
        NotImplementedError
            If the transformation rotates splats with spherical harmonics of
            degree 4.

        Notes
        -----
        Positions are transformed, scales are multiplied by the scale factor,
        and orientations are rotated. The view-dependent colors are rotated
        with the splats, so that each splat keeps its appearance relative to
        its own orientation.

        """
        import numpy as np

        matrix = np.asarray(transformation.matrix, dtype=float)
        if not np.allclose(matrix[3], [0, 0, 0, 1]):
            raise ValueError("Gaussian splats can only be transformed by similarity transformations, not by projections.")
        linear = matrix[:3, :3]
        determinant = np.linalg.det(linear)
        if TOL.is_zero(determinant):
            raise ValueError("Gaussian splats cannot be transformed by a singular transformation.")
        scale = np.cbrt(abs(determinant))
        orthogonal = linear / scale
        if not np.allclose(orthogonal @ orthogonal.T, np.eye(3), atol=1e-6):
            raise ValueError("Gaussian splats can only be transformed by similarity transformations, not by non-uniform scaling or shear.")

        rotation = orthogonal if determinant > 0 else -orthogonal
        rotates_colors = self.degree > 0 and not np.allclose(orthogonal, np.eye(3))
        if rotates_colors and self.degree > 3:
            raise NotImplementedError("Rotating spherical harmonics of degree 4 is not supported.")

        self._positions[:] = self._positions @ linear.T + matrix[:3, 3]
        self._scales *= scale
        if not np.allclose(rotation, np.eye(3)):
            self._rotations[:] = _multiply_quaternions(_quaternion_from_rotation(rotation), self._rotations)
        if rotates_colors:
            self._sh[:, 1:, :] = _rotate_sh(self._sh[:, 1:, :], orthogonal, self.degree)


# ==============================================================================
# Helpers
# ==============================================================================


def _float_array(values: "numpy.typing.ArrayLike") -> "numpy.ndarray":
    import numpy as np

    array = np.asarray(values)
    return array if np.issubdtype(array.dtype, np.floating) else array.astype(float)


def _check_shape(array: "numpy.ndarray", shape: tuple[int, ...], name: str) -> "numpy.ndarray":
    if array.shape != shape:
        raise ValueError(f"{name} should have the shape {shape}, not {array.shape}.")
    return array


def _box_corners(minimum: "numpy.ndarray", maximum: "numpy.ndarray") -> list[list[float]]:
    (a, b, c), (d, e, f) = minimum.tolist(), maximum.tolist()
    return [[a, b, c], [d, b, c], [d, e, c], [a, e, c], [a, b, f], [d, b, f], [d, e, f], [a, e, f]]


def _quaternion_from_rotation(rotation: "numpy.ndarray") -> "numpy.ndarray":
    import numpy as np

    from compas.linalg import quaternion_from_matrix

    matrix = np.eye(4)
    matrix[:3, :3] = rotation
    return np.array(quaternion_from_matrix(matrix.tolist()))


def _multiply_quaternions(q: "numpy.ndarray", r: "numpy.ndarray") -> "numpy.ndarray":
    """Multiply a quaternion by an array of quaternions, all in the order (w, x, y, z)."""
    import numpy as np

    w1, x1, y1, z1 = q
    w2, x2, y2, z2 = r[:, 0], r[:, 1], r[:, 2], r[:, 3]
    return np.stack(
        [
            w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2,
            w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
            w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
            w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2,
        ],
        axis=-1,
    )


def _sh_basis(directions: "numpy.ndarray", degree: int) -> list["numpy.ndarray"]:
    """Evaluate the real spherical harmonics of degrees 1 to 3 of 3D Gaussian splatting, one array per degree."""
    import numpy as np

    x, y, z = directions[:, 0], directions[:, 1], directions[:, 2]
    xx, yy, zz = x * x, y * y, z * z
    bands = [np.stack([-0.4886025119029199 * y, 0.4886025119029199 * z, -0.4886025119029199 * x], axis=-1)]
    if degree >= 2:
        bands.append(
            np.stack(
                [
                    1.0925484305920792 * x * y,
                    -1.0925484305920792 * y * z,
                    0.31539156525252005 * (2 * zz - xx - yy),
                    -1.0925484305920792 * x * z,
                    0.5462742152960396 * (xx - yy),
                ],
                axis=-1,
            )
        )
    if degree >= 3:
        bands.append(
            np.stack(
                [
                    -0.5900435899266435 * y * (3 * xx - yy),
                    2.890611442640554 * x * y * z,
                    -0.4570457994644658 * y * (4 * zz - xx - yy),
                    0.3731763325901154 * z * (2 * zz - 3 * xx - 3 * yy),
                    -0.4570457994644658 * x * (4 * zz - xx - yy),
                    1.445305721320277 * z * (xx - yy),
                    -0.5900435899266435 * x * (xx - 3 * yy),
                ],
                axis=-1,
            )
        )
    return bands


def _rotate_sh(coefficients: "numpy.ndarray", rotation: "numpy.ndarray", degree: int) -> "numpy.ndarray":
    """Rotate spherical harmonic coefficients of degrees 1 and higher by an orthogonal matrix."""
    import numpy as np

    # Each degree spans a space that is closed under rotations. Find the matrix that maps the
    # coefficients of a function f to those of f(R^T d) by fitting at sample directions.
    directions = np.random.default_rng(0).normal(size=(64, 3))
    directions /= np.linalg.norm(directions, axis=1, keepdims=True)
    before = _sh_basis(directions, degree)
    after = _sh_basis(directions @ rotation, degree)
    result = np.empty_like(coefficients)
    start = 0
    for basis, rotated in zip(before, after):
        size = basis.shape[1]
        matrix = np.linalg.lstsq(basis, rotated, rcond=None)[0]
        result[:, start : start + size, :] = np.einsum("ji,nic->njc", matrix, coefficients[:, start : start + size, :])
        start += size
    return result
