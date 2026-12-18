import sys
from collections.abc import Callable
from collections.abc import Iterable
from collections.abc import Sequence
from typing import TYPE_CHECKING
from typing import Any
from typing import Literal
from typing import NoReturn
from typing import Union
from typing import cast
from typing import overload

from numpy import absolute
from numpy import array
from numpy import asarray
from numpy import atleast_2d
from numpy import bool_
from numpy import cross
from numpy import integer
from numpy import nan_to_num
from numpy import nonzero
from numpy import tile
from numpy.linalg import cond
from numpy.typing import ArrayLike
from numpy.typing import NDArray
from typing_extensions import TypeAlias

from compas.tolerance import TOL
from compas.typing import RealNumber
from compas.typing import RealSequence

from .vectors import dot_vectors

if TYPE_CHECKING:
    from scipy.sparse import coo_matrix
    from scipy.sparse import csc_matrix
    from scipy.sparse import csr_matrix
    from scipy.sparse import spmatrix


MatrixLike: TypeAlias = Union[list[list[float]], NDArray[Any], "spmatrix"]
SparseFormat = Literal["csr", "csc", "coo"]


@overload
def _return_matrix(M: Any, rtype: Literal["list"]) -> list[list[float]]: ...


@overload
def _return_matrix(M: Any, rtype: Literal["array"]) -> NDArray[Any]: ...


@overload
def _return_matrix(M: Any, rtype: Literal["csr"]) -> "csr_matrix": ...


@overload
def _return_matrix(M: Any, rtype: Literal["csc"]) -> "csc_matrix": ...


@overload
def _return_matrix(M: Any, rtype: Literal["coo"]) -> "coo_matrix": ...


@overload
def _return_matrix(M: Any, rtype: str) -> MatrixLike: ...


def _return_matrix(M: Any, rtype: str) -> MatrixLike:
    # SciPy's sparse base type omits conversion methods shared by concrete matrices.
    if rtype == "list":
        return M.toarray().tolist()
    if rtype == "array":
        return M.toarray()
    if rtype == "csr":
        return M.tocsr()
    if rtype == "csc":
        return M.tocsc()
    if rtype == "coo":
        return M.tocoo()
    return M


# =============================================================================
# general matrices
# =============================================================================


def transpose_matrix(M: Iterable[Iterable[RealNumber]]) -> list[list[RealNumber]]:
    """Transpose a matrix.

    Parameters
    ----------
    M
        The matrix to be transposed.

    Returns
    -------
    list[list[RealNumber]]
        The result matrix.

    """
    return list(map(list, zip(*list(M))))


def multiply_matrices(A: Sequence[Sequence[RealNumber]], B: Sequence[Sequence[RealNumber]]) -> list[list[RealNumber]]:
    r"""Mutliply a matrix with a matrix.

    Parameters
    ----------
    A
        The first matrix.
    B
        The second matrix.

    Returns
    -------
    list[list[RealNumber]]
        The result matrix.

    Raises
    ------
    Exception
        If the shapes of the matrices are not compatible.
        If the row length of B is inconsistent.

    Notes
    -----
    This is a pure Python version of the following linear algebra procedure:

    $$
        \mathbf{A} \cdot \mathbf{B} = \mathbf{C}
    $$

    with $\mathbf{A}$ [m x n], $\mathbf{B}$ [n x o], and $\mathbf{C}$ [m x o].

    Examples
    --------
    >>> A = [[2.0, 0.0, 0.0], [0.0, 2.0, 0.0], [0.0, 0.0, 2.0]]
    >>> B = [[2.0, 0.0, 0.0], [0.0, 2.0, 0.0], [0.0, 0.0, 2.0]]
    >>> multiply_matrices(A, B)
    [[4.0, 0.0, 0.0], [0.0, 4.0, 0.0], [0.0, 0.0, 4.0]]

    """
    A = list(A)
    B = list(B)
    n = len(B)  # number of rows in B
    o = len(B[0])  # number of cols in B
    if not all(len(row) == o for row in B):
        raise Exception("Row length in matrix B is inconsistent.")
    if not all([len(row) == n for row in A]):
        raise Exception("Matrix shapes are not compatible.")
    B = list(zip(*list(B)))
    return [[dot_vectors(row, col) for col in B] for row in A]


def multiply_matrix_vector(A: Sequence[Sequence[RealNumber]], b: RealSequence) -> list[RealNumber]:
    r"""Multiply a matrix with a vector.

    Parameters
    ----------
    A
        The matrix.
    b
        The vector.

    Returns
    -------
    list[float]
        The resulting vector.

    Raises
    ------
    Exception
        If not all rows of the matrix have the same length as the vector.

    Notes
    -----
    This is a Python version of the following linear algebra procedure:

    $$
        \mathbf{A} \cdot \mathbf{x} = \mathbf{b}
    $$

    with $\mathbf{A}$ an *m* by *n* matrix, $\mathbf{x}$ a vector of
    length *n*, and $\mathbf{b}$ a vector of length *m*.

    Examples
    --------
    >>> matrix = [[2.0, 0.0, 0.0], [0.0, 2.0, 0.0], [0.0, 0.0, 2.0]]
    >>> vector = [1.0, 2.0, 3.0]
    >>> multiply_matrix_vector(matrix, vector)
    [2.0, 4.0, 6.0]

    """
    n = len(b)
    if not all([len(row) == n for row in A]):
        raise Exception("Matrix shape is not compatible with vector length.")
    return [dot_vectors(row, b) for row in A]


def is_matrix_square(M: Sequence[Sequence[RealNumber]]) -> bool:
    """Verify that a matrix is square.

    Parameters
    ----------
    M
        The matrix.

    Returns
    -------
    bool
        True if the length of every row is equal to the number of rows.
        False otherwise.

    Examples
    --------
    >>> from compas.linalg import identity_matrix
    >>> M = identity_matrix(4)
    >>> is_matrix_square(M)
    True

    """
    number_of_rows = len(M)
    for row in M:
        if len(row) != number_of_rows:
            return False
    return True


def matrix_minor(M: Sequence[Sequence[RealNumber]], i: int, j: int) -> list[list[RealNumber]]:
    """Construct the minor corresponding to an element of a matrix.

    Parameters
    ----------
    M
        The matrix.
    i
        Row index of the minor.
    j
        Column index of the minor.

    Returns
    -------
    list[list[RealNumber]]
        The minor.

    See Also
    --------
    [`matrix_determinant`][compas.linalg.matrix_determinant]
    [`matrix_inverse`][compas.linalg.matrix_inverse]

    """
    return [list(row[:j]) + list(row[j + 1 :]) for index, row in enumerate(M) if index != i]


def matrix_determinant(M: Sequence[Sequence[RealNumber]], check: bool = True) -> RealNumber:
    """Calculate the determinant of a square matrix.

    Parameters
    ----------
    M
        A square matrix of any dimension.
    check
        If `True`, verify that the matrix is square.

    Raises
    ------
    ValueError
        If the matrix is not square.

    Returns
    -------
    float
        The determinant. The determinant of the 0x0 matrix is `1.0`.

    See Also
    --------
    [`matrix_minor`][compas.linalg.matrix_minor]
    [`matrix_inverse`][compas.linalg.matrix_inverse]

    Examples
    --------
    >>> from compas.linalg import identity_matrix
    >>> M = identity_matrix(4)
    >>> matrix_determinant(M)
    1.0

    """
    dim = len(M)

    if check:
        if not is_matrix_square(M):
            raise ValueError("Not a square matrix")

    if dim == 0:
        return 1.0

    if dim == 1:
        return M[0][0]

    if dim == 2:
        return M[0][0] * M[1][1] - M[0][1] * M[1][0]

    D = 0
    for c in range(dim):
        D += (-1) ** c * M[0][c] * matrix_determinant(matrix_minor(M, 0, c), check=False)
    return D


def matrix_inverse(M: Sequence[Sequence[RealNumber]]) -> list[list[RealNumber]]:
    """Calculate the inverse of a square matrix.

    Parameters
    ----------
    M
        A square matrix of any dimension.

    Returns
    -------
    list[list[RealNumber]]
        The inverse matrix. The inverse of the 0x0 matrix is the 0x0 matrix.

    Raises
    ------
    ValueError
        If the matrix is not square or is singular according to the current
        tolerance policy.

    See Also
    --------
    [`matrix_minor`][compas.linalg.matrix_minor]
    [`matrix_determinant`][compas.linalg.matrix_determinant]

    Examples
    --------
    >>> from compas.linalg import identity_matrix, matrix_from_frame
    >>> from compas.tolerance import TOL
    >>> from compas.geometry import Frame
    >>> from compas.linalg import matrix_from_frame
    >>> f = Frame([1, 1, 1], [0.68, 0.68, 0.27], [-0.67, 0.73, -0.15])
    >>> T = matrix_from_frame(f)
    >>> I = multiply_matrices(T, matrix_inverse(T))
    >>> I2 = identity_matrix(4)
    >>> TOL.is_allclose(I[0], I2[0])
    True
    >>> TOL.is_allclose(I[1], I2[1])
    True
    >>> TOL.is_allclose(I[2], I2[2])
    True
    >>> TOL.is_allclose(I[3], I2[3])
    True

    """
    D = matrix_determinant(M)

    if TOL.is_zero(D):
        raise ValueError("The matrix is singular.")

    if len(M) == 0:
        return []

    if len(M) == 1:
        return [[1.0 / D]]

    if len(M) == 2:
        return [[M[1][1] / D, -1 * M[0][1] / D], [-1 * M[1][0] / D, M[0][0] / D]]

    cofactors = []
    for r in range(len(M)):
        cofactor_row = []
        for c in range(len(M)):
            cofactor_row.append((-1) ** (r + c) * matrix_determinant(matrix_minor(M, r, c)))
        cofactors.append(cofactor_row)

    cofactors = transpose_matrix(cofactors)

    for r in range(len(cofactors)):
        for c in range(len(cofactors)):
            cofactors[r][c] = cofactors[r][c] / D

    return cofactors


def identity_matrix(dim: int) -> list[list[RealNumber]]:
    """Construct an identity matrix.

    Parameters
    ----------
    dim
        The number of rows and/or columns of the matrix.

    Returns
    -------
    list[list[RealNumber]]
        A list of `dim` lists, with each list containing `dim` elements.
        The items on the "diagonal" are one.
        All other items are zero.

    See Also
    --------
    [`matrix_from_frame`][compas.linalg.matrix_from_frame]
    [`matrix_from_frame_to_frame`][compas.linalg.matrix_from_frame_to_frame]
    [`matrix_from_euler_angles`][compas.linalg.matrix_from_euler_angles]
    [`matrix_from_axis_and_angle`][compas.linalg.matrix_from_axis_and_angle]
    [`matrix_from_basis_vectors`][compas.linalg.matrix_from_basis_vectors]
    [`matrix_from_translation`][compas.linalg.matrix_from_translation]
    [`matrix_from_scale_factors`][compas.linalg.matrix_from_scale_factors]
    [`matrix_from_shear_entries`][compas.linalg.matrix_from_shear_entries]
    [`matrix_from_perspective_entries`][compas.linalg.matrix_from_perspective_entries]

    Examples
    --------
    >>> identity_matrix(4)
    [[1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0], [0.0, 0.0, 1.0, 0.0], [0.0, 0.0, 0.0, 1.0]]

    """
    matrix: list[list[RealNumber]] = [[1.0 if i == j else 0.0 for i in range(dim)] for j in range(dim)]
    return matrix


# ==============================================================================
# adjacency
# ==============================================================================


@overload
def adjacency_matrix(adjacency: Sequence[Sequence[int]], rtype: Literal["array"] = "array") -> NDArray[Any]: ...


@overload
def adjacency_matrix(adjacency: Sequence[Sequence[int]], rtype: Literal["list"]) -> list[list[float]]: ...


@overload
def adjacency_matrix(adjacency: Sequence[Sequence[int]], rtype: SparseFormat) -> "spmatrix": ...


@overload
def adjacency_matrix(adjacency: Sequence[Sequence[int]], rtype: str) -> MatrixLike: ...


def adjacency_matrix(adjacency: Sequence[Sequence[int]], rtype: str = "array") -> MatrixLike:
    """Creates a vertex adjacency matrix.

    Parameters
    ----------
    adjacency
        List of lists, vertex adjacency data.
    rtype
        Format of the result.

    Returns
    -------
    list[list[float]] | numpy.typing.NDArray[Any] | scipy.sparse.spmatrix
        Constructed adjacency matrix.

    """
    from scipy.sparse import coo_matrix

    a = [(1, i, j) for i in range(len(adjacency)) for j in adjacency[i]]
    data, rows, cols = zip(*a)
    A = coo_matrix((data, (rows, cols))).asfptype()
    return _return_matrix(A, rtype)


@overload
def face_matrix(face_vertices: Sequence[Sequence[int]], rtype: Literal["array"] = "array", normalize: bool = False) -> NDArray[Any]: ...


@overload
def face_matrix(face_vertices: Sequence[Sequence[int]], rtype: Literal["list"], normalize: bool = False) -> list[list[float]]: ...


@overload
def face_matrix(face_vertices: Sequence[Sequence[int]], rtype: SparseFormat, normalize: bool = False) -> "spmatrix": ...


@overload
def face_matrix(face_vertices: Sequence[Sequence[int]], rtype: str, normalize: bool = False) -> MatrixLike: ...


def face_matrix(face_vertices: Sequence[Sequence[int]], rtype: str = "array", normalize: bool = False) -> MatrixLike:
    """Creates a face-vertex adjacency matrix.

    Parameters
    ----------
    face_vertices
        List of lists, vertices per face.
    rtype
        Format of the result.
    normalize
        If `True`, divide each nonzero entry by the number of vertices in its face.

    Returns
    -------
    list[list[float]] | numpy.typing.NDArray[Any] | scipy.sparse.spmatrix
        Constructed face matrix.

    """
    from scipy.sparse import coo_matrix

    if normalize:
        f = array([(i, j, 1.0 / len(vertices)) for i, vertices in enumerate(face_vertices) for j in vertices])
    else:
        f = array([(i, j, 1.0) for i, vertices in enumerate(face_vertices) for j in vertices])
    F = coo_matrix((f[:, 2], (f[:, 0].astype(int), f[:, 1].astype(int))))
    return _return_matrix(F, rtype)


# ==============================================================================
# degree
# ==============================================================================


@overload
def degree_matrix(adjacency: Sequence[Sequence[int]], rtype: Literal["array"] = "array") -> NDArray[Any]: ...


@overload
def degree_matrix(adjacency: Sequence[Sequence[int]], rtype: Literal["list"]) -> list[list[float]]: ...


@overload
def degree_matrix(adjacency: Sequence[Sequence[int]], rtype: SparseFormat) -> "spmatrix": ...


@overload
def degree_matrix(adjacency: Sequence[Sequence[int]], rtype: str) -> MatrixLike: ...


def degree_matrix(adjacency: Sequence[Sequence[int]], rtype: str = "array") -> MatrixLike:
    """Creates a matrix representing vertex degrees.

    Parameters
    ----------
    adjacency
        List of lists, vertex adjacency data.
    rtype
        Format of the result.

    Returns
    -------
    list[list[float]] | numpy.typing.NDArray[Any] | scipy.sparse.spmatrix
        Constructed degree matrix.

    """
    from scipy.sparse import coo_matrix

    d = [(len(adjacency[i]), i, i) for i in range(len(adjacency))]
    data, rows, cols = zip(*d)
    D = coo_matrix((data, (rows, cols))).asfptype()
    return _return_matrix(D, rtype)


# ==============================================================================
# connectivity
# ==============================================================================


@overload
def connectivity_matrix(edges: Sequence[Sequence[int]], rtype: Literal["array"] = "array") -> NDArray[Any]: ...


@overload
def connectivity_matrix(edges: Sequence[Sequence[int]], rtype: Literal["list"]) -> list[list[float]]: ...


@overload
def connectivity_matrix(edges: Sequence[Sequence[int]], rtype: Literal["csr"]) -> "csr_matrix": ...


@overload
def connectivity_matrix(edges: Sequence[Sequence[int]], rtype: Literal["csc"]) -> "csc_matrix": ...


@overload
def connectivity_matrix(edges: Sequence[Sequence[int]], rtype: Literal["coo"]) -> "coo_matrix": ...


@overload
def connectivity_matrix(edges: Sequence[Sequence[int]], rtype: str) -> MatrixLike: ...


def connectivity_matrix(edges: Sequence[Sequence[int]], rtype: str = "array") -> MatrixLike:
    r"""Creates a connectivity matrix from a list of vertex index pairs.

    Parameters
    ----------
    edges
        List of lists [[node_i, node_j], [node_k, node_l]].
    rtype
        Format of the result.

    Returns
    -------
    list[list[float]] | numpy.typing.NDArray[Any] | scipy.sparse.spmatrix
        Constructed connectivity matrix.

    Notes
    -----
    The connectivity matrix encodes how edges in a graph are connected
    together. Each row represents an edge and has 1 and -1 inserted into the
    columns for the start and end nodes.

    $$
    \mathbf{C}_{ij} =
    \begin{cases}
        -1 & \text{if edge } i \text{ starts at vertex } j \\
        +1 & \text{if edge } i \text{ ends at vertex } j \\
        0  & \text{otherwise}
    \end{cases}
    $$

    A connectivity matrix is generally sparse and will perform superior
    in numerical calculations as a sparse matrix.

    Examples
    --------
    >>> connectivity_matrix([[0, 1], [0, 2], [0, 3]], rtype="array")
    array([[-1.,  1.,  0.,  0.],
           [-1.,  0.,  1.,  0.],
           [-1.,  0.,  0.,  1.]])

    """
    from scipy.sparse import coo_matrix

    m = len(edges)
    data = array([-1] * m + [1] * m)
    rows = array(list(range(m)) + list(range(m)))
    cols = array([edge[0] for edge in edges] + [edge[1] for edge in edges])
    C = coo_matrix((data, (rows, cols))).asfptype()
    return _return_matrix(C, rtype)


# ==============================================================================
# laplacian
# ==============================================================================


# change this to a procedural approach
# constructing (fundamental) matrices should not involve matrix operations
@overload
def laplacian_matrix(edges: Sequence[Sequence[int]], normalize: bool = False, rtype: Literal["array"] = "array") -> NDArray[Any]: ...


@overload
def laplacian_matrix(edges: Sequence[Sequence[int]], normalize: bool, rtype: Literal["list"]) -> list[list[float]]: ...


@overload
def laplacian_matrix(edges: Sequence[Sequence[int]], normalize: bool, rtype: SparseFormat) -> "spmatrix": ...


@overload
def laplacian_matrix(edges: Sequence[Sequence[int]], normalize: bool = False, rtype: str = "array") -> MatrixLike: ...


def laplacian_matrix(edges: Sequence[Sequence[int]], normalize: bool = False, rtype: str = "array") -> MatrixLike:
    r"""Creates a laplacian matrix from a list of edge topologies.

    Parameters
    ----------
    edges
        List of lists [[node_i, node_j], [node_k, node_l]].
    normalize
        If `True`, normalize each row by its diagonal entry.
    rtype
        Format of the result.

    Returns
    -------
    list[list[float]] | numpy.typing.NDArray[Any] | scipy.sparse.spmatrix
        Constructed Laplacian matrix.

    Notes
    -----
    The laplacian matrix is defined as

    $$
    \mathbf{L} = \mathbf{C}^{\mathrm{T}} \mathbf{C}
    $$

    The current implementation only supports umbrella weights.

    Examples
    --------
    >>> laplacian_matrix([[0, 1], [0, 2], [0, 3]], rtype="array")
    array([[ 3., -1., -1., -1.],
           [-1.,  1.,  0.,  0.],
           [-1.,  0.,  1.,  0.],
           [-1.,  0.,  0.,  1.]])

    """
    from scipy.sparse import csr_matrix

    C = connectivity_matrix(edges, rtype="csr")
    L = C.transpose().dot(C)
    if normalize:
        L = L / L.diagonal().reshape((-1, 1))
        L = csr_matrix(L)
    return _return_matrix(L, rtype)


# ==============================================================================
# structural
# ==============================================================================


@overload
def equilibrium_matrix(C: ArrayLike, xyz: ArrayLike, free: Sequence[int], rtype: Literal["array"] = "array") -> NDArray[Any]: ...


@overload
def equilibrium_matrix(C: ArrayLike, xyz: ArrayLike, free: Sequence[int], rtype: Literal["list"]) -> list[list[float]]: ...


@overload
def equilibrium_matrix(C: ArrayLike, xyz: ArrayLike, free: Sequence[int], rtype: SparseFormat) -> "spmatrix": ...


@overload
def equilibrium_matrix(C: ArrayLike, xyz: ArrayLike, free: Sequence[int], rtype: str) -> MatrixLike: ...


def equilibrium_matrix(C: ArrayLike, xyz: ArrayLike, free: Sequence[int], rtype: str = "array") -> MatrixLike:
    r"""Construct the equilibrium matrix of a structural system.

    Parameters
    ----------
    C
        Connectivity matrix (m x n).
    xyz
        Array of vertex coordinates (n x 3).
    free
        The index values of the free vertices.
    rtype
        Format of the result.

    Returns
    -------
    list[list[float]] | numpy.typing.NDArray[Any] | scipy.sparse.spmatrix
        Constructed equilibrium matrix.

    Notes
    -----
    Analysis of the equilibrium matrix reveals some of the properties of the
    structural system, its size is (2ni x m) where ni is the number of free or
    internal nodes. It is calculated by

    $$
    \mathbf{E}
    =
    \left[
        \begin{array}{c}
            \mathbf{C}^{\mathrm{T}}_{\mathrm{i}}\mathbf{U} \\[0.3em]
            \hline \\[-0.7em]
            \mathbf{C}^{\mathrm{T}}_{\mathrm{i}}\mathbf{V}
        \end{array}
    \right].
    $$

    The matrix of vertex coordinates is vectorised to speed up the
    calculations.

    Examples
    --------
    >>> C = connectivity_matrix([[0, 1], [0, 2], [0, 3]])
    >>> xyz = [[0, 0, 1], [0, 1, 0], [-1, -1, 0], [1, -1, 0]]
    >>> equilibrium_matrix(C, xyz, [0], rtype="array")
    array([[ 0.,  1., -1.],
           [-1.,  1.,  1.]])

    """
    from scipy.sparse import csr_matrix
    from scipy.sparse import diags
    from scipy.sparse import vstack as svstack

    xyz = asarray(xyz, dtype=float)
    # Keep the concrete sparse matrix separate from the general ArrayLike input.
    C_ = csr_matrix(C)
    xy = xyz[:, :2]
    uv = cast(NDArray[Any], C_.dot(xy))
    # SciPy's overload does not accept the supported sequence-of-offsets form.
    offsets = cast(Any, [0])
    U = diags([uv[:, 0].flatten()], offsets)
    V = diags([uv[:, 1].flatten()], offsets)
    # SciPy types transpose as the abstract sparse base, whose stub omits indexing.
    Ct = cast(Any, C_.transpose())
    Cti = Ct[free, :]
    E = svstack((Cti.dot(U), Cti.dot(V)))
    return _return_matrix(E, rtype)


def mass_matrix(
    Ct: "spmatrix",
    ks: NDArray[Any],
    q: Union[NDArray[Any], float] = 0,
    c: float = 1,
    tiled: bool = True,
) -> NDArray[Any]:
    r"""Creates a graph's nodal mass matrix.

    Parameters
    ----------
    Ct
        Sparse transpose of the connectivity matrix (n x m).
    ks
        Vector of member EA / L (m x 1).
    q
        Vector of member force densities (m x 1).
    c
        Convergence factor.
    tiled
        Whether to tile horizontally by 3 for x, y, z.

    Returns
    -------
    numpy.typing.NDArray[Any]
        Mass matrix, either (m x 1) or (m x 3).

    Notes
    -----
    The mass matrix is defined as the sum of the member axial stiffnesses
    (inline) of the elements connected to each node, plus the force density.
    The force density ensures a non-zero value in form-finding/pre-stress
    modelling where E=0.

    $$
    \mathbf{m} =
    |\mathbf{C}^\mathrm{T}|
    (\mathbf{E} \circ \mathbf{A} \oslash \mathbf{l} + \mathbf{f} \oslash \mathbf{l})
    $$

    """
    # SciPy's sparse base type omits the NumPy ufunc support of concrete matrices.
    m = c * absolute(cast(Any, Ct)).dot(ks + q)
    if tiled:
        return tile(m.reshape((-1, 1)), (1, 3))
    return m


def stiffness_matrix() -> NoReturn:
    """Raise because stiffness matrix construction is not implemented.

    Raises
    ------
    NotImplementedError
        Always.

    """
    raise NotImplementedError


# ==============================================================================
# Fundamentals
# ==============================================================================


def nullspace(A: ArrayLike, tol: float = 0.001) -> NDArray[Any]:
    r"""Calculates the nullspace of the input matrix A.

    Parameters
    ----------
    A
        Matrix A represented as an array or list.
    tol
        Tolerance.

    Returns
    -------
    NDArray[Any]
        Null(A).

    Notes
    -----
    The nullspace is the set of vector solutions to the equation

    $$
    \mathbf{A} \mathbf{x} = 0
    $$

    where 0 is a vector of zeros.

    When determining the nullspace using SVD decomposition (A = U S Vh),
    the right-singular vectors (rows of Vh or columns of V) corresponding to
    vanishing singular values of A, span the nullspace of A.

    Examples
    --------
    >>> nullspace(array([[2, 3, 5], [-4, 2, 3]]))
    array([[-0.03273853],
           [-0.85120179],
           [ 0.52381648]])

    """
    from scipy.linalg import svd

    A = atleast_2d(asarray(A, dtype=float))
    u, s, vh = svd(A, compute_uv=True)
    tol = s[0] * tol
    r = (s >= tol).sum()
    # nullspace
    # ---------
    # if A is m x n
    # the last (n - r) columns of v (or the last n - r rows of vh)
    null = vh[r:].conj().T
    return null


def rank(A: ArrayLike, tol: float = 0.001) -> integer[Any]:
    r"""Calculates the rank of the input matrix A.

    Parameters
    ----------
    A
        Matrix A represented as an array or list.
    tol
        Tolerance.

    Returns
    -------
    numpy.integer[Any]
        rank(A)

    Notes
    -----
    The rank of a matrix is the maximum number of linearly independent rows in
    a matrix. Note that the row rank is equal to the column rank of the matrix.

    Examples
    --------
    >>> int(rank([[1, 2, 1], [-2, -3, 1], [3, 5, 0]]))
    2

    """
    from scipy.linalg import svd

    A = atleast_2d(asarray(A, dtype=float))
    # SciPy's return type does not narrow to an array when compute_uv is False.
    s = cast(NDArray[Any], svd(A, compute_uv=False))
    tol = s[0] * tol
    r = (s >= tol).sum()
    return r


@overload
def dof(A: ArrayLike, tol: float = 0.001, condition: Literal[False] = False) -> tuple[integer[Any], integer[Any]]: ...


@overload
def dof(A: ArrayLike, tol: float, condition: Literal[True]) -> tuple[integer[Any], integer[Any], float]: ...


def dof(A: ArrayLike, tol: float = 0.001, condition: bool = False) -> Union[tuple[integer[Any], integer[Any]], tuple[integer[Any], integer[Any], float]]:
    r"""Returns the degrees-of-freedom of the input matrix A.

    Parameters
    ----------
    A
        Matrix A represented as an array or list.
    tol
        Tolerance.
    condition
        Return the condition number of the matrix.

    Returns
    -------
    tuple[numpy.integer[Any], numpy.integer[Any]] | tuple[numpy.integer[Any], numpy.integer[Any], float]
        The column and row degrees of freedom. If `condition` is `True`,
        the condition number is included as the third element.

    Notes
    -----
    The degrees-of-freedom are the number of columns and rows minus the rank.

    Examples
    --------
    >>> from numpy import allclose
    >>> d = dof([[2, -1, 3], [1, 0, 1], [0, 2, -1], [1, 1, 4]], condition=True)
    >>> allclose(d, (0, 1, 5.073596551))
    True

    """
    A = atleast_2d(asarray(A, dtype=float))
    r = rank(A, tol=tol)
    k = A.shape[1] - r
    m = A.shape[0] - r
    if condition:
        c = cond(A)
        return k, m, c
    return k, m


def pivots(U: ArrayLike, tol: Union[float, None] = None) -> list[int]:
    r"""Identify the pivots of input matrix U.

    Parameters
    ----------
    U
        Matrix U represented as an array or list.

    Returns
    -------
    list[int]
        Pivot column indices.

    Notes
    -----
    If the matrix U is in Reduced Row Echelon Form,
    the pivots are the columns with leading non-zero coefficients per row.

    Examples
    --------
    >>> A = [[1, 0, 1, 3], [2, 3, 4, 7], [-1, -3, -3, -4]]
    >>> n = rref(A)
    >>> pivots(n)  # doctest: +SKIP
    [0, 1]

    """
    if tol is None:
        tol = sys.float_info.epsilon
    U = atleast_2d(array(U, dtype=float))
    U[absolute(U) < tol] = 0.0
    pivots = []
    for row in U:
        cols = nonzero(row)[0]
        if len(cols):
            pivots.append(cols[0])
    return pivots


def nonpivots(U: ArrayLike, tol: Union[float, None] = None) -> list[int]:
    r"""Identify the non-pivots of input matrix U.

    Parameters
    ----------
    U
        Matrix U represented as an array or list.

    Returns
    -------
    list[int]
        Non-pivot column indices.

    Notes
    -----
    If the matrix U is in Reduced Row Echelon Form,
    the nonpivots are the columns with non-zero coefficients that are not leading their row.

    Examples
    --------
    >>> A = [[1, 0, 1, 3], [2, 3, 4, 7], [-1, -3, -3, -4]]
    >>> n = rref(A)
    >>> nonpivots(n)  # doctest: +SKIP
    [2, 3]

    """
    U = atleast_2d(asarray(U, dtype=float))
    cols = pivots(U, tol=tol)
    return list(set(range(U.shape[1])) - set(cols))


def rref(A: ArrayLike, tol: Union[float, None] = None) -> Union[NDArray[Any], None]:
    r"""Reduced row-echelon form of matrix A.

    Parameters
    ----------
    A
        Matrix A represented as an array or list.
    tol
        Tolerance.

    Returns
    -------
    NDArray[Any]
        RREF of A.

    Notes
    -----
    A matrix is in reduced row-echelon form after Gauss-Jordan elimination.

    """
    from scipy.linalg import qr

    A = atleast_2d(asarray(A, dtype=float))

    # do qr with column pivoting
    # to have non-decreasing absolute values on the diagonal of R
    # column pivoting ensures that the largest absolute value is used
    # as leading element
    # SciPy's return type does not narrow to the default two-array QR result.
    _, U = cast(tuple[NDArray[Any], NDArray[Any]], qr(A))
    lead_pos = 0
    num_rows, num_cols = U.shape
    for r in range(num_rows):
        if lead_pos >= num_cols:
            return
        i = r
        # find a nonzero lead in column lead_pos
        while U[i][lead_pos] == 0:
            i += 1
            if i == num_rows:
                i = r
                lead_pos += 1
                if lead_pos == num_cols:
                    return
        # swap the row with the nonzero lead with the current row
        U[[i, r]] = U[[r, i]]
        # "normalize" the values of the row
        lead_val = U[r][lead_pos]
        U[r] = U[r] / lead_val
        # make sure all other column values are zero
        for i in range(num_rows):
            if i != r:
                lead_val = U[i][lead_pos]
                U[i] = U[i] - lead_val * U[r]
        # go to the next column
        lead_pos += 1
    return U


# ==============================================================================
# Factorisation
# ==============================================================================


def chofactor(A: ArrayLike) -> tuple[NDArray[Any], bool_]:
    r"""Returns the Cholesky factorisation/decomposition matrix.

    Parameters
    ----------
    A
        Matrix A represented as an (m x m) array.

    Returns
    -------
    NDArray[Any]
        Matrix (m x m) with upper/lower triangle containing Cholesky factor of A.

    Notes
    -----
    The Cholesky factorisation decomposes a Hermitian positive-definite matrix
    into the product of a lower/upper triangular matrix and its transpose.

    $$
    \mathbf{A} = \mathbf{L} \mathbf{L}^{\mathrm{T}}
    $$

    Examples
    --------
    >>> chofactor(array([[25, 15, -5], [15, 18, 0], [-5, 0, 11]]))
    (array([[ 5.,  3., -1.],
           [ 0.,  3.,  1.],
           [ 0.,  0.,  3.]]), array(False))

    """
    from scipy.linalg import cho_factor

    A = asarray(A, dtype=float)
    # SciPy's return type does not describe the NumPy boolean scalar precisely.
    return cast(tuple[NDArray[Any], bool_], cho_factor(A))


def lufactorized(A: Any) -> Callable[[ArrayLike], NDArray[Any]]:
    r"""Return a function for solving a sparse linear system (LU decomposition).

    Parameters
    ----------
    A
        Matrix A represented as an (m x n) array.

    Returns
    -------
    Callable[[ArrayLike], NDArray[Any]]
        Function to solve linear system with input matrix (n x 1).

    Notes
    -----
    LU decomposition factors a matrix as the product of a lower triangular and
    an upper triangular matrix L and U.

    $$
    \mathbf{A} = \mathbf{L} \mathbf{U}
    $$

    Examples
    --------
    >>> fn = lufactorized(array([[3, 2, -1], [2, -2, 4], [-1, 0.5, -1]]))
    >>> fn(array([1, -2, 0]))
    array([ 1., -2., -2.])

    """
    from scipy.sparse.linalg import factorized

    solve = factorized(A)

    def solve_array(b: ArrayLike) -> NDArray[Any]:
        return cast(NDArray[Any], solve(asarray(b, dtype=float)))

    return solve_array


# ------------------------------------------------------------------------------
# Geometry
# ------------------------------------------------------------------------------


def uvw_lengths(C: Any, X: ArrayLike) -> tuple[NDArray[Any], NDArray[Any]]:
    r"""Calculates the lengths and co-ordinate differences.

    Parameters
    ----------
    C
        Connectivity matrix (m x n).
    X
        Co-ordinates of vertices/points (n x 3).

    Returns
    -------
    tuple[NDArray[Any], NDArray[Any]]
        The coordinate-difference vectors with shape `(m, 3)`, followed by
        the member lengths with shape `(m, 1)`.

    Examples
    --------
    >>> from compas.linalg import connectivity_matrix
    >>> C = connectivity_matrix([[0, 1], [1, 2]], "csr")
    >>> X = array([[0, 0, 0], [1, 1, 0], [0, 0, 1]])
    >>> uvw_lengths(C, X)
    (array([[ 1.,  1.,  0.],
           [-1., -1.,  1.]]), array([[1.41421356],
           [1.73205081]]))

    """
    uvw = C.dot(X)
    return uvw, normrow(uvw)


def normrow(A: ArrayLike) -> NDArray[Any]:
    """Calculates the 2-norm of each row of matrix A.

    Parameters
    ----------
    A
        Matrix A represented as an (m x n) array.

    Returns
    -------
    NDArray[Any]
        Column vector (m x 1) of values.

    Notes
    -----
    The calculation is the Euclidean 2-norm, i.e. the square root of the sum
    of the squares of the elements in each row, this equates to the "length" of
    the m row vectors.

    Examples
    --------
    >>> normrow(
    ...     array(
    ...         [
    ...             [
    ...                 2,
    ...                 -1,
    ...                 3,
    ...             ],
    ...             [1, 0, 1],
    ...             [0, 2, -1],
    ...         ]
    ...     )
    ... )
    array([[3.74165739],
           [1.41421356],
           [2.23606798]])

    """
    A = atleast_2d(asarray(A, dtype=float))
    return ((A**2).sum(axis=1) ** 0.5).reshape((-1, 1))


def normalizerow(A: ArrayLike, do_nan_to_num: bool = True) -> NDArray[Any]:
    """Normalise the rows of matrix A.

    Parameters
    ----------
    A
        Matrix A represented as an (m x n) array.
    do_nan_to_num
        Convert NaNs and INF to numbers, default=True.

    Returns
    -------
    NDArray[Any]
        Matrix of normalized row vectors (m x n).

    Notes
    -----
    Normalises the row vectors of A by the normrows, i.e. creates an array of
    vectors where the row vectors have length of unity.

    Tiling is not necessary, because of NumPy's broadcasting behaviour.

    Examples
    --------
    >>> normalizerow(
    ...     array(
    ...         [
    ...             [
    ...                 2,
    ...                 -1,
    ...                 3,
    ...             ],
    ...             [1, 0, 1],
    ...             [0, 2, -1],
    ...         ]
    ...     )
    ... )
    array([[ 0.53452248, -0.26726124,  0.80178373],
           [ 0.70710678,  0.        ,  0.70710678],
           [ 0.        ,  0.89442719, -0.4472136 ]])

    """
    if do_nan_to_num:
        return nan_to_num(A / normrow(A))
    else:
        return A / normrow(A)


def rot90(vectors: ArrayLike, axes: ArrayLike) -> NDArray[Any]:
    """Rotate an array of vectors through 90 degrees around an array of axes.

    Parameters
    ----------
    vectors
        An array of row vectors (m x 3).
    axes
        An array of axes (m x 3).

    Returns
    -------
    NDArray[Any]
        Matrix of row vectors (m x 3).

    Notes
    -----
    Computes the cross product of each row vector with its corresponding axis,
    and then rescales the resulting normal vectors to match the length of the
    original row vectors.

    Examples
    --------
    >>> vectors = array([[2, 1, 3], [2, 6, 8]])
    >>> axes = array([[7, 0, 1], [4, 4, 2]])
    >>> rot90(vectors, axes)
    array([[-0.18456235, -3.50668461,  1.29193644],
           [ 5.3748385 , -7.5247739 ,  4.2998708 ]])

    """
    # NumPy's cross type accepts a narrower input contract than ArrayLike.
    vectors_array = asarray(vectors)
    axes_array = asarray(axes)
    return normalizerow(cross(axes_array, vectors_array)) * normrow(vectors_array)


# ==============================================================================
# Solving
# ==============================================================================


def solve_with_known(A: NDArray[Any], b: NDArray[Any], x: NDArray[Any], known: Sequence[int]) -> NDArray[Any]:
    r"""Solve a system of linear equations with part of solution known.

    Parameters
    ----------
    A
        Coefficient matrix represented as an (m x n) array.
    b
        Right-hand-side represented as an (m x 1) array.
    x
        Unknowns/knowns represented as an (n x 1) array.
    known
        The indices of the known elements of `x`.

    Returns
    -------
    NDArray[Any]
        The solution vector with shape `(n, 1)`.

    Notes
    -----
    Computes the solution of the system of linear equations.

    $$
    \mathbf{A} \mathbf{x} = \mathbf{b}
    $$

    """
    from scipy.linalg import cho_factor
    from scipy.linalg import cho_solve
    from scipy.linalg import lstsq

    eps = 1 / sys.float_info.epsilon
    unknown = list(set(range(x.shape[0])) - set(known))
    A11 = A[unknown, :][:, unknown]
    A12 = A[unknown, :][:, known]
    b = b[unknown] - A12.dot(x[known])
    if cond(A11) < eps:
        Y = cho_solve(cho_factor(A11), b)
        x[unknown] = Y
        return x
    Y = lstsq(A11, b)
    x[unknown] = Y[0]
    return x


def spsolve_with_known(A: Any, b: NDArray[Any], x: NDArray[Any], known: Sequence[int]) -> NDArray[Any]:
    r"""Solve (sparse) a system of linear equations with part of solution known.

    Parameters
    ----------
    A
        Coefficient matrix (sparse) represented as an (m x n) array.
    b
        Right-hand-side represented as an (m x 1) array.
    x
        Unknowns/knowns represented as an (n x 1) array.
    known
        The indices of the known elements of `x`.

    Returns
    -------
    NDArray[Any]
        (n x 1) vector solution.

    Notes
    -----
    Computes the solution (using spsolve) of the system of linear equations.

    $$
    \mathbf{A} \mathbf{x} = \mathbf{b}
    $$

    Same function as solve_with_known, but for sparse matrix A.

    Examples
    --------
    >>> from numpy import allclose, array
    >>> A = array([[2, 1, 3], [2, 6, 8], [6, 8, 18]])
    >>> b = array([[1], [3], [5]])
    >>> x = array([[0.3], [0], [0]])
    >>> x = solve_with_known(A, b, x, [0])
    >>> allclose(x, array([[0.3], [0.4], [0.0]]))
    True

    """
    from scipy.sparse.linalg import spsolve

    unknown = list(set(range(x.shape[0])) - set(known))
    A11 = A[unknown, :][:, unknown]
    A12 = A[unknown, :][:, known]
    b = b[unknown] - A12.dot(x[known])
    x[unknown] = spsolve(A11, b)
    return x
