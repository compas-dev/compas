import sys
from collections.abc import Sequence
from itertools import chain
from typing import Any
from typing import Union

import numpy as np

from compas.geometry import area_triangle
from compas.geometry import centroid_points
from compas.geometry import closest_point_on_segment
from compas.geometry import distance_point_line
from compas.geometry import distance_point_plane
from compas.geometry import distance_point_point
from compas.geometry import normal_polygon
from compas.geometry.bestfit import bestfit_plane
from compas.itertools import window
from compas.linalg.vectors import cross_vectors
from compas.linalg.vectors import dot_vectors
from compas.linalg.vectors import length_vector
from compas.linalg.vectors import subtract_vectors
from compas.tolerance import TOL
from compas.typing import PointLike
from compas.typing import PointsLike
from compas.typing import VectorLike

# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# Colinear, Coplanar
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================


def is_colinear(a: PointLike, b: PointLike, c: PointLike, tol: Union[float, None] = None) -> Union[bool, np.bool_]:
    """Determine if three points are colinear.

    Parameters
    ----------
    a
        Point 1.
    b
        Point 2.
    c
        Point 3.
    tol
        Tolerance for comparing the area of the triangle formed by the three points to zero.
        Default is `TOL.absolute`.

    Returns
    -------
    bool
        True if the points are colinear.
        False otherwise.

    See Also
    --------
    [`is_colinear_line_line`][compas.geometry.is_colinear_line_line]
    [`is_coplanar`][compas.geometry.is_coplanar]

    """
    return TOL.is_zero(area_triangle([a, b, c]), tol)


def is_colinear_line_line(line1: Sequence[Sequence[float]], line2: Sequence[Sequence[float]], tol: Union[float, None] = None) -> Union[bool, np.bool_]:
    """Determine if two lines are colinear.

    Parameters
    ----------
    line1
        Line 1.
    line2
        Line 2.
    tol
        Tolerance for colinearity verification.
        Default is `TOL.absolute`.

    Returns
    -------
    bool
        True if the lines are colinear.
        False otherwise.

    See Also
    --------
    [`is_colinear`][compas.geometry.is_colinear]
    [`is_coplanar`][compas.geometry.is_coplanar]

    """
    a, b = line1
    c, d = line2
    return is_colinear(a, b, c, tol) and is_colinear(a, b, d, tol)


def _cross_rounding_error(u: VectorLike, v: VectorLike) -> float:
    """Bound the rounding error of the cross product of two vectors that are point differences."""
    terms = [
        abs(u[1] * v[2]) + abs(u[2] * v[1]),
        abs(u[2] * v[0]) + abs(u[0] * v[2]),
        abs(u[0] * v[1]) + abs(u[1] * v[0]),
    ]
    return 3 * sys.float_info.epsilon * length_vector(terms)


def is_coplanar(points: PointsLike, tol: Union[float, None] = None) -> bool:
    """Determine if the points are coplanar.

    Parameters
    ----------
    points
        A sequence of point locations.
    tol
        Absolute distance tolerance for planarity validation.
        Defaults to the global absolute tolerance.

    Returns
    -------
    bool
        True if the points are coplanar.
        False otherwise.

    See Also
    --------
    [`is_colinear`][compas.geometry.is_colinear]
    [`is_colinear_line_line`][compas.geometry.is_colinear_line_line]

    Notes
    -----
    Construct a stable frame from the point farthest from the first one and the
    point farthest from that baseline. Points within the tolerance of the
    baseline are considered collinear, and so are points whose cross products
    with the baseline do not exceed their rounding error. Otherwise, take the
    normal perpendicular to the baseline and center the plane between the
    extreme projections of all points. If this plane exceeds the tolerance, fit
    a plane to all points in the local frame and repeat the centered distance
    check.
    The tolerance applies to every point, including the frame's basis points.

    """
    if len(points) < 4:
        return True

    a = points[0]
    b_index = max(range(1, len(points)), key=lambda i: distance_point_point(a, points[i]))
    b = points[b_index]
    baseline = subtract_vectors(b, a)
    baseline_length = length_vector(baseline)
    if TOL.is_zero(baseline_length, tol):
        return True

    # Every point within the tolerance of the baseline means the points are collinear.
    vectors = [subtract_vectors(point, a) for point in points]
    normals = [cross_vectors(baseline, vector) for vector in vectors]
    if TOL.is_zero(max(length_vector(normal) for normal in normals) / baseline_length, tol):
        return True

    # Take the normal that exceeds its rounding error by the most, so that rounding
    # noise never decides the plane. If none does, the points are collinear.
    margins = [length_vector(normal) - _cross_rounding_error(baseline, vector) for normal, vector in zip(normals, vectors)]
    c = max(range(len(points)), key=lambda i: margins[i])
    if margins[c] <= 0:
        return True

    # Rounding also tilts the normal along the baseline, which would tilt the plane
    # along the points, so remove that component unless it is within the rounding
    # error of its own computation.
    u = [value / baseline_length for value in baseline]
    n = normals[c]
    along = dot_vectors(n, u)
    if abs(along) > 4 * sys.float_info.epsilon * length_vector(n):
        n = [n[i] - along * u[i] for i in range(3)]
    length = length_vector(n)
    n = [value / length for value in n]
    distances = [dot_vectors(n, vector) for vector in vectors]
    if TOL.is_zero(0.5 * (max(distances) - min(distances)), tol):
        return True

    # Fit in a local frame with the longest baseline along its first axis.
    v = cross_vectors(n, u)
    local = [[dot_vectors(vector, u), dot_vectors(vector, v), distance] for vector, distance in zip(vectors, distances)]
    _, normal = bestfit_plane(local)
    world_normal = [normal[0] * u[i] + normal[1] * v[i] + normal[2] * n[i] for i in range(3)]
    projections = [dot_vectors(point, normal) for point in local]

    # A centered offset permits residuals on the basis points as well as the other samples.
    return bool(TOL.is_zero(0.5 * (max(projections) - min(projections)) / length_vector(world_normal), tol))


# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# Parallel, Perpendicular
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================


def is_parallel_vector_vector(u: VectorLike, v: VectorLike, tol: Union[float, None] = None) -> Union[bool, np.bool_]:
    """Determine if two vectors are parallel.

    Parameters
    ----------
    u
        Vector 1.
    v
        Vector 2.
    tol
        Tolerance for comparing the length of the cross product of the two vectors to zero.
        Default is `TOL.absolute`.

    Returns
    -------
    bool
        True if the vectors are parallel.
        False otherwise.

    See Also
    --------
    [`is_parallel_line_line`][compas.geometry.is_parallel_line_line]
    `is_parallel_plane_plane`

    Notes
    -----
    The length of the cross product of two vectors is equal to the area of the parallelogram formed by the two vectors.
    If the vectors are parallel, the area of the parallelogram is zero.

    Therefore, this predicate is based on the comparison of the length of the cross product of the two vectors to zero,
    and not on the comparison to zero of the actual angle between the two vectors.

    """
    # Lv = length_vector(v)
    # V = scale_vector(v, 1 / Lv)
    # sinus = length_vector(scale_vector(subtract_vectors(scale_vector(V, dot_vectors(u, V)), u), Lv))
    # # for small angles, the sinus is equal to the angle in radians
    # # for larger angles, it doesn't matter :)
    # return TOL.is_angle_zero(sinus, tol)
    return TOL.is_zero(length_vector(cross_vectors(u, v)), tol)


def is_parallel_line_line(line1: Sequence[Sequence[float]], line2: Sequence[Sequence[float]], tol: Union[float, None] = None) -> Union[bool, np.bool_]:
    """Determine if two lines are parallel.

    Parameters
    ----------
    line1
        Line 1.
    line2
        Line 2.
    tol
        Tolerance for comparing the length of the cross product of the direction vectors of the two lines to zero.
        Default is `TOL.absolute`.

    Returns
    -------
    bool
        True if the lines are colinear.
        False otherwise.

    See Also
    --------
    [`is_parallel_vector_vector`][compas.geometry.is_parallel_vector_vector]
    `is_parallel_plane_plane`
    `is_perpendicular_line_line`

    """
    a, b = line1
    c, d = line2
    ab = subtract_vectors(b, a)
    cd = subtract_vectors(d, c)
    return is_parallel_vector_vector(ab, cd, tol)


def is_parallel_plane_plane(plane1: Sequence[Sequence[float]], plane2: Sequence[Sequence[float]], tol: Union[float, None] = None) -> Union[bool, np.bool_]:
    """Determine if two planes are parallel.

    Parameters
    ----------
    plane1
        Plane 1.
    plane2
        Plane 2.
    tol
        A tolerance for verifying parallelity of the plane normals.

    Returns
    -------
    bool
        True if the planes are parallel.
        False otherwise.

    See Also
    --------
    [`is_parallel_vector_vector`][compas.geometry.is_parallel_vector_vector]
    [`is_parallel_line_line`][compas.geometry.is_parallel_line_line]
    [`is_perpendicular_plane_plane`][compas.geometry.is_perpendicular_plane_plane]

    """
    return is_parallel_vector_vector(plane1[1], plane2[1], tol)


def is_perpendicular_vector_vector(u: VectorLike, v: VectorLike, tol: Union[float, None] = None) -> Union[bool, np.bool_]:
    """Determine if two vectors are perpendicular.

    Parameters
    ----------
    u
        Vector 1.
    v
        Vector 2.
    tol
        Tolerance for comparing the dot product of the two vectors to zero.
        Default is `TOL.absolute`.

    Returns
    -------
    bool
        True if the vectors are perpendicular.
        False otherwise.

    See Also
    --------
    `is_perpendicular_line_line`
    [`is_perpendicular_plane_plane`][compas.geometry.is_perpendicular_plane_plane]

    Notes
    -----
    The dot product of two vectors is equal to the product of the lengths of the two vectors and the cosine of the angle between the two vectors.
    If the vectors are perpendicular, the cosine of the angle between the two vectors is zero.

    Therefore, this predicate is based on the comparison of the dot product of the two vectors to zero,
    and not on the comparison to zero of the actual angle between the two vectors.

    """
    return TOL.is_zero(dot_vectors(u, v), tol)


def is_perpendicular_line_line(line1: Sequence[Sequence[float]], line2: Sequence[Sequence[float]], tol: Union[float, None] = None) -> Union[bool, np.bool_]:
    """Determine if two lines are perpendicular.

    Parameters
    ----------
    line1
        Line 1.
    line2
        Line 2.
    tol
        Tolerance for verifying the perpendicularity of the direction vectors of the two lines.
        Default is `TOL.absolute`.

    Returns
    -------
    bool
        True if the lines are perpendicular.
        False otherwise.

    See Also
    --------
    [`is_perpendicular_vector_vector`][compas.geometry.is_perpendicular_vector_vector]
    [`is_perpendicular_plane_plane`][compas.geometry.is_perpendicular_plane_plane]

    """
    a, b = line1
    c, d = line2
    ab = subtract_vectors(b, a)
    cd = subtract_vectors(d, c)
    return is_perpendicular_vector_vector(ab, cd, tol)


def is_perpendicular_plane_plane(plane1: Sequence[Sequence[float]], plane2: Sequence[Sequence[float]], tol: Union[float, None] = None) -> Union[bool, np.bool_]:
    """Determine if two planes are perpendicular.

    Parameters
    ----------
    plane1
        Plane 1.
    plane2
        Plane 2.
    tol
        A tolerance for verifying perpendicularity of the plane normals.

    Returns
    -------
    bool
        True if the planes are perpendicular.
        False otherwise.

    See Also
    --------
    [`is_perpendicular_vector_vector`][compas.geometry.is_perpendicular_vector_vector]
    `is_perpendicular_line_line`
    `is_parallel_plane_plane`

    """
    return is_perpendicular_vector_vector(plane1[1], plane2[1], tol)


# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# Convexity
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================


def is_polygon_convex(polygon: PointsLike) -> bool:
    """Determine if a polygon is convex.

    Parameters
    ----------
    polygon
        A polygon.

    Returns
    -------
    bool
        True if the polygon is convex.
        False otherwise.

    See Also
    --------
    `is_polyhedron_convex`

    Notes
    -----
    Use this function for *spatial* polygons.
    If the polygon is in a horizontal plane, use `is_polygon_convex_xy` instead.

    Examples
    --------
    >>> polygon = [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.4, 0.4, 0.0], [0.0, 1.0, 0.0]]
    >>> is_polygon_convex(polygon)
    False

    """
    a = polygon[0]
    o = polygon[1]
    b = polygon[2]
    oa = subtract_vectors(a, o)
    ob = subtract_vectors(b, o)
    n0 = cross_vectors(oa, ob)
    # A Sequence does not necessarily support concatenation.
    for a, o, b in window(chain(polygon, [polygon[0], polygon[1]]), 3):
        oa = subtract_vectors(a, o)
        ob = subtract_vectors(b, o)
        n = cross_vectors(oa, ob)
        if dot_vectors(n, n0) >= 0:
            continue
        else:
            return False
    return True


def is_polyhedron_convex(polyhedron: Sequence[Any]) -> bool:
    """Determine if a polyhedron is convex.

    Parameters
    ----------
    polyhedron
        A polyhedron defined by a sequence of points
        and a sequence of faces, with each face defined as a sequence of indices into the sequence of points.

    Returns
    -------
    bool
        True if the polyhedron is convex.
        False otherwise.

    See Also
    --------
    [`is_polygon_convex`][compas.geometry.is_polygon_convex]

    """
    vertices, faces = polyhedron
    for face in faces:
        base = vertices[face[0]]
        normal = normal_polygon([vertices[index] for index in face])
        direction = None
        for i in range(len(vertices)):
            if i not in face:
                point = vertices[i]
                if direction is None:
                    direction = dot_vectors(subtract_vectors(point, base), normal) >= 0
                else:
                    if dot_vectors(subtract_vectors(point, base), normal) >= 0 != direction:
                        return False
    return True


# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# Containment (Plane)
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================


def is_point_on_plane(point: PointLike, plane: PointsLike, tol: Union[float, None] = None) -> Union[bool, np.bool_]:
    """Determine if a point lies on a plane.

    Parameters
    ----------
    point
        A point.
    plane
        A plane.
    tol
        Tolerance for comparing the distance between the point and the plane to zero.
        Default is `TOL.absolute`.

    Returns
    -------
    bool
        True if the point is in on the plane.
        False otherwise.

    """
    return TOL.is_zero(distance_point_plane(point, plane), tol)


# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# Containment (Curves)
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================


def is_point_on_line(point: PointLike, line: PointsLike, tol: Union[float, None] = None) -> Union[bool, np.bool_]:
    """Determine if a point lies on a line.

    Parameters
    ----------
    point
        A point.
    line
        A line.
    tol
        Tolerance for comparing the distance between the point and the line to zero.
        Default is `TOL.absolute`.

    Returns
    -------
    bool
        True if the point is in on the line.
        False otherwise.

    """
    return TOL.is_zero(distance_point_line(point, line), tol)


def is_point_on_segment(point: PointLike, segment: PointsLike, tol: Union[float, None] = None) -> bool:
    """Determine if a point lies on a given line segment.

    Parameters
    ----------
    point
        A point.
    segment
        A line segment.
    tol
        Tolerance for comparing the distance between the point and the line segment to zero.
        Default is `TOL.absolute`.

    Returns
    -------
    bool
        True if the point is on the line segment.
        False otherwise.

    """
    a, b = segment

    d_ab = distance_point_point(a, b)
    if d_ab == 0:
        return False

    if not is_point_on_line(point, (a, b), tol=tol):
        return False

    d_pa = distance_point_point(a, point)
    d_pb = distance_point_point(b, point)

    if TOL.is_close(d_pa + d_pb, d_ab, rtol=0, atol=tol):
        return True
    return False


def is_point_on_polyline(point: PointLike, polyline: PointsLike, tol: Union[float, None] = None) -> bool:
    """Determine if a point is on a polyline.

    Parameters
    ----------
    point
        A point.
    polyline
        A polyline.
    tol
        Tolerance for comparing the distance between the point and the polyline to zero.
        Default is `TOL.absolute`.

    Returns
    -------
    bool
        True if the point is on the polyline.
        False otherwise.

    """
    for i in range(len(polyline) - 1):
        a = polyline[i]
        b = polyline[i + 1]
        c = closest_point_on_segment(point, (a, b))

        if TOL.is_zero(distance_point_point(point, c), tol):
            return True

    return False


def is_point_on_circle(point: Sequence[float], circle: Sequence[Any], tol: Union[float, None] = None) -> Union[bool, np.bool_]:
    """Determine if a point lies on a circle.

    Parameters
    ----------
    point
        A point.
    circle
        A circle.
    tol
        A tolerance for membership verification.

    Returns
    -------
    bool
        True if the point lies on the circle.
        False otherwise.

    """
    plane, radius = circle
    if is_point_on_plane(point, plane):
        return TOL.is_zero(distance_point_point(point, plane[0]) - radius, tol)
    return False


# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# Containment (Surfaces)
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================


# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# Containment (Shapes)
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================


def is_point_in_circle(point: PointLike, circle: Sequence[Any], tol: Union[float, None] = None) -> Union[bool, np.bool_]:
    """Determine if a point lies in a circle.

    Parameters
    ----------
    point
        A point.
    circle
        A circle.

    Returns
    -------
    bool
        True if the point lies in the circle.
        False otherwise.

    """
    plane, radius = circle
    if is_point_on_plane(point, plane, tol=tol):
        return TOL.is_positive(radius - distance_point_point(point, plane[0]), tol)
    return False


def is_point_in_triangle(point: PointLike, triangle: PointsLike, tol: Union[float, None] = None) -> bool:
    """Determine if a point is in the interior of a triangle.

    Parameters
    ----------
    point
        A point.
    triangle
        A triangle.

    Returns
    -------
    bool
        True if the point is in inside the triangle.
        False otherwise.

    See Also
    --------
    compas.geometry.is_point_in_triangle_xy

    """

    def is_on_same_side(p1: PointLike, p2: PointLike, segment: PointsLike) -> bool:
        a, b = segment
        v = subtract_vectors(b, a)
        c1 = cross_vectors(v, subtract_vectors(p1, a))
        c2 = cross_vectors(v, subtract_vectors(p2, a))
        if dot_vectors(c1, c2) >= 0:
            return True
        return False

    a, b, c = triangle

    if is_point_on_plane(point, (a, normal_polygon(triangle)), tol=tol):
        if is_on_same_side(point, a, (b, c)) and is_on_same_side(point, b, (a, c)) and is_on_same_side(point, c, (a, b)):
            return True

    return False


def is_point_in_polygon(point: Sequence[float], polygon: Sequence[Sequence[float]], tol: Union[float, None] = None) -> bool:
    """Determine if a point is in the interior of a polygon.

    Parameters
    ----------
    point
        A point.
    polygon
        A polygon.

    Returns
    -------
    bool
        True if the point is in inside the polygon.
        False otherwise.

    """
    raise NotImplementedError


# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# Containment (Solids)
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================


def is_point_in_sphere(point: Sequence[float], sphere: Sequence[Any], tol: Union[float, None] = None) -> Union[bool, np.bool_]:
    """Determine if a point lies in a sphere.

    Parameters
    ----------
    point
        A point.
    sphere
        A sphere.

    Returns
    -------
    bool
        True if the point lies in the sphere.
        False otherwise.

    """
    center, radius = sphere
    return TOL.is_positive(radius - distance_point_point(point, center), tol)


def is_point_in_aab(point: Sequence[float], box: Sequence[Sequence[float]], tol: Union[float, None] = None) -> bool:
    """Determine if a point lies in an axis-aligned box.

    Parameters
    ----------
    point
        A point.
    box
        An axis-aligned box defined by the min/max corners.

    Returns
    -------
    bool
        True if the point lies in the box.
        False otherwise.

    """
    a, b = box
    return all(TOL.is_between(point[i], minval=a[i], maxval=b[i], atol=tol) for i in range(3))


def is_point_in_polyhedron(point: Sequence[float], polyhedron: Sequence[Any], tol: Union[float, None] = None) -> bool:
    """Determine if the point lies inside the given polyhedron.

    Parameters
    ----------
    point
        The test point.
    polyhedron
        The polyhedron defined by a sequence of points
        and a sequence of faces, with each face defined as a sequence of indices into the sequence of points.

    Returns
    -------
    bool
        True, if the point lies in the polyhedron.
        False, otherwise.

    """
    vertices, faces = polyhedron
    polygons = [[vertices[index] for index in face] for face in faces]
    planes = [[centroid_points(polygon), normal_polygon(polygon)] for polygon in polygons]
    return all(is_point_behind_plane(point, plane, tol=tol) for plane in planes)


def is_point_infrontof_plane(point: Sequence[float], plane: Sequence[Sequence[float]], tol: Union[float, None] = None) -> Union[bool, np.bool_]:
    """Determine if a point lies in front of a plane.

    Parameters
    ----------
    point
        A point.
    plane
        A plane.
    tol
        A tolerance for membership verification.

    Returns
    -------
    bool
        True if the point is in front of the plane.
        False otherwise.

    """
    return TOL.is_positive(dot_vectors(subtract_vectors(point, plane[0]), plane[1]), tol)


def is_point_behind_plane(point: PointLike, plane: PointsLike, tol: Union[float, None] = None) -> Union[bool, np.bool_]:
    """Determine if a point lies behind a plane.

    Parameters
    ----------
    point
        A point.
    plane
        A plane.
    tol
        A tolerance for membership verification.

    Returns
    -------
    bool
        True if the point is in front of the plane.
        False otherwise.

    """
    return TOL.is_negative(dot_vectors(subtract_vectors(point, plane[0]), plane[1]), tol)


# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# Deprecated
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================
# =============================================================================


# def is_intersection_line_line(l1, l2, tol=None):
#     """Verifies if two lines intersect.

#     Parameters
#     ----------
#     l1 : [point, point] | `compas.geometry.Line`
#         A line.
#     l2 : [point, point] | `compas.geometry.Line`
#         A line.
#     tol : float, optional
#         A tolerance for intersection verification.

#     Returns
#     -------
#     bool
#         True if the lines intersect in one point.
#         False if the lines are skew, parallel or lie on top of each other.

#     """
#     a, b = l1
#     c, d = l2

#     e1 = normalize_vector(subtract_vectors(b, a))
#     e2 = normalize_vector(subtract_vectors(d, c))

#     # check for parallel lines
#     if abs(dot_vectors(e1, e2)) > 1.0 - tol:
#         return False

#     # check for intersection
#     if abs(dot_vectors(cross_vectors(e1, e2), subtract_vectors(c, a))) < tol:
#         return True
#     return False


# def is_intersection_segment_segment(s1, s2, tol=None):
#     """Verifies if two segments intersect.

#     Parameters
#     ----------
#     s1 : [point, point] | `compas.geometry.Line`
#         A line segment.
#     s2 : [point, point] | `compas.geometry.Line`
#         A line segment.
#     tol : float, optional
#         A tolerance for intersection verification.

#     Returns
#     -------
#     bool
#         True if the segments intersect in one point.
#         False if the segments are skew, parallel or lie on top of each other.

#     """
#     raise NotImplementedError


# def is_intersection_line_triangle(line, triangle, tol=None):
#     """Verifies if a line (ray) intersects with a triangle.

#     Parameters
#     ----------
#     line : [point, point] | `compas.geometry.Line`
#         A line.
#     triangle : [point, point, point]
#         A triangle.
#     tol : float, optional
#         A tolerance for intersection verification.

#     Returns
#     -------
#     bool
#         True if the line (ray) intersects with the triangle.
#         False otherwise.

#     Notes
#     -----
#     Based on the Moeller Trumbore intersection algorithm.
#     The line is treated as continues, directed ray and not as line segment with a start and end point

#     Examples
#     --------
#     >>>

#     """
#     a, b, c = triangle
#     # direction vector and base point of line
#     v1 = subtract_vectors(line[1], line[0])
#     p1 = line[0]
#     # Find vectors for two edges sharing triangle vertex 1
#     e1 = subtract_vectors(b, a)
#     e2 = subtract_vectors(c, a)
#     # Begin calculating determinant - also used to calculate u parameter
#     p = cross_vectors(v1, e2)
#     # if determinant is near zero, ray lies in plane of triangle
#     det = dot_vectors(e1, p)

#     # NOT CULLING
#     if det > -tol and det < tol:
#         return False

#     inv_det = 1.0 / det
#     # calculate distance from V1 to ray origin
#     t = subtract_vectors(p1, a)
#     # Calculate u parameter and make_blocks bound
#     u = dot_vectors(t, p) * inv_det

#     # The intersection lies outside of the triangle
#     if u < 0.0 or u > 1.0:
#         return False

#     # Prepare to make_blocks v parameter
#     q = cross_vectors(t, e1)
#     # Calculate V parameter and make_blocks bound
#     v = dot_vectors(v1, q) * inv_det

#     # The intersection lies outside of the triangle
#     if v < 0.0 or u + v > 1.0:
#         return False

#     t = dot_vectors(e2, q) * inv_det

#     if t > tol:
#         return True
#     # No hit
#     return False


# def is_intersection_line_plane(line, plane, tol=None):
#     """Determine if a line (ray) intersects with a plane.

#     Parameters
#     ----------
#     line : [point, point] | `compas.geometry.Line`
#         A line.
#     plane : [point, vector]
#         A plane.
#     tol : float, optional
#         A tolerance for intersection verification.

#     Returns
#     -------
#     bool
#         True if the line intersects with the plane.
#         False otherwise.

#     """
#     pt1 = line[0]
#     pt2 = line[1]
#     p_norm = plane[1]

#     v1 = subtract_vectors(pt2, pt1)
#     dot = dot_vectors(p_norm, v1)

#     if fabs(dot) > tol:
#         return True
#     return False


# def is_intersection_segment_plane(segment, plane, tol=None):
#     """Determine if a line segment intersects with a plane.

#     Parameters
#     ----------
#     segment : [point, point] | `compas.geometry.Line`
#         A line segment.
#     plane : [point, vector]
#         A plane.
#     tol : float, optional
#         A tolerance for intersection verification.

#     Returns
#     -------
#     bool
#         True if the segment intersects with the plane.
#         False otherwise.

#     """
#     pt1 = segment[0]
#     pt2 = segment[1]
#     p_cent = plane[0]
#     p_norm = plane[1]

#     v1 = subtract_vectors(pt2, pt1)
#     dot = dot_vectors(p_norm, v1)

#     if fabs(dot) > tol:
#         v2 = subtract_vectors(pt1, p_cent)
#         fac = -dot_vectors(p_norm, v2) / dot
#         if fac > 0.0 and fac < 1.0:
#             return True
#         return False
#     else:
#         return False


# def is_intersection_plane_plane(plane1, plane2, tol=None):
#     """Verifies if two planes intersect.

#     Parameters
#     ----------
#     plane1 : [point, vector]
#         A plane.
#     plane2 : [point, vector]
#         A plane.
#     tol : float, optional
#         A tolerance for intersection verification.

#     Returns
#     -------
#     bool
#         True if plane1 intersects with plane2.
#         False otherwise.

#     """
#     # check for parallelity of planes
#     if abs(dot_vectors(plane1[1], plane2[1])) > 1 - tol:
#         return False
#     return True
