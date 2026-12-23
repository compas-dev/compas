"""Scene settings for an analytic boundary representation."""

from typing import Any
from typing import Union

from compas.colors import Color
from compas.colors.color import ColorInput
from compas.geometry import Brep

from .descriptors.color import ColorAttribute
from .geometryobject import GeometryObject
from .geometryobject import _accept_legacy_display_channels
from .geometryobject import _LegacyDisplayChannel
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

    edgecolor: ColorAttribute = ColorAttribute(inherit="contrastcolor")
    vertexcolor: ColorAttribute = ColorAttribute(inherit="vertexcontrastcolor")
    show_surfaces = _LegacyDisplayChannel("show_fill")
    show_lines = _LegacyDisplayChannel("show_edges")
    show_points = _LegacyDisplayChannel("show_vertices")
    surfacecolor = _LegacyDisplayChannel("color")
    linecolor = _LegacyDisplayChannel("edgecolor")
    pointcolor = _LegacyDisplayChannel("vertexcolor")
    linewidth = _LegacyDisplayChannel("edgewidth")
    pointsize = _LegacyDisplayChannel("vertexsize")

    _uses_generic_display_channels = False
    __scene_state_namespace__ = "compas.scene.BrepObject"
    __scene_state_fields__ = (
        SceneStateField("show_fill", bool, default=True, required=False, editable=True),
        SceneStateField("show_edges", bool, default=False, required=False, editable=True),
        SceneStateField("show_vertices", bool, default=False, required=False, editable=True),
        SceneStateField("edgecolor", (Color, type(None)), default=None, required=False, editable=True),
        SceneStateField("edgewidth", (int, float), default=1.0, required=False, editable=True),
        SceneStateField("vertexcolor", (Color, type(None)), default=None, required=False, editable=True),
        SceneStateField("vertexsize", (int, float), default=6.0, required=False, editable=True),
    )

    @_accept_legacy_display_channels
    def __init__(
        self,
        item: Union[Brep, None] = None,
        *,
        show_fill: bool = True,
        show_edges: bool = False,
        show_vertices: bool = False,
        edgecolor: ColorInput = None,
        edgewidth: float = 1.0,
        vertexcolor: ColorInput = None,
        vertexsize: float = 6.0,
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
        edgecolor
            Edge color. Defaults to the current base color.
        edgewidth
            Edge stroke width in logical pixels.
        vertexcolor
            Vertex marker color. Defaults to the current base color.
        vertexsize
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
        self.edgecolor = edgecolor
        self.edgewidth = edgewidth
        self.vertexcolor = vertexcolor
        self.vertexsize = vertexsize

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
