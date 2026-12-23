"""Legacy NumPy transformation import path. Each function warns when called."""

from .transformations_deprecated import dehomogenize_and_unflatten_frames_numpy
from .transformations_deprecated import dehomogenize_numpy
from .transformations_deprecated import homogenize_and_flatten_frames_numpy
from .transformations_deprecated import homogenize_numpy
from .transformations_deprecated import local_to_world_coordinates_numpy
from .transformations_deprecated import transform_frames_numpy
from .transformations_deprecated import transform_points_numpy
from .transformations_deprecated import transform_vectors_numpy
from .transformations_deprecated import world_to_local_coordinates_numpy

__all__ = [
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
