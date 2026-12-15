import sys
from collections.abc import Callable
from typing import TYPE_CHECKING
from typing import Any
from typing import Literal
from typing import Union
from typing import cast
from typing import overload

if TYPE_CHECKING:
    from numpy import bool_
    from numpy import integer
    from numpy.typing import ArrayLike
    from numpy.typing import NDArray

# ==============================================================================
# Fundamentals
# ==============================================================================


def nullspace(A: "ArrayLike", tol: float = 0.001) -> "NDArray[Any]":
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
    from numpy import asarray
    from numpy import atleast_2d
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


def rank(A: "ArrayLike", tol: float = 0.001) -> "integer[Any]":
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
    from numpy import asarray
    from numpy import atleast_2d
    from scipy.linalg import svd

    A = atleast_2d(asarray(A, dtype=float))
    # SciPy's return type does not narrow to an array when compute_uv is False.
    s = cast("NDArray[Any]", svd(A, compute_uv=False))
    tol = s[0] * tol
    r = (s >= tol).sum()
    return r


@overload
def dof(A: "ArrayLike", tol: float = 0.001, condition: Literal[False] = False) -> tuple["integer[Any]", "integer[Any]"]: ...


@overload
def dof(A: "ArrayLike", tol: float, condition: Literal[True]) -> tuple["integer[Any]", "integer[Any]", float]: ...


def dof(A: "ArrayLike", tol: float = 0.001, condition: bool = False) -> Union[tuple["integer[Any]", "integer[Any]"], tuple["integer[Any]", "integer[Any]", float]]:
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
    from numpy import asarray
    from numpy import atleast_2d
    from numpy.linalg import cond

    A = atleast_2d(asarray(A, dtype=float))
    r = rank(A, tol=tol)
    k = A.shape[1] - r
    m = A.shape[0] - r
    if condition:
        c = cond(A)
        return k, m, c
    return k, m


def pivots(U: "ArrayLike", tol: Union[float, None] = None) -> list[int]:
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
    from numpy import absolute
    from numpy import array
    from numpy import atleast_2d
    from numpy import nonzero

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


def nonpivots(U: "ArrayLike", tol: Union[float, None] = None) -> list[int]:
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
    from numpy import asarray
    from numpy import atleast_2d

    U = atleast_2d(asarray(U, dtype=float))
    cols = pivots(U, tol=tol)
    return list(set(range(U.shape[1])) - set(cols))


def rref(A: "ArrayLike", tol: Union[float, None] = None) -> Union["NDArray[Any]", None]:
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
    from numpy import asarray
    from numpy import atleast_2d
    from scipy.linalg import qr

    A = atleast_2d(asarray(A, dtype=float))

    # do qr with column pivoting
    # to have non-decreasing absolute values on the diagonal of R
    # column pivoting ensures that the largest absolute value is used
    # as leading element
    # SciPy's return type does not narrow to the default two-array QR result.
    _, U = cast("tuple[NDArray[Any], NDArray[Any]]", qr(A))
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


def chofactor(A: "ArrayLike") -> tuple["NDArray[Any]", "bool_"]:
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
    from numpy import asarray
    from scipy.linalg import cho_factor

    A = asarray(A, dtype=float)
    # SciPy's return type does not describe the NumPy boolean scalar precisely.
    return cast("tuple[NDArray[Any], bool_]", cho_factor(A))


def lufactorized(A: Any) -> Callable[["ArrayLike"], "NDArray[Any]"]:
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
    from numpy import asarray
    from scipy.sparse.linalg import factorized

    solve = factorized(A)

    def solve_array(b: "ArrayLike") -> "NDArray[Any]":
        return cast("NDArray[Any]", solve(asarray(b, dtype=float)))

    return solve_array


# ------------------------------------------------------------------------------
# Geometry
# ------------------------------------------------------------------------------


def uvw_lengths(C: Any, X: "ArrayLike") -> tuple["NDArray[Any]", "NDArray[Any]"]:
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


def normrow(A: "ArrayLike") -> "NDArray[Any]":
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
    from numpy import asarray
    from numpy import atleast_2d
    from numpy import sum

    A = atleast_2d(asarray(A, dtype=float))
    return (sum(A**2, axis=1) ** 0.5).reshape((-1, 1))


def normalizerow(A: "ArrayLike", do_nan_to_num: bool = True) -> "NDArray[Any]":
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
        from numpy import nan_to_num

        return nan_to_num(A / normrow(A))
    else:
        return A / normrow(A)


def rot90(vectors: "ArrayLike", axes: "ArrayLike") -> "NDArray[Any]":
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
    from numpy import asarray
    from numpy import cross

    # NumPy's cross type accepts a narrower input contract than ArrayLike.
    vectors_array = asarray(vectors)
    axes_array = asarray(axes)
    return normalizerow(cross(axes_array, vectors_array)) * normrow(vectors_array)
