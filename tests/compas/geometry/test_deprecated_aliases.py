import pytest  # pyright: ignore[reportMissingImports]

import compas.geometry
import compas.linalg

MOVED_TO_LINALG = [
    "dehomogenize_and_unflatten_frames_numpy",
    "dehomogenize_numpy",
    "homogenize_and_flatten_frames_numpy",
    "homogenize_numpy",
    "local_to_world_coordinates_numpy",
    "transform_frames_numpy",
    "transform_points_numpy",
    "transform_vectors_numpy",
    "world_to_local_coordinates_numpy",
]


@pytest.mark.parametrize("name", MOVED_TO_LINALG)
def test_numpy_transformations_keep_their_deprecated_geometry_alias(name):
    with pytest.deprecated_call(match=f"compas.geometry.{name} is deprecated"):
        assert getattr(compas.geometry, name) is getattr(compas.linalg, name)


def test_deprecated_alias_supports_from_import():
    with pytest.deprecated_call():
        from compas.geometry import transform_points_numpy  # noqa: F401


def test_unknown_geometry_attribute_still_raises():
    with pytest.raises(AttributeError, match="no_such_function"):
        compas.geometry.no_such_function  # noqa: B018
