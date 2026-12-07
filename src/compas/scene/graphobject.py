"""Scene settings for graphs."""

from collections.abc import Hashable
from collections.abc import Mapping
from collections.abc import Sequence
from typing import Any
from typing import Union
from typing import cast

from compas.colors import Color
from compas.colors import ColorDict
from compas.colors.color import ColorInput
from compas.datastructures import Graph
from compas.geometry import transform_points
from compas.typing import RealInput

from .descriptors.colordict import ColorDictAttribute
from .sceneobject import SceneObject
from .sceneobject import SceneStateField
from .sceneobject import _visibility


def _node_key(value: object) -> Hashable:
    """Restore a graph node key from its JSON representation.

    Parameters
    ----------
    value
        The node key. JSON lists represent tuple keys.

    Returns
    -------
    Hashable
        The graph node key.

    Examples
    --------
    >>> _node_key(["layer", 2])
    ('layer', 2)

    """
    key = tuple(_node_key(part) for part in value) if isinstance(value, (list, tuple)) else value
    if not isinstance(key, Hashable):
        raise TypeError("Graph node keys must be hashable.")
    hash(key)
    return key


def _node_keys(values: object) -> list[Hashable]:
    """Normalize an ordered sequence of graph node keys.

    Parameters
    ----------
    values
        Graph node keys.

    Returns
    -------
    list[Hashable]
        The normalized node keys in input order.

    Examples
    --------
    >>> _node_keys([0, "end", ["layer", 2]])
    [0, 'end', ('layer', 2)]

    """
    if not isinstance(values, Sequence) or isinstance(values, str):
        raise TypeError("Node keys must be a sequence of graph node keys.")
    return [_node_key(key) for key in values]


def _graph_edge_keys(values: object) -> list[tuple[Hashable, Hashable]]:
    """Normalize directed graph edge keys to endpoint pairs.

    Parameters
    ----------
    values
        Pairs of graph node keys.

    Returns
    -------
    list[tuple[Hashable, Hashable]]
        The normalized directed edge keys in input order.

    Examples
    --------
    >>> _graph_edge_keys([["start", "end"]])
    [('start', 'end')]

    """
    if not isinstance(values, Sequence) or isinstance(values, str):
        raise TypeError("Edge keys must be a sequence of graph node key pairs.")
    edges = []
    for pair in values:
        if not isinstance(pair, (list, tuple)):
            raise TypeError("Each graph edge key must be a pair of node keys.")
        start, end = pair
        edges.append((_node_key(start), _node_key(end)))
    return edges


class GraphObject(SceneObject):
    """Represent a graph with independent node and edge settings.

    Parameters
    ----------
    show_nodes, show_edges
        Whether to draw each configured component set.
    node_color, edge_color
        Default colors or per-component overrides.
    node_size, edge_width
        Node marker size and edge width in logical pixels.
    node_keys, edge_keys
        Selected node or directed edge keys. An empty sequence selects all.
    kwargs
        The bound graph and shared scene-object settings.

    Examples
    --------
    >>> graph = Graph()
    >>> graph.add_node("start")
    'start'
    >>> GraphObject(item=graph, node_keys=["start"]).selected_nodes()
    ['start']

    See Also
    --------
    [`MeshObject`][compas.scene.MeshObject]
    [`VolMeshObject`][compas.scene.VolMeshObject]

    """

    node_color = ColorDictAttribute()
    edge_color = ColorDictAttribute()
    __scene_state_namespace__ = "compas.scene.GraphObject"
    __scene_state_fields__ = (
        SceneStateField("show_nodes", bool, default=True, required=False, editable=True, update=lambda obj, value: setattr(obj, "show_nodes", _visibility(value))),
        SceneStateField("show_edges", bool, default=True, required=False, editable=True, update=lambda obj, value: setattr(obj, "show_edges", _visibility(value))),
        SceneStateField("node_keys", list, required=False, editable=True, update=lambda obj, value: setattr(obj, "node_keys", _node_keys(value))),
        SceneStateField("edge_keys", list, required=False, editable=True, update=lambda obj, value: setattr(obj, "edge_keys", _graph_edge_keys(value))),
        SceneStateField("node_color", ColorDict, required=False, editable=True),
        SceneStateField("edge_color", ColorDict, required=False, editable=True),
        SceneStateField("edge_width", (int, float), default=1.0, required=False, editable=True),
        SceneStateField("node_size", (int, float), default=1.0, required=False, editable=True),
    )

    def __init__(
        self,
        show_nodes: bool = True,
        show_edges: bool = True,
        node_color: Union[Mapping[Any, ColorInput], Color, None] = None,
        edge_color: Union[Mapping[Any, ColorInput], Color, None] = None,
        node_size: float = 1.0,
        edge_width: float = 1.0,
        *,
        node_keys: Sequence[Hashable] = (),
        edge_keys: Sequence[tuple[Hashable, Hashable]] = (),
        **kwargs: Any,
    ) -> None:
        """Configure the node and edge channels.

        Parameters
        ----------
        show_nodes, show_edges
            Whether to draw each configured component set.
        node_color, edge_color
            Default colors or per-component overrides.
        node_size, edge_width
            Node marker size and edge width in logical pixels.
        node_keys, edge_keys
            Selected node or directed edge keys. An empty sequence selects all.
        kwargs
            The bound graph and shared scene-object settings.

        Examples
        --------
        >>> occurrence = GraphObject(show_edges=False, edge_keys=[("a", "b")])
        >>> occurrence.show_edges, occurrence.edge_keys
        (False, [('a', 'b')])

        """
        super().__init__(**kwargs)
        self._node_xyz: Union[dict[Hashable, list[RealInput]], None] = None
        self._node_xyz_revision: Union[tuple[int, ...], None] = None
        self.show_nodes = _visibility(show_nodes)
        self.show_edges = _visibility(show_edges)
        self.node_keys = _node_keys(node_keys)
        self.edge_keys = _graph_edge_keys(edge_keys)
        self.node_color = node_color if isinstance(node_color, ColorDict) or node_color else self.color
        self.edge_color = edge_color if isinstance(edge_color, ColorDict) or edge_color else self.color
        self.node_size = node_size
        self.edge_width = edge_width

    # ==========================================================================
    # Properties
    # ==========================================================================

    @property
    def graph(self) -> Graph:
        """The graph represented by this scene object.

        Setting the graph clears the local transformation and cached node
        coordinates.

        """
        return cast(Graph, self.item)

    @graph.setter
    def graph(self, graph: Graph) -> None:
        if self.scene is None:
            self._item_guid = graph.guid
            self._item = graph
        else:
            self.scene.replace_item(self, graph)
        self.transformation = None
        self._node_xyz = None
        self._node_xyz_revision = None

    @property
    def node_xyz(self) -> dict[Hashable, list[RealInput]]:
        """The node coordinates in the scene object's world coordinate system.

        Notes
        -----
        Coordinates computed from the graph are cached until the local or an
        ancestor transformation changes. Explicitly assigned coordinates are
        used as-is until the local transformation or graph changes.

        """
        revision = self._worldtransformation_revision()
        if self._node_xyz is None or (self._node_xyz_revision is not None and self._node_xyz_revision != revision):
            points = self.graph.nodes_attributes("xyz")
            points = transform_points(points, self.worldtransformation)
            self._node_xyz = dict(zip(self.graph.nodes(), points))
            self._node_xyz_revision = revision
        return self._node_xyz

    @node_xyz.setter
    def node_xyz(self, node_xyz: dict[Hashable, list[RealInput]]) -> None:
        self._node_xyz = node_xyz
        self._node_xyz_revision = None

    def selected_nodes(self) -> list[Hashable]:
        """Return the selected node keys present in the graph.

        Returns
        -------
        list[Hashable]
            The requested existing nodes, or all nodes for an empty selection.

        Examples
        --------
        >>> graph = Graph()
        >>> graph.add_node(0)
        0
        >>> GraphObject(item=graph, node_keys=[0, 1]).selected_nodes()
        [0]

        """
        return [key for key in self.node_keys if self.graph.has_node(key)] if self.node_keys else list(self.graph.nodes())

    def selected_edges(self) -> list[tuple[Hashable, Hashable]]:
        """Return the selected directed edge keys present in the graph.

        Returns
        -------
        list[tuple[Hashable, Hashable]]
            The requested existing edges, or all edges for an empty selection.

        Examples
        --------
        >>> graph = Graph()
        >>> graph.add_edge("a", "b")
        ('a', 'b')
        >>> GraphObject(item=graph, edge_keys=[("b", "a"), ("a", "b")]).selected_edges()
        [('a', 'b')]

        """
        return [edge for edge in self.edge_keys if self.graph.has_edge(edge)] if self.edge_keys else list(self.graph.edges())

    # ==========================================================================
    # Private helpers
    # ==========================================================================

    def _invalidate_transformation_cache(self) -> None:
        self._node_xyz = None
        self._node_xyz_revision = None
