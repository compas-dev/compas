from math import cos
from math import pi
from math import sin
from typing import TYPE_CHECKING
from typing import Union

from typing_extensions import Self

from compas.geometry import Circle
from compas.geometry import Frame
from compas.geometry import Line
from compas.geometry import Plane
from compas.geometry import Point
from compas.geometry import Transformation
from compas.geometry import transform_points
from compas.geometry._typing import QuadDiagonal
from compas.typing import PointLike
from compas.typing import PointsLike

from .box import Box
from .shape import Shape

if TYPE_CHECKING:
    from compas.geometry import PolygonalSurface
    from compas.geometry import Tessellation


class Capsule(Shape):
    """A capsule is defined by a frame, radius, and height.

    The capsule is oriented along the z-axis of the frame.
    The base point (i.e. the centre of the base circle) is at the origin of the frame.
    Half of the capsule is above the local XY plane of the frame, the other half below.

    Parameters
    ----------
    radius
        The radius of the capsule.
    height
        The height of the capsule along the z-axis of the frame.
        Half of the capsule is above the XY plane of the frame, the other half below.
    frame
        The local coordinate system, or "frame", of the capsule.
        Default is `None`, in which case the world coordinate system is used.
    name
        The name of the shape.

    Examples
    --------
    >>> frame = Frame.worldXY()
    >>> capsule = Capsule(radius=0.3, height=1.0, frame=frame)
    >>> capsule = Capsule(radius=0.3, height=1.0)
    >>> capsule = Capsule(3.0, 1.0)

    """

    @property
    def __data__(self) -> dict:
        return {
            "radius": self.radius,
            "height": self.height,
            "frame": self.frame.__data__,
        }

    @classmethod
    def __from_data__(cls, data: dict) -> Self:
        capsule = cls(
            radius=data["radius"],
            height=data["height"],
        )
        # The decoded frame is new, so it is adopted instead of copied by the setter.
        capsule._frame = Frame.__from_data__(data["frame"])
        return capsule

    def __init__(self, radius: float, height: float, frame: Union[Frame, None] = None, name: Union[str, None] = None) -> None:
        super().__init__(frame=frame, name=name)
        self._radius: Union[float, None] = None
        self._height: Union[float, None] = None
        self.radius = radius
        self.height = height

    def __repr__(self) -> str:
        return "{0}(radius={1}, height={2}, frame={3!r})".format(
            type(self).__name__,
            self.radius,
            self.height,
            self.frame,
        )

    # ==========================================================================
    # Properties
    # ==========================================================================

    @property
    def radius(self) -> float:
        """The radius of the capsule."""
        if self._radius is None:
            raise ValueError("The radius of the capsule is not set.")
        return self._radius

    @radius.setter
    def radius(self, radius: float) -> None:
        if radius < 0:
            raise ValueError("The radius of the capsule should be greater than or equal to zero.")
        self._radius = float(radius)

    @property
    def height(self) -> float:
        """The length of the cylindrical section along the local z-axis."""
        if self._height is None:
            raise ValueError("The capsule has no height.")
        return self._height

    @height.setter
    def height(self, height: float) -> None:
        if height < 0:
            raise ValueError("The height of the capsule should be greater than or equal to zero.")
        self._height = float(height)

    @property
    def length(self) -> float:
        """The length of the cylindrical section."""
        return self.height

    @property
    def start(self) -> Point:
        """The center of the lower hemispherical cap."""
        return self.frame.point + self.frame.zaxis * (-0.5 * self.height)

    @property
    def end(self) -> Point:
        """The center of the upper hemispherical cap."""
        return self.frame.point + self.frame.zaxis * self.height / 2

    @property
    def axis(self) -> Line:
        """The axis between the centers of the hemispherical caps."""
        return Line(self.start, self.end)

    @property
    def circle(self) -> Circle:
        """The circle at the middle of the cylindrical section."""
        return Circle(self.radius, frame=self.frame)

    @property
    def aabb(self) -> Box:
        """The exact world-axis-aligned bounding box."""
        axis = self.frame.zaxis
        ex = 0.5 * self.height * abs(axis.x) + self.radius
        ey = 0.5 * self.height * abs(axis.y) + self.radius
        ez = 0.5 * self.height * abs(axis.z) + self.radius
        return Box(2.0 * ex, 2.0 * ey, 2.0 * ez, frame=Frame(self.frame.point, [1, 0, 0], [0, 1, 0]))

    @property
    def obb(self) -> Box:
        """The minimum-volume oriented bounding box.

        Raises
        ------
        NotImplementedError
            A continuous minimum-volume implementation is not available.
        """
        raise NotImplementedError("The continuous minimum-volume OBB of a capsule is not implemented.")

    @property
    def volume(self) -> float:
        """The volume of the capsule."""
        # cylinder plus 2 half spheres
        cylinder = self.radius**2 * pi * self.height
        caps = 4.0 / 3.0 * pi * self.radius**3
        return cylinder + caps

    @property
    def area(self) -> float:
        """The surface area of the capsule."""
        # cylinder minus caps plus 2 half spheres
        cylinder = self.radius * 2 * pi * self.height
        caps = 4 * pi * self.radius**2
        return cylinder + caps

    # ==========================================================================
    # Constructors
    # ==========================================================================

    @classmethod
    def from_line_and_radius(cls, line: Line, radius: float) -> Self:
        """Construct a capsule from a line and a radius.

        Parameters
        ----------
        line
            The line.
        radius
            The radius.

        Returns
        -------
        Self
            The constructed capsule.

        See Also
        --------
        [`Capsule.from_circle_and_height`][compas.geometry.Capsule.from_circle_and_height]

        Examples
        --------
        >>> line = Line([0, 0, 0], [0, 0, 1])
        >>> capsule = Capsule.from_line_and_radius(line, 0.3)

        """
        frame = Frame.from_plane(Plane(line.midpoint, line.direction))
        return cls(frame=frame, radius=radius, height=line.length)

    @classmethod
    def from_circle_and_height(cls, circle: Circle, height: float) -> Self:
        """Construct a capsule from a circle and a height.

        Parameters
        ----------
        circle
            The circle.
        height
            The height.

        Returns
        -------
        Self
            The constructed capsule.

        See Also
        --------
        [`Capsule.from_line_and_radius`][compas.geometry.Capsule.from_line_and_radius]

        Examples
        --------
        >>> circle = Circle(0.3)
        >>> capsule = Capsule.from_circle_and_height(circle, 1.0)

        """
        return cls(frame=circle.frame, radius=circle.radius, height=height)

    # =============================================================================
    # Discretisation
    # =============================================================================

    def _compute_local_vertices(self, resolution: tuple[int, ...]) -> list[PointLike]:
        """Compute the vertices of the discrete representation of the capsule.

        Returns
        -------
        list[list[float]]

        """
        u, v = resolution

        theta = pi / v
        phi = pi * 2 / u
        hpi = pi * 0.5
        halfheight = self.height / 2
        sidemult = -1
        capswitch = 0

        vertices = []
        for i in range(1, v + 1):
            for j in range(u):
                a = i + capswitch
                tx = self.radius * cos(a * theta - hpi) * cos(j * phi)
                ty = self.radius * cos(a * theta - hpi) * sin(j * phi)
                tz = self.radius * sin(a * theta - hpi) + sidemult * halfheight
                vertices.append([tx, ty, tz])
            # switch from lower pole cap to upper pole cap
            if i == v / 2 and sidemult == -1:
                capswitch = -1
                sidemult *= -1

        vertices.append([0, 0, halfheight + self.radius])
        vertices.append([0, 0, -halfheight - self.radius])

        return vertices

    def _compute_faces(self, resolution: tuple[int, ...]) -> list[list[int]]:
        """Compute the faces of the discrete representation of the capsule.

        Returns
        -------
        list[list[int]]

        """
        u, v = resolution

        faces = []

        # south pole triangle fan
        vertex_count = v * u + 2
        sp = vertex_count - 1
        for j in range(u):
            faces.append([sp, (j + 1) % u, j])

        for i in range(v - 1):
            for j in range(u):
                jj = (j + 1) % u
                a = i * u + j
                b = i * u + jj
                c = (i + 1) * u + jj
                d = (i + 1) * u + j
                faces.append([a, b, c, d])

        # north pole triangle fan
        np = vertex_count - 2
        for j in range(u):
            nc = vertex_count - 3 - j
            nn = vertex_count - 3 - (j + 1) % u
            faces.append([np, nn, nc])

        return faces

    # =============================================================================
    # Conversions
    # =============================================================================

    def to_polygonal_surface(self, *, nu: int = 64, nv: int = 64) -> "PolygonalSurface":
        """Convert the capsule to a polygonal boundary.

        Parameters
        ----------
        nu
            The circumferential cell count.
        nv
            The even longitudinal cell count.

        Returns
        -------
        PolygonalSurface
            The independent polygonal boundary.

        """
        nu = self._validate_resolution(nu, "nu", 3)
        nv = self._validate_resolution(nv, "nv", 4)
        if nv % 2:
            raise ValueError("nv should be even.")
        return self._to_polygonal_surface((nu, nv))

    def to_tessellation(self, *, nu: int = 64, nv: int = 64, quad_diagonal: Union[QuadDiagonal, None] = None) -> "Tessellation":
        """Triangulate the capsule's polygonal boundary.

        Parameters
        ----------
        nu
            The circumferential cell count.
        nv
            The even longitudinal cell count.
        quad_diagonal
            The quad split by local face indices (`"02"` or `"13"`).
            Use `"shortest"` or `None` for the shortest valid diagonal.

        Returns
        -------
        Tessellation
            The indexed triangle representation.

        """
        return self.to_polygonal_surface(nu=nu, nv=nv).triangulated(quad_diagonal=quad_diagonal)

    # =============================================================================
    # Transformations
    # =============================================================================

    def scale(self, x: float, y: Union[float, None] = None, z: Union[float, None] = None) -> None:
        """Scale the capsule.

        Parameters
        ----------
        x
            The uniform scaling factor.
        y
            An optional scaling factor that must equal `x`.
        z
            An optional scaling factor that must equal `x`.

        """
        if (y is not None and y != x) or (z is not None and z != x):
            raise ValueError("A capsule only supports uniform scaling.")
        self.radius *= x
        self.height *= x

    # =============================================================================
    # Methods
    # =============================================================================

    def contains_point(self, point: PointLike, tol: float = 1e-6) -> bool:
        """Verify if a point is inside the capsule.

        Parameters
        ----------
        point
            The point.
        tol
            The tolerance for the test.

        Returns
        -------
        bool
            True if the point is inside the capsule.
            False otherwise.

        See Also
        --------
        contains_points

        """
        T = Transformation.from_change_of_basis(Frame.worldXY(), self.frame)
        x, y, z = transform_points([point], T)[0]
        halfheight = 0.5 * self.height
        h = halfheight + tol

        if -h <= z <= +h:
            if x**2 + y**2 > (self.radius + tol) ** 2:
                return False

        if z > +h:
            if x**2 + y**2 + (z - halfheight) ** 2 > (self.radius + tol) ** 2:
                return False

        if z < -h:
            if x**2 + y**2 + (z + halfheight) ** 2 > (self.radius + tol) ** 2:
                return False

        return True

    def contains_points(self, points: PointsLike, tol: float = 1e-6) -> list[bool]:
        """Verify if a list of points is inside the capsule.

        Parameters
        ----------
        points
            The points.
        tol
            The tolerance for the test.

        Returns
        -------
        list of bool
            For each point, True if the point is inside the capsule.
            False otherwise.

        See Also
        --------
        contains_point

        """
        T = Transformation.from_change_of_basis(Frame.worldXY(), self.frame)
        points = transform_points(points, T)

        halfheight = 0.5 * self.height
        h = halfheight + tol
        r2 = (self.radius + tol) ** 2
        results = [False] * len(points)

        for i, (x, y, z) in enumerate(points):
            if -h <= z <= +h:
                if x**2 + y**2 > r2:
                    continue

            if z > +h:
                if x**2 + y**2 + (z - halfheight) ** 2 > r2:
                    continue

            if z < -h:
                if x**2 + y**2 + (z + halfheight) ** 2 > r2:
                    continue

            results[i] = True

        return results
