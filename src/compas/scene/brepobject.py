"""Scene settings for an analytic boundary representation."""

from typing import Any
from typing import Union

from compas.colors import Color
from compas.colors.color import ColorInput
from compas.geometry import Brep

from .descriptors.color import ColorAttribute
from .geometryobject import GeometryObject
from .sceneobject import SceneStateField


class BrepObject(GeometryObject):
    """Keep a BRep bound with independent fill and topology display settings.

    Examples
    --------
    >>> from compas.scene import Scene
    >>> brep = Brep(units="mm")
    >>> occurrence = Scene().add(brep, show_edges=True)
    >>> occurrence.brep is brep and occurrence.show_edges
    True

    """

    edge_color: ColorAttribute = ColorAttribute(inherit="contrast_color")
    vertex_color: ColorAttribute = ColorAttribute(inherit="vertex_contrast_color")
    __scene_state_namespace__ = "compas.scene.BrepObject"
    __scene_state_fields__ = (
        SceneStateField("show_fill", bool, default=True, required=False, editable=True),
        SceneStateField("show_edges", bool, default=False, required=False, editable=True),
        SceneStateField("show_vertices", bool, default=False, required=False, editable=True),
        SceneStateField("edge_color", (Color, type(None)), default=None, required=False, editable=True),
        SceneStateField("edge_width", (int, float), default=1.0, required=False, editable=True),
        SceneStateField("vertex_color", (Color, type(None)), default=None, required=False, editable=True),
        SceneStateField("vertex_size", (int, float), default=6.0, required=False, editable=True),
    )

    def __init__(
        self,
        item: Union[Brep, None] = None,
        *,
        show_fill: bool = True,
        show_edges: bool = False,
        show_vertices: bool = False,
        edge_color: ColorInput = None,
        edge_width: float = 1.0,
        vertex_color: ColorInput = None,
        vertex_size: float = 6.0,
        **kwargs: Any,
    ) -> None:
        """Configure the display of a BRep occurrence.

        Parameters
        ----------
        item
            The represented BRep, when it is already bound.
        show_fill
            Whether to display the trimmed faces.
        show_edges
            Whether to display the topological edges, including inner trims.
        show_vertices
            Whether to display the topological vertices.
        edge_color
            Edge color. Defaults to the current base color.
        edge_width
            Edge stroke width in logical pixels.
        vertex_color
            Vertex marker color. Defaults to the current base color.
        vertex_size
            Vertex marker size in logical pixels.
        kwargs
            Shared occurrence settings forwarded to the base class.

        Examples
        --------
        >>> BrepObject(show_fill=False, show_vertices=True).show_vertices
        True

        """
        if item is not None and not isinstance(item, Brep):
            raise TypeError(f"BrepObject requires a Brep item. Received {type(item).__name__}.")
        super().__init__(item=item, **kwargs)
        self.show_fill = show_fill
        self.show_edges = show_edges
        self.show_vertices = show_vertices
        self.edge_color = edge_color
        self.edge_width = edge_width
        self.vertex_color = vertex_color
        self.vertex_size = vertex_size

    @property
    def brep(self) -> Brep:
        """Return the original boundary representation bound to the occurrence.

        Returns
        -------
        Brep
            The bound BRep in item coordinates.

        Examples
        --------
        >>> brep = Brep()
        >>> BrepObject(brep).brep is brep
        True

        """
        item = self.item
        if not isinstance(item, Brep):
            raise TypeError(f"BrepObject {self.name!r} requires a Brep binding. Received {type(item).__name__}.")
        return item
