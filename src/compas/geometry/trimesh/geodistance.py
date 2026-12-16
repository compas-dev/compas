from typing import Literal

from compas.plugins import PluginNotInstalledError
from compas.plugins import pluggable
from compas.typing import FloatSequenceLike
from compas.typing import VerticesFaces


def trimesh_geodistance(mesh: VerticesFaces, source: int, method: Literal["exact", "heat"] = "exact") -> FloatSequenceLike:
    """Compute geodesic distances from one mesh vertex.

    Parameters
    ----------
    mesh
        The triangle mesh as vertices and triangles.
    source
        Index of the source vertex.
    method
        Geodesic algorithm provided by the selected plugin.

    Returns
    -------
    FloatSequenceLike
        Distance from the source to every mesh vertex, as a sequence or a one-dimensional NumPy array.

    Notes
    -----
    This operation requires a registered plugin supporting the requested
    method.

    """
    return _trimesh_geodistance(mesh, source, method)


@pluggable(category="trimesh")
def _trimesh_geodistance(mesh: VerticesFaces, source: int, method: Literal["exact", "heat"] = "exact") -> FloatSequenceLike:
    raise PluginNotInstalledError
