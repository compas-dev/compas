import pytest

from compas.geometry import Arc
from compas.geometry import Box
from compas.geometry import Capsule
from compas.geometry import Circle
from compas.geometry import Cone
from compas.geometry import ConicalSurface
from compas.geometry import Cylinder
from compas.geometry import CylindricalSurface
from compas.geometry import Ellipse
from compas.geometry import Frame
from compas.geometry import Hyperbola
from compas.geometry import Parabola
from compas.geometry import PlanarSurface
from compas.geometry import Plane
from compas.geometry import Sphere
from compas.geometry import SphericalSurface
from compas.geometry import Torus
from compas.geometry import ToroidalSurface

FRAMED = [
    Box(1, 2, 3),
    Capsule(1, 2),
    Cone(1, 2),
    Cylinder(1, 2),
    Sphere(1),
    Torus(2, 0.5),
    Arc(1, 0.0, 1.0),
    Circle(1),
    Ellipse(2, 1),
    Hyperbola(2, 1),
    Parabola(1),
    ConicalSurface(1, 2),
    CylindricalSurface(1),
    PlanarSurface(1, 2),
    SphericalSurface(1),
    ToroidalSurface(2, 0.5),
]


@pytest.mark.parametrize("geometry", [Box(1), Circle(1), SphericalSurface(1)], ids=["shape", "curve", "surface"])
@pytest.mark.parametrize(
    "value",
    [([0, 0, 0], [1, 0, 0], [0, 1, 0]), Plane.worldXY()],
    ids=["coordinates", "plane"],
)
def test_frame_rejects_non_frames(geometry, value):
    with pytest.raises(TypeError, match="should be a Frame or None, not"):
        geometry.frame = value


@pytest.mark.parametrize("geometry", [Box(1), Circle(1), SphericalSurface(1)], ids=["shape", "curve", "surface"])
def test_frame_copies_assigned_frames(geometry):
    frame = Frame([1, 2, 3], [0, 1, 0], [-1, 0, 0])
    geometry.frame = frame
    assert geometry.frame == frame
    assert geometry.frame is not frame


@pytest.mark.parametrize("geometry", FRAMED, ids=lambda geometry: type(geometry).__name__)
def test_from_data_restores_an_independent_frame(geometry):
    geometry.frame = Frame([1, 2, 3], [0.6, 0.8, 0], [-0.8, 0.6, 0])
    data = geometry.__data__

    first = type(geometry).__from_data__(data)
    second = type(geometry).__from_data__(data)

    assert first.__data__ == data
    assert first.frame is not geometry.frame
    first.frame.point = [4, 5, 6]
    assert second.frame.point == [1, 2, 3]
    assert geometry.frame.point == [1, 2, 3]
