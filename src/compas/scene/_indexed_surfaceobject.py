"""Authored display channels shared by indexed polygonal geometries."""

from collections.abc import Mapping
from collections.abc import Sequence
from numbers import Integral
from typing import Any
from typing import Union

from compas.colors import Color
from compas.colors import ColorDict
from compas.colors.color import ColorInput

from .descriptors.colordict import ColorDictAttribute
from .sceneobject import SceneObject
from .sceneobject import SceneStateField
from .sceneobject import _visibility


def _index_keys(values: object) -> list[int]:
    """Normalize vertex or face keys to ordinary Python integers.

    Parameters
    ----------
    values
        A sequence of component indices.

    Returns
    -------
    list[int]
        The normalized keys in input order.

    Examples
    --------
    >>> _index_keys((1, 3))
    [1, 3]

    """
    if not isinstance(values, Sequence) or isinstance(values, str):
        raise TypeError("Component keys must be a sequence of integers.")
    if any(isinstance(key, bool) or not isinstance(key, Integral) for key in values):
        raise TypeError("Component keys must be integers.")
    return [int(key) for key in values]


def _edge_keys(values: object) -> list[tuple[int, int]]:
    """Normalize edge keys to pairs of Python vertex indices.

    Parameters
    ----------
    values
        A sequence of vertex-index pairs.

    Returns
    -------
    list[tuple[int, int]]
        The normalized pairs in input order.

    Examples
    --------
    >>> _edge_keys([[1, 3]])
    [(1, 3)]

    """
    if not isinstance(values, Sequence) or isinstance(values, str):
        raise TypeError("Edge keys must be a sequence of vertex key pairs.")
    keys = []
    for value in values:
        u, v = _index_keys(value)
        keys.append((u, v))
    return keys


_INDEXED_SURFACE_STATE_FIELDS = (
    SceneStateField("show_vertices", bool, required=False, editable=True),
    SceneStateField("show_edges", bool, required=False, editable=True),
    SceneStateField("show_faces", bool, required=False, editable=True),
    SceneStateField("vertexkeys", list, required=False, editable=True, update=lambda obj, value: setattr(obj, "vertexkeys", _index_keys(value))),
    SceneStateField("edgekeys", list, required=False, editable=True, update=lambda obj, value: setattr(obj, "edgekeys", _edge_keys(value))),
    SceneStateField("facekeys", list, required=False, editable=True, update=lambda obj, value: setattr(obj, "facekeys", _index_keys(value))),
    SceneStateField("vertexcolor", ColorDict, required=False, editable=True),
    SceneStateField("edgecolor", ColorDict, required=False, editable=True),
    SceneStateField("facecolor", ColorDict, required=False, editable=True),
    SceneStateField("edgewidth", (int, float), default=1.0, required=False, editable=True),
    SceneStateField("vertexsize", (int, float), default=1.0, required=False, editable=True),
    SceneStateField("use_vertexcolors", bool, default=False, required=False),
)


class _IndexedSurfaceObject(SceneObject):
    """Hold display settings for vertex, edge, and face sets.

    Parameters
    ----------
    show_vertices, show_edges, show_faces
        Whether to draw each configured component set.
    vertexcolor, edgecolor, facecolor
        The default colors or per-component overrides for the three channels.
    vertexsize, edgewidth
        Vertex marker size and edge width in logical pixels.
    use_vertexcolors
        Whether to use vertex colors in the fill.
    vertexkeys, edgekeys, facekeys
        The selected component indices. An empty sequence selects all components of that kind.
    kwargs
        Shared scene-object settings, including color and visibility.

    Examples
    --------
    >>> from compas.scene import MeshObject
    >>> occurrence = MeshObject(show_vertices=True, vertexkeys=[2])
    >>> occurrence.show_vertices, occurrence.vertexkeys
    (True, [2])

    """

    vertexcolor = ColorDictAttribute(inherit="vertexcontrastcolor")
    edgecolor = ColorDictAttribute(inherit="contrastcolor")
    facecolor = ColorDictAttribute(inherit="color")

    def __init__(
        self,
        show_vertices: bool = False,
        show_edges: bool = False,
        show_faces: bool = True,
        vertexcolor: Union[Mapping[Any, ColorInput], Color, None] = None,
        edgecolor: Union[Mapping[Any, ColorInput], Color, None] = None,
        facecolor: Union[Mapping[Any, ColorInput], Color, None] = None,
        vertexsize: float = 1.0,
        edgewidth: float = 1.0,
        use_vertexcolors: bool = False,
        *,
        vertexkeys: Sequence[int] = (),
        edgekeys: Sequence[tuple[int, int]] = (),
        facekeys: Sequence[int] = (),
        **kwargs: Any,
    ) -> None:
        """Initialize the independent vertex, edge, and face channels.

        Parameters
        ----------
        show_vertices, show_edges, show_faces
            Whether to draw each configured component set.
        vertexcolor, edgecolor, facecolor
            The default colors or per-component overrides for the three channels.
        vertexsize, edgewidth
            Vertex marker size and edge width in logical pixels.
        use_vertexcolors
            Whether to use vertex colors in the fill.
        vertexkeys, edgekeys, facekeys
            The selected component indices. An empty sequence selects all components of that kind.
        kwargs
            Shared scene-object settings, including color and visibility.

        Examples
        --------
        >>> from compas.scene import MeshObject
        >>> MeshObject(show_edges=True, edgewidth=3).edgewidth
        3

        """
        super().__init__(**kwargs)
        self.show_vertices = show_vertices
        self.show_edges = show_edges
        self.show_faces = show_faces
        self.vertexkeys = _index_keys(vertexkeys)
        self.edgekeys = _edge_keys(edgekeys)
        self.facekeys = _index_keys(facekeys)
        self.vertexcolor = vertexcolor
        self.edgecolor = edgecolor
        self.facecolor = facecolor
        self.vertexsize = vertexsize
        self.edgewidth = edgewidth
        self.use_vertexcolors = use_vertexcolors

    @property
    def show_vertices(self) -> bool:
        """Return whether to display the selected vertices.

        Returns
        -------
        bool
            The authored visibility of the vertices channel.

        Examples
        --------
        >>> from compas.scene import MeshObject
        >>> MeshObject(show_vertices=True).show_vertices
        True

        """
        return self._show_vertices

    @show_vertices.setter
    def show_vertices(self, value: bool) -> None:
        """Set the visibility of the selected vertices.

        Parameters
        ----------
        value
            Whether the channel is visible.

        Examples
        --------
        >>> from compas.scene import MeshObject
        >>> occurrence = MeshObject()
        >>> occurrence.show_vertices = True
        >>> occurrence.show_vertices
        True

        """
        self._show_vertices = _visibility(value)

    @property
    def show_edges(self) -> bool:
        """Return whether to display the selected edges.

        Returns
        -------
        bool
            The authored visibility of the edges channel.

        Examples
        --------
        >>> from compas.scene import MeshObject
        >>> MeshObject(show_edges=True).show_edges
        True

        """
        return self._show_edges

    @show_edges.setter
    def show_edges(self, value: bool) -> None:
        """Set the visibility of the selected edges.

        Parameters
        ----------
        value
            Whether the channel is visible.

        Examples
        --------
        >>> from compas.scene import MeshObject
        >>> occurrence = MeshObject()
        >>> occurrence.show_edges = True
        >>> occurrence.show_edges
        True

        """
        self._show_edges = _visibility(value)

    @property
    def show_faces(self) -> bool:
        """Return whether to display the selected faces.

        Returns
        -------
        bool
            The authored visibility of the faces channel.

        Examples
        --------
        >>> from compas.scene import MeshObject
        >>> MeshObject(show_faces=True).show_faces
        True

        """
        return self._show_faces

    @show_faces.setter
    def show_faces(self, value: bool) -> None:
        """Set the visibility of the selected faces.

        Parameters
        ----------
        value
            Whether the channel is visible.

        Examples
        --------
        >>> from compas.scene import MeshObject
        >>> occurrence = MeshObject()
        >>> occurrence.show_faces = True
        >>> occurrence.show_faces
        True

        """
        self._show_faces = _visibility(value)
