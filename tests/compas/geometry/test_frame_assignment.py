import pytest

from compas.geometry import Box
from compas.geometry import Circle
from compas.geometry import Frame
from compas.geometry import Plane
from compas.geometry import SphericalSurface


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
