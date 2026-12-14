"""Visualize COMPAS data through spatial objects and annotations.

Each supported item type is paired with one stable semantic scene-object type.
Text, arrow, and dimension items use the separate ordered annotation
collection. Visualization contexts register operations rather than replacement
classes.

"""

from ._scenenode import SceneNode
from .exceptions import SceneItemNotBoundError
from .exceptions import SceneObjectNotRegisteredError
from .exceptions import SceneStateError
from .exceptions import SceneOperationNotRegisteredError
from .sceneobject import SceneObject
from .sceneobject import SceneAttributeUpdate
from .sceneobject import SceneStateField
from .meshobject import MeshObject
from .graphobject import GraphObject
from .geometryobject import GeometryObject
from .boxobject import BoxObject
from .brepobject import BrepObject
from .shapeobject import ShapeObject
from .surfaceobject import SurfaceObject
from .frameobject import FrameObject
from .planeobject import PlaneObject
from .pointobject import PointObject
from .pointcloudobject import PointcloudObject
from .arcobject import ArcObject
from .circleobject import CircleObject
from .curveobject import CurveObject
from .ellipseobject import EllipseObject
from .hyperbolaobject import HyperbolaObject
from .parabolaobject import ParabolaObject
from .lineobject import LineObject
from .polygonobject import PolygonObject
from .planarregionobject import PlanarRegionObject
from .polyhedronobject import PolyhedronObject
from .polygonalsurfaceobject import PolygonalSurfaceObject
from .polylineobject import PolylineObject
from .vectorobject import VectorObject
from .volmeshobject import VolMeshObject
from .group import Group
from .annotationgroup import AnnotationGroup
from .annotations import ArrowAnnotation
from .annotations import ComponentAnchor
from .annotations import DistanceDimension
from .annotations import PointAnchor
from .annotations import TextAnnotation
from .sceneannotation import DimensionStyle
from .sceneannotation import DistanceDimensionLayout
from .sceneannotation import SceneAnnotation

from .context import register_scene_objects
from .context import register_scene_operations
from .context import get_sceneobject_cls
from .context import get_scene_operation
from .context import register_sceneobject_type
from .context import register_scene_operation
from .context import register_scene_context_detector
from .context import detect_current_context

from .scene import Scene
from ._migration import migrate_scene

from compas.plugins import plugin
from compas.geometry import Geometry
from compas.geometry import Box
from compas.geometry import Brep
from compas.geometry import Shape
from compas.geometry import Surface
from compas.geometry import Frame
from compas.geometry import Plane
from compas.geometry import Point
from compas.geometry import Pointcloud
from compas.geometry import Arc
from compas.geometry import Circle
from compas.geometry import Bezier
from compas.geometry import LineCurve
from compas.geometry import NurbsCurve
from compas.geometry import Ellipse
from compas.geometry import Hyperbola
from compas.geometry import Parabola
from compas.geometry import Line
from compas.geometry import Polygon
from compas.geometry import PlanarRegion
from compas.geometry import Polyhedron
from compas.geometry import PolygonalSurface
from compas.geometry import Polyline
from compas.geometry import Vector
from compas.datastructures import Mesh
from compas.datastructures import Graph
from compas.datastructures import VolMesh


@plugin(category="factories", pluggable_name="register_scene_objects")
def register_scene_objects_base() -> None:
    """Register stable core scene-object types."""
    register_sceneobject_type(Geometry, GeometryObject)
    register_sceneobject_type(Brep, BrepObject)
    register_sceneobject_type(Shape, ShapeObject)
    register_sceneobject_type(Box, BoxObject)
    register_sceneobject_type(Surface, SurfaceObject)
    register_sceneobject_type(Frame, FrameObject)
    register_sceneobject_type(Plane, PlaneObject)
    register_sceneobject_type(Point, PointObject)
    register_sceneobject_type(Pointcloud, PointcloudObject)
    register_sceneobject_type(Arc, ArcObject)
    register_sceneobject_type(Circle, CircleObject)
    register_sceneobject_type(Bezier, CurveObject)
    register_sceneobject_type(LineCurve, CurveObject)
    register_sceneobject_type(NurbsCurve, CurveObject)
    register_sceneobject_type(Ellipse, EllipseObject)
    register_sceneobject_type(Hyperbola, HyperbolaObject)
    register_sceneobject_type(Parabola, ParabolaObject)
    register_sceneobject_type(Line, LineObject)
    register_sceneobject_type(Polygon, PolygonObject)
    register_sceneobject_type(PlanarRegion, PlanarRegionObject)
    register_sceneobject_type(Polyhedron, PolyhedronObject)
    register_sceneobject_type(PolygonalSurface, PolygonalSurfaceObject)
    register_sceneobject_type(Polyline, PolylineObject)
    register_sceneobject_type(Vector, VectorObject)
    register_sceneobject_type(Mesh, MeshObject)
    register_sceneobject_type(Graph, GraphObject)
    register_sceneobject_type(VolMesh, VolMeshObject)


__all__ = [
    "SceneObjectNotRegisteredError",
    "SceneItemNotBoundError",
    "SceneStateError",
    "SceneOperationNotRegisteredError",
    "SceneNode",
    "SceneObject",
    "SceneAttributeUpdate",
    "SceneStateField",
    "MeshObject",
    "GraphObject",
    "GeometryObject",
    "BoxObject",
    "BrepObject",
    "ShapeObject",
    "SurfaceObject",
    "FrameObject",
    "PlaneObject",
    "PointObject",
    "PointcloudObject",
    "ArcObject",
    "CircleObject",
    "CurveObject",
    "EllipseObject",
    "HyperbolaObject",
    "ParabolaObject",
    "LineObject",
    "PolygonObject",
    "PlanarRegionObject",
    "PolyhedronObject",
    "PolygonalSurfaceObject",
    "PolylineObject",
    "VectorObject",
    "VolMeshObject",
    "Group",
    "PointAnchor",
    "ComponentAnchor",
    "TextAnnotation",
    "AnnotationGroup",
    "ArrowAnnotation",
    "DistanceDimension",
    "DistanceDimensionLayout",
    "DimensionStyle",
    "SceneAnnotation",
    "register_scene_objects",
    "register_scene_operations",
    "get_sceneobject_cls",
    "get_scene_operation",
    "register_sceneobject_type",
    "register_scene_operation",
    "register_scene_context_detector",
    "detect_current_context",
    "Scene",
    "migrate_scene",
]
