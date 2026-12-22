from collections.abc import Sequence
from math import degrees
from os import PathLike
from typing import TYPE_CHECKING
from typing import Any
from typing import Literal
from typing import Union
from typing import cast

from typing_extensions import Self

from compas.data import Data
from compas.geometry import Geometry
from compas.plugins import PluginNotInstalledError
from compas.tolerance import TOL

if TYPE_CHECKING:
    from compas.datastructures import Mesh
    from compas.geometry import Box
    from compas.geometry import BrepEdge
    from compas.geometry import BrepFace
    from compas.geometry import BrepLoop
    from compas.geometry import BrepTrim
    from compas.geometry import BrepVertex
    from compas.geometry import Cone
    from compas.geometry import Curve
    from compas.geometry import Cylinder
    from compas.geometry import Frame
    from compas.geometry import Line
    from compas.geometry import Plane
    from compas.geometry import Point
    from compas.geometry import Polygon
    from compas.geometry import Polyline
    from compas.geometry import Sphere
    from compas.geometry import Surface
    from compas.geometry import Tessellation
    from compas.geometry import Torus
    from compas.geometry import Transformation
    from compas.geometry import Vector

from .interchange import BrepInterchangeData
from .interchange import _brep_json_options
from .interchange import _read_interchange_data
from .interchange import _resolve_writer_backend
from .interchange import _write_interchange_data
from .operations import brep_aabb
from .operations import brep_area
from .operations import brep_cap_planar_holes
from .operations import brep_centroid
from .operations import brep_contains
from .operations import brep_contours
from .operations import brep_copy
from .operations import brep_cull_unused_edges
from .operations import brep_cull_unused_faces
from .operations import brep_cull_unused_loops
from .operations import brep_cull_unused_vertices
from .operations import brep_distance
from .operations import brep_edges
from .operations import brep_faces
from .operations import brep_fillet
from .operations import brep_fix
from .operations import brep_flip
from .operations import brep_frame
from .operations import brep_heal
from .operations import brep_is_closed
from .operations import brep_is_compound
from .operations import brep_is_compoundsolid
from .operations import brep_is_convex
from .operations import brep_is_infinite
from .operations import brep_is_manifold
from .operations import brep_is_orientable
from .operations import brep_is_shell
from .operations import brep_is_solid
from .operations import brep_is_surface
from .operations import brep_is_valid
from .operations import brep_loops
from .operations import brep_make_solid
from .operations import brep_obb
from .operations import brep_orientation
from .operations import brep_overlap
from .operations import brep_sew
from .operations import brep_shells
from .operations import brep_slice
from .operations import brep_solids
from .operations import brep_split
from .operations import brep_to_iges
from .operations import brep_to_step
from .operations import brep_to_stl
from .operations import brep_to_tessellation
from .operations import brep_transform
from .operations import brep_trimmed
from .operations import brep_trims
from .operations import brep_type
from .operations import brep_vertices
from .operations import brep_volume
from .operations import from_boolean_difference
from .operations import from_boolean_intersection
from .operations import from_boolean_union
from .operations import from_box
from .operations import from_brepfaces
from .operations import from_breps
from .operations import from_cone
from .operations import from_curves
from .operations import from_cylinder
from .operations import from_extrusion
from .operations import from_iges
from .operations import from_loft
from .operations import from_mesh
from .operations import from_native
from .operations import from_pipe
from .operations import from_plane
from .operations import from_planes
from .operations import from_polygon
from .operations import from_polygons
from .operations import from_sphere
from .operations import from_step
from .operations import from_sweep
from .operations import from_torus


class BrepType:
    """Topological type of a Brep shape."""

    COMPOUND = 0
    COMPSOLID = 1
    SOLID = 2
    SHELL = 3
    FACE = 4
    WIRE = 5
    EDGE = 6
    VERTEX = 7
    SHAPE = 8


class BrepOrientation:
    """Topological orientation of a Brep shape."""

    FORWARD = 0
    REVERSED = 1
    INTERNAL = 2
    EXTERNAL = 3


class Brep(Geometry):
    """Backend-neutral boundary representation.

    A Brep instance owns a backend-native payload while its geometric operations
    are implemented by registered plugins. Backends extend this class at the
    operation level; they do not replace it with a backend-specific subclass.

    Parameters
    ----------
    native_brep
        The backend-native boundary representation, if available.
    name
        The optional object name.
    units
        The length units already used by the native coordinates, if known.

    Notes
    -----
    Query properties are implemented independently by the active backend. A
    backend raises :class:`NotImplementedError` for a property whose documented
    meaning it cannot provide; it does not substitute a false or empty value.

    """

    # ==========================================================================
    # Data
    # ==========================================================================

    @property
    def __dtype__(self) -> str:
        return "compas.geometry/Brep"

    @property
    def __data__(self) -> dict[str, Any]:
        """The shared BRep data in declared model units.

        A writer is selected from native geometry ownership. A JSON context
        supplying both a backend and units explicitly selects the writer.

        """
        backend, declared_units = _brep_json_options.get()
        units = self._interchange_units(declared_units)
        if units is None:
            raise ValueError("Declare model units with Brep.units or brep_json_context(units=...).")
        writer = backend if declared_units is not None and backend is not None else _resolve_writer_backend(self.native_brep)
        if writer is None:
            raise PluginNotInstalledError("No BRep interchange writer claims the native payload.")
        return dict(_write_interchange_data(self.native_brep, backend=writer, units=units))

    @classmethod
    def __from_data__(cls, data: dict[str, Any]) -> Self:
        """Reconstruct shared BRep data using the reader selected in the JSON context."""
        backend, _ = _brep_json_options.get()
        if backend is None:
            raise ValueError("Select a BRep JSON reader with brep_json_context(backend=...).")
        return cls.from_interchange_data(cast(BrepInterchangeData, data), backend=backend)

    # ==========================================================================
    # Dunder methods
    # ==========================================================================

    def __init__(self, native_brep: Any = None, name: Union[str, None] = None, *, units: Union[str, None] = None) -> None:
        super().__init__(name=name)
        self._native_brep = native_brep
        self.units = units

    def __str__(self) -> str:
        lines = [
            "Brep",
            "-----",
            "Vertices: {}".format(len(self.vertices)),
            "Edges: {}".format(len(self.edges)),
            "Loops: {}".format(len(self.loops)),
            "Faces: {}".format(len(self.faces)),
            "Frame: {}".format(self.frame),
            "Area: {}".format(self.area),
            "Volume: {}".format(self.volume),
        ]
        return "\n".join(lines)

    def __sub__(self, other: "Brep") -> "Brep":
        """Compute the boolean difference with another Brep.

        Parameters
        ----------
        other
            The Brep to subtract.

        Returns
        -------
        Brep
            The difference.

        """
        return type(self).from_boolean_difference(self, other)

    def __and__(self, other: "Brep") -> "Brep":
        """Compute the boolean intersection with another Brep.

        Parameters
        ----------
        other
            The Brep to intersect with.

        Returns
        -------
        Brep
            The intersection.

        """
        return type(self).from_boolean_intersection(self, other)

    def __add__(self, other: "Brep") -> "Brep":
        """Compute the boolean union with another Brep.

        Parameters
        ----------
        other
            The Brep to combine with.

        Returns
        -------
        Brep
            The union.

        """
        return type(self).from_boolean_union(self, other)

    # ==============================================================================
    # Properties
    # ==============================================================================

    @property
    def native_brep(self) -> Any:
        """The backend-specific Brep object."""
        return self._native_brep

    @property
    def units(self) -> Union[str, None]:
        """The length units of the native coordinates, or `None` when unknown.

        Setting units declares the coordinates' meaning and leaves their
        numerical values unchanged.

        """
        return getattr(self, "_units", None)

    @units.setter
    def units(self, value: Union[str, None]) -> None:
        if value is not None and (not isinstance(value, str) or not value):
            raise ValueError("BRep units must be a nonempty string or None.")
        self._units = value

    @property
    def orientation(self) -> Literal[0, 1, 2, 3]:
        """The orientation as a `BrepOrientation` value."""
        return brep_orientation(self)

    @property
    def type(self) -> Literal[0, 1, 2, 3, 4, 5, 6, 7, 8]:
        """The topological type as a `BrepType` value."""
        return brep_type(self)

    @property
    def is_valid(self) -> bool:
        """Whether the Brep is valid according to the backend."""
        return brep_is_valid(self)

    @property
    def is_orientable(self) -> bool:
        """Whether the Brep is orientable."""
        return brep_is_orientable(self)

    @property
    def is_closed(self) -> bool:
        """Whether the Brep has no naked boundaries."""
        return brep_is_closed(self)

    @property
    def is_infinite(self) -> bool:
        """Whether the Brep represents an unbounded shape."""
        return brep_is_infinite(self)

    @property
    def is_convex(self) -> bool:
        """Whether the Brep is convex."""
        return brep_is_convex(self)

    @property
    def is_manifold(self) -> bool:
        """Whether the Brep is manifold."""
        return brep_is_manifold(self)

    @property
    def is_surface(self) -> bool:
        """Whether the Brep represents a single surface."""
        return brep_is_surface(self)

    @property
    def is_compound(self) -> bool:
        """Whether the Brep is a compound."""
        return brep_is_compound(self)

    @property
    def is_compoundsolid(self) -> bool:
        """Whether the Brep is a compound solid."""
        return brep_is_compoundsolid(self)

    @property
    def is_shell(self) -> bool:
        """Whether the Brep is a shell."""
        return brep_is_shell(self)

    @property
    def is_solid(self) -> bool:
        """Whether the Brep is a solid."""
        return brep_is_solid(self)

    # ==============================================================================
    # Geometric Components
    # ==============================================================================

    @property
    def points(self) -> list["Point"]:
        """The unique geometric points of the Brep vertices."""
        return [vertex.point for vertex in self.vertices]

    @property
    def curves(self) -> list["Union[Curve, Line]"]:
        """The edge curves."""
        return [edge.curve for edge in self.edges]

    @property
    def surfaces(self) -> list["Union[Surface, Plane, Cylinder, Cone, Sphere, Torus]"]:
        """The face surfaces."""
        return [face.surface for face in self.faces]

    # ==============================================================================
    # Topological Components
    # ==============================================================================

    @property
    def vertices(self) -> list["BrepVertex"]:
        """The topological vertices."""
        return brep_vertices(self)

    @property
    def edges(self) -> list["BrepEdge"]:
        """The topological edges."""
        return brep_edges(self)

    @property
    def trims(self) -> list["BrepTrim"]:
        """The parametric trims."""
        return brep_trims(self)

    @property
    def loops(self) -> list["BrepLoop"]:
        """The boundary loops."""
        return brep_loops(self)

    @property
    def faces(self) -> list["BrepFace"]:
        """The topological faces."""
        return brep_faces(self)

    @property
    def shells(self) -> list["Brep"]:
        """The shells contained in the Brep."""
        return brep_shells(self)

    @property
    def solids(self) -> list["Brep"]:
        """The solids contained in the Brep."""
        return brep_solids(self)

    # ==============================================================================
    # Geometric Properties
    # ==============================================================================

    @property
    def frame(self) -> "Frame":
        """The local coordinate frame of the Brep."""
        return brep_frame(self)

    @property
    def area(self) -> float:
        """The total surface area."""
        return brep_area(self)

    @property
    def volume(self) -> float:
        """The enclosed volume."""
        return brep_volume(self)

    @property
    def centroid(self) -> "Point":
        """The volume centroid."""
        return brep_centroid(self)

    @property
    def aabb(self) -> "Box":
        """The axis-aligned bounding box of the Brep."""
        return brep_aabb(self)

    @property
    def obb(self) -> "Box":
        """The oriented bounding box of the Brep."""
        return brep_obb(self)

    # ==============================================================================
    # Constructors
    # ==============================================================================

    @classmethod
    def from_box(cls, box: "Box") -> "Brep":
        """Construct a Brep from a COMPAS box.

        Parameters
        ----------
        box
            The box.

        Returns
        -------
        Brep
            The constructed Brep.

        """
        return from_box(box)

    @classmethod
    def from_brepfaces(cls, faces: Sequence["BrepFace"]) -> "Brep":
        """Make a Brep from a list of Brep faces forming an open or closed shell.

        Parameters
        ----------
        faces
            The faces forming the shell.

        Returns
        -------
        Brep
            The constructed Brep.

        """
        return from_brepfaces(faces)

    @classmethod
    def from_breps(cls, breps: Sequence["Brep"], *args: Any, **kwargs: Any) -> "Brep":
        """Construct one compound Brep from a list of other Breps.

        Parameters
        ----------
        breps
            The Breps to combine.

        Returns
        -------
        Brep
            The compound Brep.

        """
        return from_breps(breps, *args, **kwargs)

    @classmethod
    def from_cone(cls, cone: "Cone", *args: Any, **kwargs: Any) -> "Brep":
        """Construct a Brep from a COMPAS cone.

        Parameters
        ----------
        cone
            The cone.

        Returns
        -------
        Brep
            The constructed Brep.

        """
        return from_cone(cone, *args, **kwargs)

    @classmethod
    def from_curves(cls, curves: Sequence["Curve"]) -> "Brep":
        """Construct a Brep from a set of closed, planar curves.

        Parameters
        ----------
        curves
            The closed planar curves.

        Returns
        -------
        Brep
            The constructed Brep.

        """
        return from_curves(curves)

    @classmethod
    def from_cylinder(cls, cylinder: "Cylinder") -> "Brep":
        """Construct a Brep from a COMPAS cylinder.

        Parameters
        ----------
        cylinder
            The cylinder.

        Returns
        -------
        Brep
            The constructed Brep.

        """
        return from_cylinder(cylinder)

    @classmethod
    def from_extrusion(cls, curve: "Union[Curve, Polyline]", vector: "Vector", cap_ends: bool = True) -> "Brep":
        """Construct a Brep by extruding a profile along a vector.

        Parameters
        ----------
        curve
            The curve or polyline to extrude. Convert an analytic arc with
            `NurbsCurve.from_arc()` for backends that require a NURBS profile.
        vector
            The direction and distance of the extrusion.
        cap_ends
            If `True`, cap a closed planar profile when possible. Use
            `False` for an open profile or an uncapped shell.

        Returns
        -------
        Brep
            The constructed Brep.

        Examples
        --------
        Extrude a circular arc to make an open shell.

        >>> from math import pi
        >>> from compas.geometry import Arc, Brep, NurbsCurve, Vector
        >>> profile = NurbsCurve.from_arc(Arc(1.0, 0.0, pi / 2))  # doctest: +SKIP
        >>> shell = Brep.from_extrusion(profile, Vector(0, 0, 2), cap_ends=False)  # doctest: +SKIP

        """
        return from_extrusion(curve, vector, cap_ends)

    @classmethod
    def from_iges(cls, filename: Union[str, PathLike[str]]) -> "Brep":
        """Construct a Brep from the data contained in an IGES file.

        Parameters
        ----------
        filename
            The path to the IGES file.

        Returns
        -------
        Brep
            The constructed Brep.

        """
        return from_iges(filename)

    @classmethod
    def from_interchange_data(cls, data: BrepInterchangeData, *, backend: str) -> Self:
        """Reconstruct a BRep from plain COMPAS interchange JSON data.

        Parameters
        ----------
        data
            Decoded version 1 interchange data, including model units.
        backend
            The reader codec's key, such as `"occ"` or `"rhino"`.

        Returns
        -------
        Brep
            A BRep wrapping the selected codec's native result.

        Raises
        ------
        ValueError
            If the data does not satisfy the interchange contract.
        PluginNotInstalledError
            If the selected reader codec is unavailable.
        NotImplementedError
            If the reader cannot represent the requested geometry.
        BrepInvalidError
            If native reconstruction fails its validity checks.

        See Also
        --------
        [`Brep.to_interchange_data`][compas.geometry.Brep.to_interchange_data]

        """
        brep = cls(native_brep=_read_interchange_data(data, backend=backend))
        brep.units = data["units"]
        return brep

    @classmethod
    def from_loft(cls, curves: Sequence["Curve"]) -> "Brep":
        """Construct a Brep by lofting a set of curves.

        Parameters
        ----------
        curves
            The section curves.

        Returns
        -------
        Brep
            The constructed Brep.

        """
        return from_loft(curves)

    @classmethod
    def from_mesh(cls, mesh: "Mesh") -> "Brep":
        """Construct a Brep from a COMPAS mesh.

        Parameters
        ----------
        mesh
            The mesh.

        Returns
        -------
        Brep
            The constructed Brep.

        """
        return from_mesh(mesh)

    @classmethod
    def from_native(cls, native_brep: Any) -> "Brep":
        """Creates a Brep from an instance of a native backend Brep type.

        Parameters
        ----------
        native_brep
            An instance of a native type from a supported Brep backend.

        Returns
        -------
        Brep
            The constructed Brep.

        """
        return from_native(native_brep)

    @classmethod
    def from_pipe(cls, path: "Curve", radius: float, *args: Any, **kwargs: Any) -> "Brep":
        """Construct a Brep by extruding a circle curve along the path curve.

        Parameters
        ----------
        path
            The path curve along which to construct the pipe.
        radius
            The radius of the pipe.
        *args
            Additional positional arguments passed to the backend.
        **kwargs
            Additional keyword arguments passed to the backend.

        Returns
        -------
        Brep
            The constructed Brep.

        """
        return from_pipe(path, radius, *args, **kwargs)

    @classmethod
    def from_plane(
        cls,
        plane: "Plane",
        domain_u: tuple[float, float] = (-1, +1),
        domain_v: tuple[float, float] = (-1, +1),
    ) -> "Brep":
        """Construct a Brep from one plane and its u and v domains.

        Parameters
        ----------
        plane
            A plane.
        domain_u
            The surface domain in the u direction.
        domain_v
            The surface domain in the v direction.

        Returns
        -------
        Brep
            The constructed Brep.

        """
        return from_plane(plane, domain_u=domain_u, domain_v=domain_v)

    @classmethod
    def from_planes(cls, planes: Sequence["Plane"]) -> "Brep":
        """Construct a Brep from a set of planes.

        Parameters
        ----------
        planes
            A list of planes.

        Returns
        -------
        Brep
            The constructed Brep.

        """
        return from_planes(planes)

    @classmethod
    def from_polygon(cls, polygon: "Polygon", holes: Sequence["Polygon"] = ()) -> "Brep":
        """Construct a Brep with one planar face from a polygon, with optional holes.

        Parameters
        ----------
        polygon
            The outer boundary of the face.
        holes
            The inner boundaries of the face. They lie in the plane of `polygon`
            and inside it, and do not intersect each other.

        Returns
        -------
        Brep
            A Brep with one planar face.

        See Also
        --------
        [`Brep.from_polygons`][compas.geometry.Brep.from_polygons]

        """
        return from_polygon(polygon, holes)

    @classmethod
    def from_polygons(cls, polygons: Sequence["Polygon"], *args: Any, **kwargs: Any) -> "Brep":
        """Construct a Brep from a set of polygons.

        Parameters
        ----------
        polygons
            The polygons.

        Returns
        -------
        Brep
            The constructed Brep.

        """
        return from_polygons(polygons, *args, **kwargs)

    @classmethod
    def from_sphere(cls, sphere: "Sphere") -> "Brep":
        """Construct a Brep from a COMPAS sphere.

        Parameters
        ----------
        sphere
            The sphere.

        Returns
        -------
        Brep
            The constructed Brep.

        """
        return from_sphere(sphere)

    @classmethod
    def from_step(cls, filename: Union[str, PathLike[str]]) -> "Brep":
        """Construct a Brep from the data contained in a STEP file.

        Parameters
        ----------
        filename
            The path to the STEP file.

        Returns
        -------
        Brep
            The constructed Brep.

        """
        return from_step(filename)

    @classmethod
    def from_sweep(
        cls,
        profile: "Union[BrepEdge, BrepFace]",
        path: "BrepLoop",
        *args: Any,
        **kwargs: Any,
    ) -> "Brep":
        """Construct a Brep by sweeping a profile along a path.

        Parameters
        ----------
        profile
            The profile to sweep.
        path
            The path to sweep along.

        Returns
        -------
        Brep
            The constructed Brep.

        """
        return from_sweep(profile, path, *args, **kwargs)

    @classmethod
    def from_torus(cls, torus: "Torus") -> "Brep":
        """Construct a Brep from a COMPAS torus.

        Parameters
        ----------
        torus
            The torus.

        Returns
        -------
        Brep
            The constructed Brep.

        """
        return from_torus(torus)

    # ==============================================================================
    # Boolean Constructors
    # ==============================================================================

    @classmethod
    def from_boolean_difference(cls, brep_a: "Union[Brep, list[Brep]]", brep_b: "Union[Brep, list[Brep]]") -> "Brep":
        """Construct a Brep from the boolean difference of two other Breps.

        Parameters
        ----------
        brep_a
            The Brep from which to subtract.
        brep_b
            The Brep to subtract.

        Returns
        -------
        Brep
            The resulting Brep.

        """
        return from_boolean_difference(brep_a, brep_b)

    @classmethod
    def from_boolean_intersection(cls, brep_a: "Union[Brep, list[Brep]]", brep_b: "Union[Brep, list[Brep]]") -> "Brep":
        """Construct a Brep from the boolean intersection of two other Breps.

        Parameters
        ----------
        brep_a
            The first Brep.
        brep_b
            The second Brep.

        Returns
        -------
        Brep
            The resulting Brep.

        """
        return from_boolean_intersection(brep_a, brep_b)

    @classmethod
    def from_boolean_union(cls, brep_a: "Union[Brep, list[Brep]]", brep_b: "Union[Brep, list[Brep]]") -> "Brep":
        """Construct a Brep from the boolean union of two other Breps.

        Parameters
        ----------
        brep_a
            The first Brep.
        brep_b
            The second Brep.

        Returns
        -------
        Brep
            The resulting Brep.

        """
        return from_boolean_union(brep_a, brep_b)

    # ==============================================================================
    # Conversions
    # ==============================================================================

    def to_iges(self, filepath: Union[str, PathLike[str]]) -> bool:
        """Write the Brep shape to an IGES file.

        Parameters
        ----------
        filepath
            Location of the file.

        Returns
        -------
        bool
            `True` if writing succeeded.

        """
        return brep_to_iges(self, filepath)

    def to_interchange_data(self, *, backend: str, units: str) -> BrepInterchangeData:
        """Export a BRep to plain COMPAS interchange JSON data.

        Parameters
        ----------
        backend
            The writer codec's key, such as `"occ"` or `"rhino"`.
        units
            The model unit already used by the native coordinates, such as `"mm"`.

        Returns
        -------
        BrepInterchangeData
            Version 1 data suitable for `json.dumps`.

        Raises
        ------
        ValueError
        If the requested units are empty, conflict with the BRep's declared
        units, or the codec returns invalid data.
        PluginNotInstalledError
            If the selected writer codec is unavailable.
        TypeError
            If the native object belongs to an incompatible backend.
        NotImplementedError
            If the writer lacks a capability required by the native object or units.

        See Also
        --------
        [`Brep.from_interchange_data`][compas.geometry.Brep.from_interchange_data]

        """
        self._interchange_units(units)
        return _write_interchange_data(self.native_brep, backend=backend, units=units)

    def to_polygons(self) -> list["Polygon"]:
        """Convert the faces of this Brep shape to polygons.

        Returns
        -------
        list[Polygon]
            One polygon per Brep face.

        """
        return [face.to_polygon() for face in self.faces]

    def to_step(self, filepath: Union[str, PathLike[str]]) -> None:
        """Write the Brep shape to a STEP file.

        Parameters
        ----------
        filepath
            Location of the file.

        """
        brep_to_step(self, filepath)

    def to_stl(self, filepath: Union[str, PathLike[str]]) -> bool:
        """Write the Brep shape to an STL file.

        Parameters
        ----------
        filepath
            Location of the file.

        Returns
        -------
        bool
            `True` if writing succeeded.

        """
        return brep_to_stl(self, filepath)

    def to_tessellation(
        self,
        *,
        linear_deflection: Union[float, None] = None,
        angular_deflection: Union[float, None] = None,
    ) -> "Tessellation":
        """Create a triangle tessellation of the trimmed shape.

        Parameters
        ----------
        linear_deflection
            The positive linear deflection in model units. If `None`, use
            `TOL.lineardeflection`.
        angular_deflection
            The positive angular deflection in degrees, no greater than 180.
            If `None`, use the degree equivalent of `TOL.angulardeflection`.

        Returns
        -------
        Tessellation
            The ephemeral triangle representation.

        """
        linear = TOL.lineardeflection if linear_deflection is None else linear_deflection
        angular = degrees(TOL.angulardeflection) if angular_deflection is None else angular_deflection
        return brep_to_tessellation(
            self,
            linear_deflection=linear,
            angular_deflection=angular,
        )

    # ==============================================================================
    # Relationships
    # ==============================================================================

    def vertex_neighbors(self, vertex: "BrepVertex") -> list["BrepVertex"]:
        """Identify the neighbouring vertices of a given vertex.

        Parameters
        ----------
        vertex
            The vertex.

        Returns
        -------
        list[BrepVertex]
            The neighboring vertices.

        """
        neighbors = []
        for edge in self.vertex_edges(vertex):
            neighbor = edge.last_vertex if edge.first_vertex is vertex else edge.first_vertex
            if neighbor not in neighbors:
                neighbors.append(neighbor)
        return neighbors

    def vertex_edges(self, vertex: "BrepVertex") -> list["BrepEdge"]:
        """Identify the edges connected to a given vertex.

        Parameters
        ----------
        vertex
            The vertex.

        Returns
        -------
        list[BrepEdge]
            The connected edges.

        """
        return [edge for edge in self.edges if vertex is edge.first_vertex or vertex is edge.last_vertex]

    def vertex_faces(self, vertex: "BrepVertex") -> list["BrepFace"]:
        """Identify the faces connected to a vertex.

        Parameters
        ----------
        vertex
            The vertex.

        Returns
        -------
        list[BrepFace]
            The connected faces.

        """
        return [face for face in self.faces if vertex in face.vertices]

    # ==============================================================================
    # Methods
    # ==============================================================================

    def copy(self, cls: "Union[type[Data], None]" = None, copy_guid: bool = False) -> Self:
        """Make an independent copy of the Brep.

        Parameters
        ----------
        cls
            The type of Brep to return. Defaults to the type of this Brep.
        copy_guid
            If `True`, preserve the identifier of this Brep.

        Returns
        -------
        Self
            An independent copy of this Brep.

        """
        if cls is not None and not issubclass(cls, Brep):
            raise TypeError("The copy class should be a Brep subclass.")

        target_cls = cast(type[Self], cls or type(self))
        copied = brep_copy(self)
        result = target_cls(native_brep=copied.native_brep)
        result.units = self.units
        if self._name is not None:
            result._name = self.name
        if copy_guid:
            result._guid = self.guid
        return result

    def contains(self, object: "Union[Point, Curve, Surface]") -> bool:
        """Check if the Brep contains a given geometric primitive.

        Parameters
        ----------
        object
            The object to check for containment.

        Returns
        -------
        bool
            True if the object is contained in the Brep, False otherwise.

        """
        return brep_contains(self, object)

    def trim(self, plane: "Union[Plane, Frame]") -> None:
        """Trim this Brep using the given trimming plane.

        Parameters
        ----------
        plane
            Defines the trimming plane.

        """
        self._replace_from(brep_trimmed(self, plane))

    def trimmed(self, plane: "Union[Plane, Frame]") -> "Brep":
        """Returns a trimmed copy of this Brep using the given trimming plane.

        Parameters
        ----------
        plane
            Defines the trimming plane.

        Returns
        -------
        Brep
            The trimmed copy.

        """
        return brep_trimmed(self, plane)

    def make_solid(self) -> None:
        """Convert the current shape to a solid if it is a shell."""
        self._replace_from(brep_make_solid(self))

    def sew(self) -> None:
        """Sew together the individual parts of the shape."""
        self._replace_from(brep_sew(self))

    def fix(self) -> None:
        """Fix the shell."""
        self._replace_from(brep_fix(self))

    def heal(self) -> None:
        """Heal the shape."""
        self._replace_from(brep_heal(self))

    def cull_unused_vertices(self) -> None:
        """Remove all unused vertices."""
        self._replace_from(brep_cull_unused_vertices(self))

    def cull_unused_edges(self) -> None:
        """Remove all unused edges."""
        self._replace_from(brep_cull_unused_edges(self))

    def cull_unused_loops(self) -> None:
        """Remove all unused loops."""
        self._replace_from(brep_cull_unused_loops(self))

    def cull_unused_faces(self) -> None:
        """Remove all unused faces."""
        self._replace_from(brep_cull_unused_faces(self))

    def contours(self, planes: Sequence["Plane"]) -> list[list["Polyline"]]:
        """Generate contour lines by slicing the Brep shape with a series of planes.

        Parameters
        ----------
        planes
            The slicing planes.

        Returns
        -------
        list[list[Polyline]]
            A list of polylines per plane.

        """
        return brep_contours(self, planes)

    def edge_faces(self, edge: "BrepEdge") -> list["BrepFace"]:
        """Identify the faces connected to a given edge.

        Parameters
        ----------
        edge
            The edge.

        Returns
        -------
        list[BrepFace]
            The connected faces.

        """
        return [face for face in self.faces if edge in face.edges]

    def edge_loops(self, edge: "BrepEdge") -> list["BrepLoop"]:
        """Identify the parent loops of a given edge.

        Parameters
        ----------
        edge
            The edge.

        Returns
        -------
        list[BrepLoop]
            The parent loops.

        """
        return [loop for loop in self.loops if edge in loop.edges]

    def fillet(self, radius: float, exclude: Union[Sequence["BrepEdge"], None] = None) -> None:
        """Fillet the edges of the Brep.

        Parameters
        ----------
        radius
            The radius of the fillet.
        exclude
            Edges to exclude. If `None`, all edges are filleted.

        Raises
        ------
        BrepFilletError
            If the fillet operation fails.

        """
        self._replace_from(brep_fillet(self, radius, exclude=exclude))

    def filleted(self, radius: float, exclude: Union[Sequence["BrepEdge"], None] = None) -> "Brep":
        """Construct a filleted copy of the Brep.

        Parameters
        ----------
        radius
            The radius of the fillet.
        exclude
            Edges to exclude. If `None`, all edges are filleted.

        Raises
        ------
        BrepFilletError
            If the fillet operation fails.

        Returns
        -------
        Brep
            The filleted copy.

        """
        return brep_fillet(self, radius, exclude=exclude)

    def flip(self) -> None:
        """Flip the orientation of all faces of the Brep."""
        self._replace_from(brep_flip(self))

    def slice(self, plane: "Union[Plane, Frame]") -> "Union[Brep, None]":
        """Slice through the Brep with a plane.

        Parameters
        ----------
        plane
            Defines the slicing plane.

        Returns
        -------
        Brep | None
            A Brep containing the section edges, or `None` if there is no intersection.

        """
        return brep_slice(self, plane)

    def split(self, cutter: "Brep") -> list["Brep"]:
        """Split the Brep with another Brep.

        Parameters
        ----------
        cutter
            Another Brep to use as a cutter.

        Returns
        -------
        list[Brep]
            The resulting Brep pieces.

        """
        return brep_split(self, cutter)

    def distance_to_brep(self, other: "Brep") -> float:
        """Compute the minimum distance between this Brep and another.

        Parameters
        ----------
        other
            The other Brep.

        Returns
        -------
        float
            The minimum distance between the two Breps, or zero if they touch or intersect.

        """
        return brep_distance(self, other)

    def overlap(
        self,
        other: "Brep",
        linear_deflection: Union[float, None] = None,
        angular_deflection: Union[float, None] = None,
        tolerance: float = 0.0,
        relative: bool = False,
    ) -> tuple[list["BrepFace"], list["BrepFace"]]:
        """Compute the overlap between this Brep and another.

        Parameters
        ----------
        other
            The other Brep.
        linear_deflection
            Maximum linear deflection for proximity meshes.
        angular_deflection
            Maximum angular deflection for proximity meshes.
        tolerance
            Tolerance for overlap calculation.
        relative
            If `True`, compute face deflection relative to edge deflection.

        Returns
        -------
        tuple[list[BrepFace], list[BrepFace]]
            Corresponding overlapping faces from this Brep and the other Brep.

        """
        return brep_overlap(
            self,
            other,
            linear_deflection=linear_deflection,
            angular_deflection=angular_deflection,
            tolerance=tolerance,
            relative=relative,
        )

    def cap_planar_holes(self, tolerance: Union[float, None] = None) -> None:
        """Cap all planar holes in the Brep.

        Parameters
        ----------
        tolerance
            The precision to use for the operation. Defaults to `TOL.absolute`.

        Raises
        ------
        BrepError
            If the operation fails.

        """
        self._replace_from(brep_cap_planar_holes(self, tolerance=tolerance))

    # ==============================================================================
    # Transformations
    # ==============================================================================

    def transform(self, transformation: "Transformation") -> None:
        """Transform this Brep.

        Parameters
        ----------
        transformation
            The transformation applied to this Brep.

        See Also
        --------
        [`Geometry.transformed`][compas.geometry.Geometry.transformed]

        """
        brep_transform(self, transformation)

    # ==============================================================================
    # Private helpers
    # ==============================================================================

    def _interchange_units(self, declared: Union[str, None]) -> Union[str, None]:
        units = self.units
        if units is not None and declared is not None and units != declared:
            raise ValueError(f"BRep units {units!r} conflict with the declared units {declared!r}.")
        return units if declared is None else declared

    def _replace_from(self, other: "Brep") -> None:
        """Replace the backend payload with the payload of another Brep."""
        self._native_brep = other.native_brep
