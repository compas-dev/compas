import pytest
import math
import json

from compas.geometry import Frame
from compas.geometry import Geometry
from compas.geometry import Point
from compas.geometry import Polyline
from compas.geometry import Curve
from compas.tolerance import TOL


@pytest.mark.parametrize(
    "points",
    [
        [],
        [[0, 0, 0]],
        [[0, 0, 0], [1, 0, 0]],
        [[0, 0, 0], [1, 0, 0], [2, 0, 0]],
    ],
)
def test_polyline_create(points):
    Polyline(points)


def test_polyline_is_primitive_geometry():
    assert issubclass(Polyline, Geometry)
    assert not issubclass(Polyline, Curve)
    assert Polyline.__module__ == "compas.geometry.polyline"


def test_polyline_create_with_frame():
    with pytest.raises(TypeError):
        Polyline([], frame=Frame.worldXY())


# =============================================================================
# Data
# =============================================================================


def test_polyline_data():
    curve = Polyline([[0, 0, 0], [1, 0, 0]])
    other = Polyline.__from_data__(json.loads(json.dumps(curve.__data__)))

    assert curve.points == other.points


# =============================================================================
# Constructors
# =============================================================================

# =============================================================================
# Properties and Geometry
# =============================================================================


@pytest.mark.parametrize(
    "points",
    [
        [],
        [[0, 0, 0]],
        [[0, 0, 0], [1, 0, 0]],
        [[0, 0, 0], [1, 0, 0], [2, 0, 0]],
    ],
)
def test_polyline_properties(points):
    curve = Polyline(points)

    if len(points) == 0:
        with pytest.raises(IndexError):
            assert curve.start == curve.points[0]
            assert curve.end == curve.points[-1]

            assert curve.start == curve.lines[0][0]
            assert curve.end == curve.lines[-1][1]

            assert curve.start == curve.lines[0].start
            assert curve.end == curve.lines[-1].end

    elif len(points) == 1:
        assert curve.start == curve.points[0]
        assert curve.end == curve.points[-1]

        with pytest.raises(IndexError):
            assert curve.start == curve.lines[0][0]
            assert curve.end == curve.lines[-1][1]

            assert curve.start == curve.lines[0].start
            assert curve.end == curve.lines[-1].end

    else:
        assert curve.start == curve.points[0]
        assert curve.end == curve.points[-1]

        assert curve.start == curve.lines[0][0]
        assert curve.end == curve.lines[-1][1]

        assert curve.start == curve.lines[0].start
        assert curve.end == curve.lines[-1].end


def test_polyline_lines_reflect_direct_point_mutations():
    polyline = Polyline([[0, 0, 0], [1, 0, 0]])
    original_lines = polyline.lines

    polyline.points.append(Point(2, 0, 0))

    assert len(polyline.lines) == 2
    assert polyline.lines[-1].end == [2, 0, 0]
    assert polyline.lines is not original_lines


def test_polyline_mutations_and_queries_reject_2d_coordinates():
    polyline = Polyline([[0, 0, 0], [1, 0, 0]])

    with pytest.raises(IndexError):
        polyline.append([2, 0])

    with pytest.raises(IndexError):
        polyline.insert(1, [0.5, 0])

    with pytest.raises(IndexError):
        polyline.parameter_at([0.5, 0])

    with pytest.raises(IndexError):
        polyline.tangent_at_point([0.5, 0])


# =============================================================================
# Accessors
# =============================================================================


@pytest.mark.parametrize(
    "points",
    [
        [],
        [[0, 0, 0]],
        [[0, 0, 0], [1, 0, 0]],
        [[0, 0, 0], [1, 0, 0], [2, 0, 0]],
    ],
)
def test_polyline_accessors(points):
    curve = Polyline(points)

    for i in range(len(points)):
        assert curve[i] == curve.points[i]


# =============================================================================
# Comparison
# =============================================================================

# =============================================================================
# Other Methods
# =============================================================================


@pytest.mark.parametrize(
    "coords,expected",
    [
        (
            [[0.0, 0.0, 0.0], [100.0, 0.0, 0.0]],
            [
                [0.0, 0.0, 0.0],
                [20.0, 0.0, 0.0],
                [40.0, 0.0, 0.0],
                [60.0, 0.0, 0.0],
                [80.0, 0.0, 0.0],
                [100.0, 0.0, 0.0],
            ],
        ),
        (
            [[0.0, 0.0, 0.0], [100.0, 0.0, 0.0], [300.0, 0.0, 0.0]],
            [
                [0.0, 0.0, 0.0],
                [60.0, 0.0, 0.0],
                [120.0, 0.0, 0.0],
                [180.0, 0.0, 0.0],
                [240.0, 0.0, 0.0],
                [300.0, 0.0, 0.0],
            ],
        ),
        (
            [
                [0.0, 0.0, 0.0],
                [200.0, 0.0, 0.0],
                [200.0, 200.0, 0.0],
                [0.0, 200.0, 0.0],
                [0.0, 0.0, 0.0],
            ],
            [
                [0.0, 0.0, 0.0],
                [160.0, 0.0, 0.0],
                [200.0, 120.0, 0.0],
                [120.0, 200.0, 0.0],
                [0.0, 160.0, 0.0],
                [0.0, 0.0, 0.0],
            ],
        ),
    ],
)
def test_polyline_divide(coords, expected):
    assert expected == Polyline(coords).divide(5)


@pytest.mark.parametrize(
    "coords,expected",
    [
        ([[0.0, 0.0, 0.0], [100.0, 0.0, 0.0]], [[0.0, 0.0, 0.0], [100.0, 0.0, 0.0]]),
        (
            [[0.0, 0.0, 0.0], [100.0, 0.0, 0.0], [300.0, 0.0, 0.0]],
            [[0, 0, 0], [100, 0, 0], [200, 0, 0], [300, 0, 0]],
        ),
        (
            [
                [0.0, 0.0, 0.0],
                [200.0, 0.0, 0.0],
                [200.0, 200.0, 0.0],
                [0.0, 200.0, 0.0],
                [0.0, 0.0, 0.0],
            ],
            [
                [0, 0, 0],
                [100, 0, 0],
                [200, 0, 0],
                [200, 100, 0],
                [200, 200, 0],
                [100.0, 200, 0],
                [0, 200, 0],
                [0, 100.0, 0],
                [0, 0, 0],
            ],
        ),
    ],
)
def test_polyline_divide_length(coords, expected):
    assert expected == Polyline(coords).divide_by_length(100)


@pytest.mark.parametrize(
    "coords,expected",
    [
        ([[0.0, 0.0, 0.0], [100.0, 0.0, 0.0]], [[0.0, 0.0, 0.0], [80.0, 0.0, 0.0]]),
    ],
)
def test_polyline_divide_length_strict1(coords, expected):
    assert expected == Polyline(coords).divide_by_length(80)


@pytest.mark.parametrize(
    "coords,expected",
    [
        (
            [[0.0, 0.0, 0.0], [100.0, 0.0, 0.0]],
            [[0.0, 0.0, 0.0], [80.0, 0.0, 0.0], [100.0, 0.0, 0.0]],
        ),
    ],
)
def test_polyline_divide_length_strict2(coords, expected):
    assert expected == Polyline(coords).divide_by_length(80, False)


@pytest.mark.parametrize(
    "coords,input,expected",
    [
        (
            [
                [0.0, 0.0, 0.0],
                [1.0, 0.0, 0.0],
                [1.0, 1.0, 0.0],
                [0.0, 1.0, 0.0],
                [0.0, 0.0, 0.0],
            ],
            math.pi / 2,
            [
                Polyline([[0.0, 0.0, 0.0], [1, 0.0, 0.0]]),
                Polyline([[1, 0.0, 0.0], [1, 1, 0.0]]),
                Polyline([[1, 1, 0.0], [0.0, 1, 0.0]]),
                Polyline([[0.0, 1, 0.0], [0.0, 0.0, 0.0]]),
            ],
        ),
    ],
)
def test_polyline_split_at_corners(coords, input, expected):
    assert expected == Polyline(coords).split_at_corners(input)


@pytest.mark.parametrize(
    "input,expected",
    [
        (
            math.radians(160),
            [],
        ),
        (math.radians(100), [(1, 0, 0)]),
        (math.radians(90), [(0, 0, 0), (1, 0, 0)]),
        (math.radians(75), [(0, 0, 0), (1, 0, 0), (0, 1, 0)]),
        (math.radians(44), [(0, 0, 0), (1, 0, 0), (1.86602540378444, 0.5, 0), (0, 1, 0)]),
    ],
)
def test_polyline_divide_at_corners(input, expected):
    polyline = Polyline(([0, 0, 0], [1, 0, 0], [1.86602540378444, 0.5, 0], [0, 1, 0], [0, 0, 0]))
    assert expected == polyline.divide_at_corners(input)


@pytest.mark.parametrize(
    "coords,segments_number,expected",
    [
        (
            [[0.0, 0.0, 0.0], [100.0, 0.0, 0.0]],
            5,
            [
                ([0.0, 0.0, 0.0], [20.0, 0.0, 0.0]),
                ([20.0, 0.0, 0.0], [40.0, 0.0, 0.0]),
                ([40.0, 0.0, 0.0], [60.0, 0.0, 0.0]),
                ([60.0, 0.0, 0.0], [80.0, 0.0, 0.0]),
                ([80.0, 0.0, 0.0], [100.0, 0.0, 0.0]),
            ],
        ),
        (
            [[0.0, 0.0, 0.0], [100.0, 0.0, 0.0], [300.0, 0.0, 0.0]],
            5,
            [
                ([0.0, 0.0, 0.0], [60.0, 0.0, 0.0]),
                ([60.0, 0.0, 0.0], [100.0, 0.0, 0.0], [120.0, 0.0, 0.0]),
                ([120.0, 0.0, 0.0], [180.0, 0.0, 0.0]),
                ([180.0, 0.0, 0.0], [240.0, 0.0, 0.0]),
                ([240.0, 0.0, 0.0], [300.0, 0.0, 0.0]),
            ],
        ),
        (
            [
                [0.0, 0.0, 0.0],
                [200.0, 0.0, 0.0],
                [200.0, 200.0, 0.0],
                [0.0, 200.0, 0.0],
                [0.0, 0.0, 0.0],
            ],
            5,
            [
                ([0.0, 0.0, 0.0], [160.0, 0.0, 0.0]),
                ([160.0, 0.0, 0.0], [200.0, 0.0, 0.0], [200.0, 120.0, 0.0]),
                ([200.0, 120.0, 0.0], [200.0, 200.0, 0.0], [120.0, 200.0, 0.0]),
                ([120.0, 200.0, 0.0], [0.0, 200.0, 0.0], [0.0, 160.0, 0.0]),
                ([0.0, 160.0, 0.0], [0.0, 0.0, 0.0]),
            ],
        ),
        ([[0.0, 0.0, 0.0], [100.0, 0.0, 0.0]], 1, [([0.0, 0.0, 0.0], [100.0, 0.0, 0.0])]),
        ([[0.0, 0.0, 0.0], [100.0, 0.0, 0.0]], 0, "error"),
    ],
)
def test_polyline_split(coords, segments_number, expected):
    if segments_number > 0:
        assert expected == Polyline(coords).split(segments_number)
    else:
        with pytest.raises(ValueError):
            Polyline(coords).split(segments_number)


@pytest.mark.parametrize(
    "coords,length,expected",
    [
        (
            [[0.0, 0.0, 0.0], [100.0, 0.0, 0.0]],
            70,
            [
                ([0.0, 0.0, 0.0], [70.0, 0.0, 0.0]),
                ([70.0, 0.0, 0.0], [100.0, 0.0, 0.0]),
            ],
        ),
        (
            [[0.0, 0.0, 0.0], [100.0, 0.0, 0.0], [300.0, 0.0, 0.0]],
            70,
            [
                ([0.0, 0.0, 0.0], [70.0, 0.0, 0.0]),
                ([70.0, 0.0, 0.0], [100.0, 0.0, 0.0], [140.0, 0.0, 0.0]),
                ([140.0, 0.0, 0.0], [210.0, 0.0, 0.0]),
                ([210.0, 0.0, 0.0], [280.0, 0.0, 0.0]),
                ([280.0, 0.0, 0.0], [300.0, 0.0, 0.0]),
            ],
        ),
        (
            [
                [0.0, 0.0, 0.0],
                [100.0, 0.0, 0.0],
                [100.0, 100.0, 0.0],
                [0.0, 100.0, 0.0],
                [0.0, 0.0, 0.0],
            ],
            70,
            [
                ([0.0, 0.0, 0.0], [70.0, 0.0, 0.0]),
                ([70.0, 0.0, 0.0], [100.0, 0.0, 0.0], [100.0, 40.0, 0.0]),
                ([100.0, 40.0, 0.0], [100.0, 100.0, 0.0], [90.0, 100.0, 0.0]),
                (
                    [90.0, 100.0, 0.0],
                    [20.0, 100.0, 0.0],
                ),
                ([20.0, 100.0, 0.0], [0.0, 100.0, 0.0], [0.0, 50.0, 0.0]),
                ([0.0, 50.0, 0.0], [0.0, 0.0, 0.0]),
            ],
        ),
        (
            [[0.0, 0.0, 0.0], [60.0, 0.0, 0.0]],
            70,
            "error",
        ),
        (
            [[0.0, 0.0, 0.0], [60.0, 0.0, 0.0]],
            0,
            "error",
        ),
    ],
)
def test_polyline_split_by_length_strict1(coords, length, expected):
    polyline = Polyline(coords)
    if length > 0 and length < polyline.length:
        assert expected == polyline.split_by_length(length, strict=False)
    else:
        with pytest.raises(ValueError):
            polyline.split_by_length(length, strict=False)


def test_polyline_splitting_preserves_subclass():
    class CustomPolyline(Polyline):
        pass

    polyline = CustomPolyline([[0, 0, 0], [1, 0, 0], [1, 1, 0]])

    assert all(isinstance(part, CustomPolyline) for part in polyline.split(2))
    assert all(isinstance(part, CustomPolyline) for part in polyline.split_by_length(1))
    assert all(isinstance(part, CustomPolyline) for part in polyline.split_at_corners(math.pi / 2))


@pytest.mark.parametrize(
    "coords,expected",
    [
        (
            [[0.0, 0.0, 0.0], [100.0, 0.0, 0.0]],
            [
                ([0.0, 0.0, 0.0], [70.0, 0.0, 0.0]),
            ],
        ),
        (
            [[0.0, 0.0, 0.0], [100.0, 0.0, 0.0], [300.0, 0.0, 0.0]],
            [
                ([0.0, 0.0, 0.0], [70.0, 0.0, 0.0]),
                ([70.0, 0.0, 0.0], [100.0, 0.0, 0.0], [140.0, 0.0, 0.0]),
                ([140.0, 0.0, 0.0], [210.0, 0.0, 0.0]),
                ([210.0, 0.0, 0.0], [280.0, 0.0, 0.0]),
            ],
        ),
        (
            [
                [0.0, 0.0, 0.0],
                [100.0, 0.0, 0.0],
                [100.0, 100.0, 0.0],
                [0.0, 100.0, 0.0],
                [0.0, 0.0, 0.0],
            ],
            [
                ([0.0, 0.0, 0.0], [70.0, 0.0, 0.0]),
                ([70.0, 0.0, 0.0], [100.0, 0.0, 0.0], [100.0, 40.0, 0.0]),
                ([100.0, 40.0, 0.0], [100.0, 100.0, 0.0], [90.0, 100.0, 0.0]),
                (
                    [90.0, 100.0, 0.0],
                    [20.0, 100.0, 0.0],
                ),
                ([20.0, 100.0, 0.0], [0.0, 100.0, 0.0], [0.0, 50.0, 0.0]),
            ],
        ),
    ],
)
def test_polyline_split_by_length_strict2(coords, expected):
    assert expected == Polyline(coords).split_by_length(70, strict=True)


@pytest.mark.parametrize(
    "coords,input,expected",
    [
        ([[0.0, 0.0, 0.0], [100.0, 0.0, 0.0]], [50, 0, 0], [1.0, 0.0, 0.0]),
        (
            [[0.0, 0.0, 0.0], [50.0, 0.0, 0.0], [100.0, 100.0, 0.0]],
            [50, 0, 0],
            [1.0, 0.0, 0.0],
        ),
    ],
)
def test_polyline_tangent_at_point(coords, input, expected):
    assert expected == Polyline(coords).tangent_at_point(input)


def test_polyline_tangent_at_point_on_colinear_segments():
    polyline = Polyline([[0, 0, 0], [1, 0, 0], [1, 1, 0], [3, 1, 0], [3, 0, 0], [2, 0, 0]])

    assert polyline.tangent_at_point([2.5, 0, 0]) == [-1.0, 0.0, 0.0]


def test_polyline_tangent_at_point_beyond_end():
    with pytest.raises(ValueError):
        Polyline([[0, 0, 0], [1, 0, 0]]).tangent_at_point([2, 0, 0])


@pytest.mark.parametrize("t", [0.0, 0.25, 1.0])
def test_polyline_tangent_at_is_unitized(t):
    polyline = Polyline([[0.0, 0.0, 0.0], [2.0, 0.0, 0.0], [2.0, 3.0, 0.0]])

    tangent = polyline.tangent_at(t)

    assert tangent is not None
    assert TOL.is_close(tangent.length, 1.0)


@pytest.mark.parametrize("points", [[], [[0.0, 0.0, 0.0]], [[0.0, 0.0, 0.0], [0.0, 0.0, 0.0]]])
def test_zero_length_polyline_has_no_parameterization(points):
    polyline = Polyline(points)

    with pytest.raises(ValueError, match="zero-length"):
        polyline.point_at(0.5)
    with pytest.raises(ValueError, match="zero-length"):
        polyline.parameter_at([0.0, 0.0, 0.0])
    with pytest.raises(ValueError, match="zero-length"):
        polyline.tangent_at(0.5)
    with pytest.raises(ValueError, match="zero-length"):
        polyline.tangent_at_point([0.0, 0.0, 0.0])


def test_polyline_endpoint_tangents_skip_zero_length_segments():
    polyline = Polyline([[0.0, 0.0, 0.0], [0.0, 0.0, 0.0], [2.0, 0.0, 0.0], [2.0, 0.0, 0.0]])

    assert polyline.tangent_at(0.0) == [1.0, 0.0, 0.0]
    assert polyline.tangent_at(1.0) == [1.0, 0.0, 0.0]


@pytest.mark.parametrize("num_segments", [0, -1])
def test_polyline_divide_requires_positive_segment_count(num_segments):
    polyline = Polyline([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0]])

    with pytest.raises(ValueError, match="greater than or equal to 1"):
        polyline.divide(num_segments)


@pytest.mark.parametrize("length", [0.0, -1.0])
def test_polyline_divide_by_length_requires_positive_length(length):
    polyline = Polyline([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0]])

    with pytest.raises(ValueError, match="greater than zero"):
        polyline.divide_by_length(length)


def test_polyline_divide_by_length_rejects_length_greater_than_polyline():
    polyline = Polyline([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0]])

    with pytest.raises(ValueError, match="smaller than input length"):
        polyline.divide_by_length(2.0)


@pytest.mark.parametrize("input,expected", [((0, 0, 0), 0.0), ((1, 0, 0), 0.5), ((1, 1, 0), 1.0), ((2, 0, 0), None)])
def test_polyline_parameter_at(input, expected):
    polyline = Polyline(((0, 0, 0), (1, 0, 0), (1, 1, 0)))
    if expected is not None:
        assert expected == polyline.parameter_at(input)
    else:
        with pytest.raises(Exception):
            polyline.parameter_at(input)


def test_polyline_parameter_at_on_colinear_segments():
    polyline = Polyline([[0, 0, 0], [1, 0, 0], [1, 1, 0], [3, 1, 0], [3, 0, 0], [5, 0, 0]])

    assert TOL.is_close(polyline.parameter_at([4, 0, 0]), 6 / 7)


def test_polyline_parameter_at_after_repeated_point():
    polyline = Polyline([[0, 0, 0], [0, 0, 0], [1, 0, 0]])

    assert TOL.is_close(polyline.parameter_at([0.5, 0, 0]), 0.5)


def test_polyline_parameter_at_just_outside_start():
    polyline = Polyline([[0, 0, 0], [1, 0, 0], [1, 1, 0]])

    assert TOL.is_zero(polyline.parameter_at([-0.9 * TOL.absolute, 0, 0]))


@pytest.mark.parametrize(
    "coords,input,expected,length",
    [
        ([[0, 0, 0], [1, 0, 0], [2, 0, 0], [2, 2, 0]], 1.5, [[0, 0, 0], [1, 0, 0], [2, 0, 0], [2, 3.5, 0]], 5.5),
        ([[0, 0, 0], [1, 0, 0], [2, 0, 0], [2, 2, 0]], -2.5, [[0, 0, 0], [1, 0, 0], [2, 0, 0], [2, -0.5, 0]], 2.5),
        ([[0, 0, 0], [1, 0, 0], [2, 0, 0], [2, 2, 0]], (2, 2), [[-2, 0, 0], [1, 0, 0], [2, 0, 0], [2, 4, 0]], 8),
        ([[0, 0, 0], [1, 0, 0], [2, 0, 0], [2, 2, 0]], (2, 0), [[-2, 0, 0], [1, 0, 0], [2, 0, 0], [2, 2, 0]], 6),
    ],
)
def test_polyline_extend(coords, input, expected, length):
    polyline = Polyline(coords).extended(input)
    assert expected == polyline and length == polyline.length


@pytest.mark.parametrize(
    "coords,input,expected,length",
    [
        ([[0, 0, 0], [1, 0, 0], [2, 0, 0], [2, 2, 0]], 0.5, [[0, 0, 0], [1, 0, 0], [2, 0, 0], [2, 1.5, 0]], 3.5),
        ([[0, 0, 0], [1, 0, 0], [2, 0, 0], [2, 2, 0]], 2, [[0, 0, 0], [1, 0, 0], [2, 0, 0]], 2),
        ([[0, 0, 0], [1, 0, 0], [2, 0, 0], [2, 2, 0]], (0.5, 2.5), [[0.5, 0, 0], [1, 0, 0], [1.5, 0, 0]], 1),
        ([[0, 0, 0], [1, 0, 0], [2, 0, 0], [2, 2, 0]], (1, 2), [[1, 0, 0], [2, 0, 0]], 1),
    ],
)
def test_polyline_shortened(coords, input, expected, length):
    polyline = Polyline(coords).shortened(input)
    assert expected == polyline and length == polyline.length


def test_polyline_copying_mutations_preserve_subclass_and_original():
    class CustomPolyline(Polyline):
        pass

    polyline = CustomPolyline([[0, 0, 0], [1, 0, 0], [2, 0, 0]])
    extended = polyline.extended(1)
    shortened = polyline.shortened(1)

    assert isinstance(extended, CustomPolyline)
    assert isinstance(shortened, CustomPolyline)
    assert extended == [[0, 0, 0], [1, 0, 0], [3, 0, 0]]
    assert shortened == [[0, 0, 0], [1, 0, 0]]
    assert polyline == [[0, 0, 0], [1, 0, 0], [2, 0, 0]]
