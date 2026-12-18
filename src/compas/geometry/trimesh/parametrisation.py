from compas.plugins import PluginNotInstalledError
from compas.plugins import pluggable
from compas.typing import RealSequences
from compas.typing import VerticesFaces


def trimesh_harmonic(mesh: VerticesFaces) -> RealSequences:
    """Compute a harmonic parametrisation with a fixed circular boundary.

    Parameters
    ----------
    mesh
        The triangle mesh as vertices and triangles.

    Returns
    -------
    RealSequences
        The UV coordinates in mesh vertex order, as coordinate pairs or an `(N, 2)` NumPy array.

    Notes
    -----
    This operation requires a registered plugin.

    """
    return _trimesh_harmonic(mesh)


@pluggable(category="trimesh")
def _trimesh_harmonic(mesh: VerticesFaces) -> RealSequences:
    raise PluginNotInstalledError


def trimesh_lscm(mesh: VerticesFaces) -> RealSequences:
    """Compute a least-squares conformal parametrisation.

    Parameters
    ----------
    mesh
        The triangle mesh as vertices and triangles.

    Returns
    -------
    RealSequences
        The UV coordinates in mesh vertex order, as coordinate pairs or an `(N, 2)` NumPy array.

    Notes
    -----
    This operation requires a registered plugin.

    """
    return _trimesh_lscm(mesh)


@pluggable(category="trimesh")
def _trimesh_lscm(mesh: VerticesFaces) -> RealSequences:
    raise PluginNotInstalledError
