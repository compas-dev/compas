from collections.abc import Iterable
from collections.abc import Sequence

from compas.tolerance import TOL
from compas.typing import RealNumber
from compas.typing import RealSequence

from .vectors import dot_vectors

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
