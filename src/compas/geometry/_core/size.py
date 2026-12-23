from collections.abc import Sequence
from math import fabs
from operator import index

from compas.itertools import pairwise
from compas.linalg.vectors import cross_vectors
from compas.linalg.vectors import cross_vectors_xy
from compas.linalg.vectors import dot_vectors
from compas.linalg.vectors import length_vector
from compas.linalg.vectors import subtract_vectors
from compas.linalg.vectors import subtract_vectors_xy
from compas.typing import RealNumber
from compas.typing import RealSequences
from compas.typing import VerticesFaces

from .centroids import centroid_points
from .centroids import centroid_points_xy
from .normals import normal_triangle
from .normals import normal_triangle_xy


def area_triangle(triangle: RealSequences) -> float:
    """Compute the area of a triangle defined by three points.

    Parameters
    ----------
    triangle
        XYZ coordinates of the corners of the triangle.

    Returns
    -------
    float
        The area of the triangle.

    See Also
    --------
    [`area_triangle_xy`][compas.geometry.area_triangle_xy]
    [`area_polygon`][compas.geometry.area_polygon]
    [`area_polygon_xy`][compas.geometry.area_polygon_xy]

    """
    return 0.5 * length_vector(normal_triangle(triangle, False))


def area_triangle_xy(triangle: Sequence[Sequence[float]]) -> float:
    """Compute the area of a triangle defined by three points lying in the XY-plane.

    Parameters
    ----------
    triangle
        XY(Z) coordinates of the corners of the triangle.

    Returns
    -------
    float
        The area of the triangle.

    See Also
    --------
    [`area_triangle`][compas.geometry.area_triangle]
    [`area_polygon`][compas.geometry.area_polygon]
    [`area_polygon_xy`][compas.geometry.area_polygon_xy]

    """
    return 0.5 * length_vector(normal_triangle_xy(triangle, False))


def area_polygon(polygon: RealSequences) -> float:
    """Compute the area of a polygon.

    Parameters
    ----------
    polygon
        The XYZ coordinates of the vertices/corners of the polygon.
        The vertices are assumed to be in order.
        The polygon is assumed to be closed:
        the first and last vertex in the sequence should not be the same.

    Returns
    -------
    float
        The area of the polygon.

    See Also
    --------
    [`area_polygon_xy`][compas.geometry.area_polygon_xy]
    [`area_triangle`][compas.geometry.area_triangle]

    """
    o = centroid_points(polygon)
    a = polygon[-1]
    b = polygon[0]
    oa = subtract_vectors(a, o)
    ob = subtract_vectors(b, o)
    n0 = cross_vectors(oa, ob)
    area = 0.5 * length_vector(n0)
    for i in range(0, len(polygon) - 1):
        oa = ob
        b = polygon[i + 1]
        ob = subtract_vectors(b, o)
        n = cross_vectors(oa, ob)
        if dot_vectors(n, n0) > 0:
            area += 0.5 * length_vector(n)
        else:
            area -= 0.5 * length_vector(n)
    return abs(area)


def area_polygon_xy(polygon: Sequence[Sequence[float]]) -> float:
    """Compute the area of a polygon lying in the XY-plane.

    Parameters
    ----------
    polygon
        A sequence of XY(Z) coordinates of 2D or 3D points
        representing the locations of the corners of a polygon.
        The vertices are assumed to be in order. The polygon is assumed to be closed:
        the first and last vertex in the sequence should not be the same.

    Returns
    -------
    float
        The area of the polygon.

    See Also
    --------
    [`area_polygon`][compas.geometry.area_polygon]
    [`area_triangle_xy`][compas.geometry.area_triangle_xy]

    """
    o = centroid_points_xy(polygon)
    u = subtract_vectors_xy(polygon[-1], o)
    v = subtract_vectors_xy(polygon[0], o)
    a = 0.5 * cross_vectors_xy(u, v)[2]
    for i in range(0, len(polygon) - 1):
        u = v
        v = subtract_vectors_xy(polygon[i + 1], o)
        a += 0.5 * cross_vectors_xy(u, v)[2]
    return fabs(a)


def volume_polyhedron(polyhedron: VerticesFaces) -> RealNumber:
    r"""Compute the volume of a polyhedron represented by a closed mesh.

    Parameters
    ----------
    polyhedron
        The vertices and faces of the polyhedron.

    Returns
    -------
    float
        The volume of the polyhedron.

    Warnings
    --------
    The volume computed by this funtion is only correct if the polyhedron is convex,
    has planar faces, and is positively oriented (all face normals point outwards).

    Notes
    -----
    This implementation is based on the divergence theorem, the fact that the
    *area vector* is constant for each face, and the fact that the area of each
    face can be computed as half the length of the cross product of two adjacent
    edge vectors.[^volume-polyhedron-nurnberg]

    $$
        \begin{aligned}
            V  = \int_{P} 1
              &= \frac{1}{3} \int_{\partial P} \mathbf{x} \cdot \mathbf{n} \\
              &= \frac{1}{3} \sum_{i=0}^{N-1} \int{A_{i}} a_{i} \cdot n_{i} \\
              &= \frac{1}{6} \sum_{i=0}^{N-1} a_{i} \cdot \hat n_{i}
        \end{aligned}
    $$

    References
    ----------
    [^volume-polyhedron-nurnberg]: Nurnberg, R. [*Calculating the Area and Centroid of a Polygon in 2D*](http://wwwf.imperial.ac.uk/~rn/centroid.pdf).

    """
    xyz, faces = polyhedron

    V = 0
    for vertices in faces:
        indices = [index(vertex) for vertex in vertices]
        if len(indices) == 3:
            a = xyz[indices[0]]
            b = xyz[indices[1]]
            c = xyz[indices[2]]
            ab = subtract_vectors(b, a)
            ac = subtract_vectors(c, a)
            n = cross_vectors(ab, ac)
            V += dot_vectors(a, n)
        else:
            centroid = centroid_points([xyz[i] for i in indices])
            for u, v in pairwise(indices + indices[0:1]):
                a = centroid
                b = xyz[u]
                c = xyz[v]
                ab = subtract_vectors(b, a)
                ac = subtract_vectors(c, a)
                n = cross_vectors(ab, ac)
                V += dot_vectors(a, n)
    return V / 6.0
