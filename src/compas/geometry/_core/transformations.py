import math
from collections.abc import Sequence
from typing import Union

from compas import linalg
from compas.linalg.matrices import multiply_matrix_vector
from compas.linalg.matrices4x4 import matrix_from_axis_and_angle
from compas.linalg.matrices4x4 import matrix_from_scale_factors
from compas.linalg.vectors import add_vectors
from compas.linalg.vectors import add_vectors_xy
from compas.linalg.vectors import cross_vectors
from compas.linalg.vectors import dot_vectors
from compas.linalg.vectors import norm_vector
from compas.linalg.vectors import normalize_vector
from compas.linalg.vectors import scale_vector
from compas.linalg.vectors import scale_vector_xy
from compas.linalg.vectors import subtract_vectors
from compas.linalg.vectors import subtract_vectors_xy
from compas.linalg.vectors import vector_component
from compas.linalg.vectors import vector_component_xy
from compas.typing import RealNumber
from compas.typing import RealSequence
from compas.typing import RealSequences

from .angles import angle_vectors
from .distance import closest_point_on_line
from .distance import closest_point_on_line_xy
from .distance import closest_point_on_plane
from .intersections import intersection_line_plane
from .intersections import intersection_line_triangle
from .transformations_deprecated import dehomogenize as dehomogenize
from .transformations_deprecated import dehomogenize_and_unflatten_frames as dehomogenize_and_unflatten_frames
from .transformations_deprecated import homogenize as homogenize
from .transformations_deprecated import homogenize_and_flatten_frames as homogenize_and_flatten_frames
from .transformations_deprecated import local_to_world_coordinates as local_to_world_coordinates
from .transformations_deprecated import transform_frames as transform_frames
from .transformations_deprecated import transform_points as transform_points
from .transformations_deprecated import transform_vectors as transform_vectors
from .transformations_deprecated import world_to_local_coordinates as world_to_local_coordinates


# this function will not always work
# it is also a duplicate of stuff found in matrices and frame
def local_axes(a: RealSequence, b: RealSequence, c: RealSequence) -> tuple[list[RealNumber], list[RealNumber], list[RealNumber]]:
    # Raw coordinate sequences do not necessarily support vector subtraction.
    u = subtract_vectors(b, a)
    v = subtract_vectors(c, a)
    w = cross_vectors(u, v)
    v = cross_vectors(w, u)
    return normalize_vector(u), normalize_vector(v), normalize_vector(w)


def orthonormalize_axes(xaxis: RealSequence, yaxis: RealSequence) -> tuple[list[RealNumber], list[RealNumber]]:
    """Corrects xaxis and yaxis to be unit vectors and orthonormal.

    Parameters
    ----------
    xaxis
        The first axis.
    yaxis
        The second axis.

    Returns
    -------
    tuple[list[RealNumber], list[RealNumber]]
        The corrected x and y axes, in that order.

    Raises
    ------
    ValueError
        If xaxis and yaxis cannot span a plane.

    Examples
    --------
    >>> from compas.tolerance import TOL
    >>> xaxis = [1, 4, 5]
    >>> yaxis = [1, 0, -2]
    >>> xaxis, yaxis = orthonormalize_axes(xaxis, yaxis)
    >>> TOL.is_allclose(xaxis, [0.1543, 0.6172, 0.7715], atol=0.001)
    True
    >>> TOL.is_allclose(yaxis, [0.6929, 0.4891, -0.5298], atol=0.001)
    True

    """
    xaxis_length = norm_vector(xaxis)
    yaxis_length = norm_vector(yaxis)
    if not xaxis_length or not yaxis_length:
        raise ValueError("Xaxis and yaxis cannot span a plane.")
    xaxis_normalized = scale_vector(xaxis, 1.0 / xaxis_length)
    yaxis_normalized = scale_vector(yaxis, 1.0 / yaxis_length)
    zaxis = cross_vectors(xaxis_normalized, yaxis_normalized)
    if not norm_vector(zaxis):
        raise ValueError("Xaxis and yaxis cannot span a plane.")
    yaxis_orthogonal = cross_vectors(normalize_vector(zaxis), xaxis_normalized)
    return xaxis_normalized, yaxis_orthogonal


# ==============================================================================
# translate
# ==============================================================================


def translate_points(points: RealSequences, vector: RealSequence) -> list[list[RealNumber]]:
    """Translate points.

    Parameters
    ----------
    points
        A list of points.
    vector
        A translation vector.

    Returns
    -------
    list[list[RealNumber]]
        The translated points.

    """
    return [add_vectors(point, vector) for point in points]


def translate_points_xy(points: RealSequences, vector: RealSequence) -> list[list[RealNumber]]:
    """Translate points and in the XY plane.

    Parameters
    ----------
    points
        A list of points.
    vector
        A translation vector.

    Returns
    -------
    list[list[RealNumber]]
        The translated points in the XY plane (Z=0).

    """
    return [add_vectors_xy(point, vector) for point in points]


# ==============================================================================
# scale
# ==============================================================================


def scale_points(points: RealSequences, scale: RealNumber) -> list[list[RealNumber]]:
    """Scale points.

    Parameters
    ----------
    points
        A list of points.
    scale
        A scaling factor.

    Returns
    -------
    list[list[RealNumber]]
        The scaled points.

    """
    T = matrix_from_scale_factors([scale, scale, scale])
    return _transform_point_list(points, T)


def scale_points_xy(points: RealSequences, scale: RealNumber) -> list[list[RealNumber]]:
    """Scale points in the XY plane.

    Parameters
    ----------
    points
        A list of points.
    scale
        A scaling factor.

    Returns
    -------
    list[list[RealNumber]]
        The scaled points in the XY plane (Z=0).

    """
    T = matrix_from_scale_factors([scale, scale, 0])
    return _transform_point_list(points, T)


# ==============================================================================
# rotate
# ==============================================================================


def rotate_points(
    points: RealSequences,
    angle: float,
    axis: Union[RealSequence, None] = None,
    origin: Union[RealSequence, None] = None,
) -> list[list[RealNumber]]:
    """Rotates points around an arbitrary axis in 3D.

    Parameters
    ----------
    points
        A list of points.
    angle
        The angle of rotation in radians.
    axis
        The rotation axis.
        Default is `[0.0, 0.0, 1.0]`
    origin
        The origin of the rotation axis.
        Default is `[0.0, 0.0, 0.0]`.

    Returns
    -------
    list[list[RealNumber]]
        The rotated points

    Notes
    -----
    This uses a standard rotation matrix.[^rotate-points-rotation-matrix]

    References
    ----------
    [^rotate-points-rotation-matrix]: [Rotation matrix](https://en.wikipedia.org/wiki/Rotation_matrix)

    """
    if axis is None:
        axis = [0.0, 0.0, 1.0]
    if origin is None:
        origin = [0.0, 0.0, 0.0]

    R = matrix_from_axis_and_angle(axis, angle, origin)
    return _transform_point_list(points, R)


def rotate_points_xy(points: RealSequences, angle: float, origin: Union[RealSequence, None] = None) -> list[list[RealNumber]]:
    """Rotates points in the XY plane around the Z axis at a specific origin.

    Parameters
    ----------
    points
        A list of points.
    angle
        The angle of rotation in radians.
    origin
        The origin of the rotation axis.
        Default is `[0.0, 0.0, 0.0]`.

    Returns
    -------
    list[list[RealNumber]]
        The rotated points in the XY plane (Z=0).

    """
    if not origin:
        origin = [0.0, 0.0, 0.0]

    cosa = math.cos(angle)
    sina = math.sin(angle)
    R = [[cosa, -sina, 0.0], [sina, cosa, 0.0], [0.0, 0.0, 1.0]]
    # translate points
    points = translate_points_xy(points, scale_vector_xy(origin, -1.0))
    # rotate points
    points = [multiply_matrix_vector(R, point) for point in points]
    # translate points back
    points = translate_points_xy(points, origin)
    return points


# ==============================================================================
# mirror
# ==============================================================================


def mirror_vector_vector(v1: RealSequence, v2: RealSequence) -> list[RealNumber]:
    """Mirrors vector about vector.

    Parameters
    ----------
    v1
        The vector.
    v2
        The normalized vector as mirror axis

    Returns
    -------
    list[float]
        The mirrored vector.

    Notes
    -----
    This follows the standard vector reflection formula.[^mirror-vector-vector-formula]

    References
    ----------
    [^mirror-vector-vector-formula]: [How to get a reflection vector?](https://math.stackexchange.com/questions/13261/how-to-get-a-reflection-vector)

    """
    return subtract_vectors(v1, scale_vector(v2, 2 * dot_vectors(v1, v2)))


def mirror_point_point(point: RealSequence, mirror: RealSequence) -> list[RealNumber]:
    """Mirror a point about a point.

    Parameters
    ----------
    point
        XYZ coordinates of the point to mirror.
    mirror
        XYZ coordinates of the mirror point.

    Returns
    -------
    list[float]
        The mirrored point.

    """
    return add_vectors(mirror, subtract_vectors(mirror, point))


def mirror_point_point_xy(point: RealSequence, mirror: RealSequence) -> list[RealNumber]:
    """Mirror a point about a point.

    Parameters
    ----------
    point
        XY(Z) coordinates of the point to mirror.
    mirror
        XY(Z) coordinates of the mirror point.

    Returns
    -------
    list[float]
        The mirrored point, with Z=0.

    """
    return add_vectors_xy(mirror, subtract_vectors_xy(mirror, point))


def mirror_points_point(points: RealSequences, mirror: RealSequence) -> list[list[RealNumber]]:
    """Mirror multiple points about a point.

    Parameters
    ----------
    points
        List of points.
    mirror
        The mirror point.

    Returns
    -------
    list[list[RealNumber]]
        The mirrored points, with Z=0.

    """
    return [mirror_point_point(point, mirror) for point in points]


def mirror_points_point_xy(points: RealSequences, mirror: RealSequence) -> list[list[RealNumber]]:
    """Mirror multiple points about a point.

    Parameters
    ----------
    points
        List of points with XY(Z) coordinates.
    mirror
        The XY(Z) coordinates of the mirror point.

    Returns
    -------
    list[list[RealNumber]]
        The mirrored points, with Z=0.

    """
    return [mirror_point_point_xy(point, mirror) for point in points]


def mirror_point_line(point: RealSequence, line: RealSequences) -> list[RealNumber]:
    """Mirror a point about a line.

    Parameters
    ----------
    point
        XYZ coordinates of the point to mirror.
    line
        Two points defining the mirror line.

    Returns
    -------
    list[float]
        The mirrored point.

    """
    closest = closest_point_on_line(point, line)
    return add_vectors(closest, subtract_vectors(closest, point))


def mirror_point_line_xy(point: RealSequence, line: RealSequences) -> list[RealNumber]:
    """Mirror a point about a line.

    Parameters
    ----------
    point
        XY(Z) coordinates of the point to mirror.
    line
        Two points defining the line.
        XY(Z) coordinates of the two points defining the mirror line.

    Returns
    -------
    list[float]
        The mirrored point, with Z=0.

    """
    closest = closest_point_on_line_xy(point, line)
    return add_vectors_xy(closest, subtract_vectors_xy(closest, point))


def mirror_points_line(points: RealSequences, line: RealSequences) -> list[list[RealNumber]]:
    """Mirror a point about a line.

    Parameters
    ----------
    points
        List of points to mirror.
    line
        Two points defining the mirror line.

    Returns
    -------
    list[list[RealNumber]]
        The mirrored points.

    """
    return [mirror_point_line(point, line) for point in points]


def mirror_points_line_xy(points: RealSequences, line: RealSequences) -> list[list[RealNumber]]:
    """Mirror a point about a line.

    Parameters
    ----------
    points
        List of points to mirror.
    line
        Two points defining the mirror line.

    Returns
    -------
    list[list[RealNumber]]
        The mirrored points.

    """
    return [mirror_point_line_xy(point, line) for point in points]


def mirror_point_plane(point: RealSequence, plane: RealSequences) -> list[RealNumber]:
    """Mirror a point about a plane.

    Parameters
    ----------
    point
        XYZ coordinates of mirror point.
    plane
        Base point and normal defining the mirror plane.

    Returns
    -------
    list[float]
        XYZ coordinates of the mirrored point.

    """
    closest = closest_point_on_plane(point, plane)
    return add_vectors(closest, subtract_vectors(closest, point))


def mirror_points_plane(points: RealSequences, plane: RealSequences) -> list[list[RealNumber]]:
    """Mirror a point about a plane.

    Parameters
    ----------
    points
        List of points to mirror.
    plane
        Base point and normal defining the mirror plane.

    Returns
    -------
    list[list[RealNumber]]
        The mirrored points.

    """
    return [mirror_point_plane(point, plane) for point in points]


# ==============================================================================
# project
# specify orhtogonal
# add perspective
# ==============================================================================


def project_point_plane(point: RealSequence, plane: RealSequences) -> list[RealNumber]:
    """Project a point onto a plane.

    Parameters
    ----------
    point
        XYZ coordinates of the point.
    plane
        Base point and normal vector defining the projection plane.

    Returns
    -------
    list[float]
        XYZ coordinates of the projected point.

    Raises
    ------
    ValueError
        If the plane normal has zero length.

    Notes
    -----
    The projection is in the direction perpendicular to the plane.
    The projected point is thus the closest point on the plane to the original
    point.[^project-point-plane-formula]

    References
    ----------
    [^project-point-plane-formula]: [Project a point in 3D on a given plane](https://math.stackexchange.com/questions/444968/project-a-point-in-3d-on-a-given-plane)

    Examples
    --------
    >>> from compas.geometry import project_point_plane
    >>> point = [3.0, 3.0, 3.0]
    >>> plane = ([0.0, 0.0, 0.0], [0.0, 0.0, 1.0])  # the XY plane
    >>> project_point_plane(point, plane)
    [3.0, 3.0, 0.0]

    """
    base, normal = plane
    if not norm_vector(normal):
        raise ValueError("The plane normal must have nonzero length.")
    normal = normalize_vector(normal)
    vector = subtract_vectors(point, base)
    snormal = scale_vector(normal, dot_vectors(vector, normal))
    return subtract_vectors(point, snormal)


def project_points_plane(points: RealSequences, plane: RealSequences) -> list[list[RealNumber]]:
    """Project multiple points onto a plane.

    Parameters
    ----------
    points
        List of points.
    plane
        Base point and normal vector defining the projection plane.

    Returns
    -------
    list[list[RealNumber]]
        The projected points.

    See Also
    --------
    [`project_point_plane`][compas.geometry.project_point_plane]

    """
    return [project_point_plane(point, plane) for point in points]


def project_point_line(point: RealSequence, line: RealSequences) -> list[RealNumber]:
    """Project a point onto a line.

    Parameters
    ----------
    point
        XYZ coordinates of the point.
    line
        Two points defining the projection line.

    Returns
    -------
    list[float]
        XYZ coordinates of the projected point.

    Notes
    -----
    This uses orthogonal projection onto a line.[^project-point-line-formula]

    References
    ----------
    [^project-point-line-formula]: [Linear Algebra/Orthogonal Projection Onto a Line](https://en.wikibooks.org/wiki/Linear_Algebra/Orthogonal_Projection_Onto_a_Line)

    """
    a, b = line
    ab = subtract_vectors(b, a)
    ap = subtract_vectors(point, a)
    c = vector_component(ap, ab)

    return add_vectors(a, c)


def project_point_line_xy(point: RealSequence, line: RealSequences) -> list[RealNumber]:
    """Project a point onto a line in the XY plane.

    Parameters
    ----------
    point
        XY(Z) coordinates of the point.
    line
        Two points defining the projection line.

    Returns
    -------
    list[float]
        XYZ coordinates of the projected point, with Z=0.

    Notes
    -----
    This uses orthogonal projection onto a line.[^project-point-line-xy-formula]

    References
    ----------
    [^project-point-line-xy-formula]: [Linear Algebra/Orthogonal Projection Onto a Line](https://en.wikibooks.org/wiki/Linear_Algebra/Orthogonal_Projection_Onto_a_Line)

    """
    a, b = line
    ab = subtract_vectors_xy(b, a)
    ap = subtract_vectors_xy(point, a)
    c = vector_component_xy(ap, ab)
    return add_vectors_xy(a, c)


def project_points_line(points: RealSequences, line: RealSequences) -> list[list[RealNumber]]:
    """Project points onto a line.

    Parameters
    ----------
    points
        XYZ coordinates of the points.
    line
        Two points defining the projection line.

    Returns
    -------
    list[list[RealNumber]]
        XYZ coordinates of the projected points.

    Notes
    -----
    This uses orthogonal projection onto a line.[^project-points-line-formula]

    References
    ----------
    [^project-points-line-formula]: [Linear Algebra/Orthogonal Projection Onto a Line](https://en.wikibooks.org/wiki/Linear_Algebra/Orthogonal_Projection_Onto_a_Line)

    """
    return [project_point_line(point, line) for point in points]


def project_points_line_xy(points: RealSequences, line: RealSequences) -> list[list[RealNumber]]:
    """Project points onto a line in the XY plane.

    Parameters
    ----------
    points
        XY(Z) coordinates of the points.
    line
        Two points defining the projection line.

    Returns
    -------
    list[list[RealNumber]]
        XYZ coordinates of the projected points, with Z=0.

    Notes
    -----
    This uses orthogonal projection onto a line.[^project-points-line-xy-formula]

    References
    ----------
    [^project-points-line-xy-formula]: [Linear Algebra/Orthogonal Projection Onto a Line](https://en.wikibooks.org/wiki/Linear_Algebra/Orthogonal_Projection_Onto_a_Line)

    """
    return [project_point_line_xy(point, line) for point in points]


# ==============================================================================
# reflection
# ==============================================================================


def reflect_line_plane(
    line: RealSequences,
    plane: RealSequences,
    tol: Union[float, None] = None,
) -> Union[tuple[list[RealNumber], list[RealNumber]], None]:
    """Bounce a line of a reflection plane.

    Parameters
    ----------
    line
        Two points defining the line.
    plane
        Base point and normal vector of the plane.
    tol
        A tolerance for finding the intersection between the line and the plane.
        Default is `TOL.absolute`.

    Returns
    -------
    tuple[list[float], list[float]] | None
        The reflected line defined by the intersection point of the line and plane
        and the mirrored start point of the line with respect to a line perpendicular
        to the plane through the intersection.

    Notes
    -----
    The direction of the line and plane are important.
    The line is only reflected if it points towards the front of the plane.
    This is true if the dot product of the direction vector of the line and the
    normal vector of the plane is smaller than zero.

    Examples
    --------
    >>> plane = [0, 0, 0], [0, 1, 0]
    >>> line = [-1, 1, 0], [-0.5, 0.5, 0]
    >>> reflect_line_plane(line, plane)
    ([0.0, 0.0, 0.0], [1.0, 1.0, 0.0])

    """
    x = intersection_line_plane(line, plane, tol=tol)
    if x is None:
        return

    a, b = line
    o, n = plane
    ab = subtract_vectors(b, a)

    if dot_vectors(ab, n) > 0:
        # the line does not point towards the front of the plane
        return

    mirror = x, add_vectors(x, n)
    return x, mirror_point_line(a, mirror)


def reflect_line_triangle(
    line: RealSequences,
    triangle: RealSequences,
    tol: Union[float, None] = None,
) -> Union[tuple[list[RealNumber], list[RealNumber]], None]:
    """Bounce a line of a reflection triangle.

    Parameters
    ----------
    line
        Two points defining the line.
    triangle
        The triangle vertices.
    tol
        A tolerance value for finding the intersection between the line and the triangle.
        Default is `TOL.absolute`.

    Returns
    -------
    tuple[list[float], list[float]] | None
        The reflected line defined by the intersection point of the line and triangle
        and the mirrored start point of the line with respect to a line perpendicular
        to the triangle through the intersection.

    Notes
    -----
    The direction of the line and triangle are important.
    The line is only reflected if it points towards the front of the triangle.
    This is true if the dot product of the direction vector of the line and the
    normal vector of the triangle is smaller than zero.

    Examples
    --------
    >>> triangle = [1.0, 0, 0], [-1.0, 0, 0], [0, 0, 1.0]
    >>> line = [-1, 1, 0], [-0.5, 0.5, 0]
    >>> reflect_line_triangle(line, triangle)
    ([0.0, 0.0, 0.0], [1.0, 1.0, 0.0])

    """
    x = intersection_line_triangle(line, triangle, tol=tol)
    if x is None:
        return

    a, b = line
    t1, t2, t3 = triangle
    ab = subtract_vectors(b, a)
    n = cross_vectors(subtract_vectors(t2, t1), subtract_vectors(t3, t1))

    if dot_vectors(ab, n) > 0:
        # the line does not point towards the front of the triangle
        return

    mirror = x, add_vectors(x, n)
    return x, mirror_point_line(a, mirror)


# ==============================================================================
# shear
# ==============================================================================


# ==============================================================================
# orientation
# ==============================================================================


def orient_points(
    points: RealSequences,
    reference_plane: RealSequences,
    target_plane: RealSequences,
) -> list[list[RealNumber]]:
    """Orient points from one plane to another.

    Parameters
    ----------
    points
        XYZ coordinates of the points.
    reference_plane
        Base point and normal defining a reference plane.
    target_plane
        Base point and normal defining a target plane.

    Returns
    -------
    list[list[RealNumber]]
        XYZ coordinates of the oriented points.

    Notes
    -----
    This function is useful to orient a planar problem in the xy-plane to simplify
    the calculation (see example).

    Examples
    --------
    >>> from compas.geometry import Point
    >>> from compas.geometry import orient_points
    >>> from compas.geometry import intersection_segment_segment_xy

    >>> refplane = ([0.57735, 0.57735, 0.57735], [1.0, 1.0, 1.0])
    >>> tarplane = ([0.0, 0.0, 0.0], [0.0, 0.0, 1.0])
    >>> points = [\
            [0.288675, 0.288675, 1.1547],\
            [0.866025, 0.866025, 0.0],\
            [1.077350, 0.077350, 0.57735],\
            [0.077350, 1.077350, 0.57735]\
        ]

    >>> points = orient_points(points, refplane, tarplane)
    >>> ab = points[0], points[1]
    >>> cd = points[2], points[3]
    >>> point = intersection_segment_segment_xy(ab, cd)[0]
    >>> points = orient_points([(point.x, point.y, point.z)], tarplane, refplane)

    >>> print(Point(*points[0]))
    Point(x=0.577, y=0.577, z=0.577)

    """
    axis = cross_vectors(reference_plane[1], target_plane[1])
    angle = angle_vectors(reference_plane[1], target_plane[1])
    origin = reference_plane[0]

    if angle:
        points = rotate_points(points, angle, axis, origin)

    vector = subtract_vectors(target_plane[0], reference_plane[0])
    points = translate_points(points, vector)

    return points


def _transform_point_list(points: RealSequences, matrix: Sequence[Sequence[RealNumber]]) -> list[list[RealNumber]]:
    result = linalg.transform_points(points, matrix)
    return result if isinstance(result, list) else result.tolist()
