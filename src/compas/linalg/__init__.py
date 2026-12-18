"""Linear algebra utilities for vectors, matrices, and quaternions."""

# The imports below intentionally define the public package-level API.
from .vectors import add_vectors
from .vectors import add_vectors_xy
from .matrices import adjacency_matrix
from .vectors import argmax
from .vectors import argmin
from .matrices4x4 import axis_and_angle_from_matrix
from .quaternions import axis_angle_from_quaternion
from .matrices4x4 import axis_angle_vector_from_matrix
from .matrices4x4 import basis_vectors_from_matrix
from .matrices import chofactor
from .matrices4x4 import compose_matrix
from .matrices import connectivity_matrix
from .vectors import cross_vectors
from .vectors import cross_vectors_xy
from .matrices4x4 import decompose_matrix
from .matrices import degree_matrix
from .transformations import dehomogenize
from .vectors import dehomogenize_vectors
from .vectors import divide_vectors
from .vectors import divide_vectors_xy
from .matrices import dof
from .vectors import dot_vectors
from .vectors import dot_vectors_xy
from .matrices import equilibrium_matrix
from .matrices4x4 import euler_angles_from_matrix
from .quaternions import euler_angles_from_quaternion
from .matrices import face_matrix
from .transformations import homogenize
from .vectors import homogenize_vectors
from .matrices import identity_matrix
from .matrices import is_matrix_square
from .matrices import laplacian_matrix
from .vectors import length_vector
from .vectors import length_vector_sqrd
from .vectors import length_vector_sqrd_xy
from .vectors import length_vector_xy
from .transformations import local_to_world_coordinates
from .matrices import lufactorized
from .matrices import mass_matrix
from .matrices import matrix_determinant
from .matrices4x4 import matrix_from_axis_and_angle
from .matrices4x4 import matrix_from_axis_angle_vector
from .matrices4x4 import matrix_from_basis_vectors
from .matrices4x4 import matrix_from_change_of_basis
from .matrices4x4 import matrix_from_euler_angles
from .matrices4x4 import matrix_from_frame
from .matrices4x4 import matrix_from_frame_to_frame
from .matrices4x4 import matrix_from_orthogonal_projection
from .matrices4x4 import matrix_from_parallel_projection
from .matrices4x4 import matrix_from_perspective_entries
from .matrices4x4 import matrix_from_perspective_projection
from .matrices4x4 import matrix_from_quaternion
from .matrices4x4 import matrix_from_scale_factors
from .matrices4x4 import matrix_from_shear
from .matrices4x4 import matrix_from_shear_entries
from .matrices4x4 import matrix_from_translation
from .matrices import matrix_inverse
from .matrices import matrix_minor
from .matrices import multiply_matrices
from .matrices import multiply_matrix_vector
from .vectors import multiply_vectors
from .vectors import multiply_vectors_xy
from .matrices import nonpivots
from .vectors import norm_vector
from .vectors import norm_vectors
from .vectors import normalize_vector
from .vectors import normalize_vector_xy
from .vectors import normalize_vectors
from .vectors import normalize_vectors_xy
from .matrices import normalizerow
from .matrices import normrow
from .matrices import nullspace
from .vectors import orthonormalize_vectors
from .matrices import pivots
from .vectors import power_vector
from .vectors import power_vectors
from .quaternions import quaternion_canonize
from .quaternions import quaternion_conjugate
from .quaternions import quaternion_from_axis_angle
from .quaternions import quaternion_from_euler_angles
from .matrices4x4 import quaternion_from_matrix
from .quaternions import quaternion_is_unit
from .quaternions import quaternion_multiply
from .quaternions import quaternion_norm
from .quaternions import quaternion_unitize
from .matrices import rank
from .matrices import rot90
from .matrices import rref
from .vectors import scale_vector
from .vectors import scale_vector_xy
from .vectors import scale_vectors
from .vectors import scale_vectors_xy
from .matrices import solve_with_known
from .matrices import spsolve_with_known
from .vectors import square_vector
from .vectors import square_vectors
from .matrices import stiffness_matrix
from .vectors import subtract_vectors
from .vectors import subtract_vectors_xy
from .vectors import sum_vectors
from .transformations import transform_frames
from .transformations import transform_points
from .transformations import transform_vectors
from .matrices4x4 import translation_from_matrix
from .matrices4x4 import translation_from_matrix4x4
from .matrices import transpose_matrix
from .matrices import uvw_lengths
from .vectors import vector_average
from .vectors import vector_component
from .vectors import vector_component_xy
from .vectors import vector_standard_deviation
from .vectors import vector_variance
from .transformations import world_to_local_coordinates

__all__ = [
    "add_vectors",
    "add_vectors_xy",
    "adjacency_matrix",
    "argmax",
    "argmin",
    "axis_and_angle_from_matrix",
    "axis_angle_from_quaternion",
    "axis_angle_vector_from_matrix",
    "basis_vectors_from_matrix",
    "chofactor",
    "compose_matrix",
    "connectivity_matrix",
    "cross_vectors",
    "cross_vectors_xy",
    "decompose_matrix",
    "degree_matrix",
    "dehomogenize",
    "dehomogenize_vectors",
    "divide_vectors",
    "divide_vectors_xy",
    "dof",
    "dot_vectors",
    "dot_vectors_xy",
    "equilibrium_matrix",
    "euler_angles_from_matrix",
    "euler_angles_from_quaternion",
    "face_matrix",
    "homogenize",
    "homogenize_vectors",
    "identity_matrix",
    "is_matrix_square",
    "laplacian_matrix",
    "length_vector",
    "length_vector_sqrd",
    "length_vector_sqrd_xy",
    "length_vector_xy",
    "local_to_world_coordinates",
    "lufactorized",
    "mass_matrix",
    "matrix_determinant",
    "matrix_from_axis_and_angle",
    "matrix_from_axis_angle_vector",
    "matrix_from_basis_vectors",
    "matrix_from_change_of_basis",
    "matrix_from_euler_angles",
    "matrix_from_frame",
    "matrix_from_frame_to_frame",
    "matrix_from_orthogonal_projection",
    "matrix_from_parallel_projection",
    "matrix_from_perspective_entries",
    "matrix_from_perspective_projection",
    "matrix_from_quaternion",
    "matrix_from_scale_factors",
    "matrix_from_shear",
    "matrix_from_shear_entries",
    "matrix_from_translation",
    "matrix_inverse",
    "matrix_minor",
    "multiply_matrices",
    "multiply_matrix_vector",
    "multiply_vectors",
    "multiply_vectors_xy",
    "nonpivots",
    "norm_vector",
    "norm_vectors",
    "normalize_vector",
    "normalize_vector_xy",
    "normalize_vectors",
    "normalize_vectors_xy",
    "normalizerow",
    "normrow",
    "nullspace",
    "orthonormalize_vectors",
    "pivots",
    "power_vector",
    "power_vectors",
    "quaternion_canonize",
    "quaternion_conjugate",
    "quaternion_from_axis_angle",
    "quaternion_from_euler_angles",
    "quaternion_from_matrix",
    "quaternion_is_unit",
    "quaternion_multiply",
    "quaternion_norm",
    "quaternion_unitize",
    "rank",
    "rot90",
    "rref",
    "scale_vector",
    "scale_vector_xy",
    "scale_vectors",
    "scale_vectors_xy",
    "solve_with_known",
    "spsolve_with_known",
    "square_vector",
    "square_vectors",
    "stiffness_matrix",
    "subtract_vectors",
    "subtract_vectors_xy",
    "sum_vectors",
    "transform_frames",
    "transform_points",
    "transform_vectors",
    "translation_from_matrix",
    "translation_from_matrix4x4",
    "transpose_matrix",
    "uvw_lengths",
    "vector_average",
    "vector_component",
    "vector_component_xy",
    "vector_standard_deviation",
    "vector_variance",
    "world_to_local_coordinates",
]
