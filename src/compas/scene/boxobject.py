"""Scene display settings for an analytic box."""

from typing import TYPE_CHECKING
from typing import Any
from typing import Union

from compas.colors import Color
from compas.colors.color import ColorInput
from compas.geometry import Box

from .descriptors.color import ColorAttribute
from .geometryobject import GeometryObject
from .sceneobject import SceneStateField
from .shapeobject import _SHAPE_DISPLAY_FIELDS

if TYPE_CHECKING:
    from .shapeobject import ShapeObject


class BoxObject(GeometryObject):
    """Show the fill, edges, and optional corners of an analytic box.

    Examples
    --------
    >>> from compas.scene import Scene
    >>> occurrence = Scene().add(Box(1, 2, 3), show_vertices=True)
    >>> occurrence.box.xsize, occurrence.show_vertices
    (1.0, True)

    """

    edge_color: ColorAttribute = ColorAttribute(inherit="contrast_color")
    vertex_color: ColorAttribute = ColorAttribute(inherit="vertex_contrast_color")
    __scene_state_namespace__ = "compas.scene.BoxObject"
    __scene_state_fields__ = (
        *_SHAPE_DISPLAY_FIELDS,
        SceneStateField("show_vertices", bool, default=False, required=False, editable=True),
        SceneStateField("vertex_color", (Color, type(None)), default=None, required=False, editable=True),
        SceneStateField("vertex_size", (int, float), default=6.0, required=False, editable=True),
    )

    def __init__(
        self,
        item: Union[Box, None] = None,
        *,
        show_fill: bool = True,
        show_edges: bool = True,
        edge_color: ColorInput = None,
        edge_width: float = 1.0,
        show_vertices: bool = False,
        vertex_color: ColorInput = None,
        vertex_size: float = 6.0,
        **kwargs: Any,
    ) -> None:
        """Configure the independently styled faces, edges, and corners.

        Parameters
        ----------
        item
            The analytic box, when already bound.
        show_fill
            Whether to display the flat faces.
        show_edges
            Whether to display the geometric edges.
        edge_color
            The stroke color, defaulting to the base color.
        edge_width
            The stroke width in logical pixels.
        show_vertices
            Whether to display the box corners.
        vertex_color
            The corner marker color, defaulting to the base color.
        vertex_size
            The marker diameter in logical pixels.
        kwargs
            The shared scene-object settings. Legacy U and V resolutions are ignored.

        Examples
        --------
        >>> BoxObject(Box(), show_vertices=True, vertex_size=9).vertex_size
        9

        """
        if item is not None and not isinstance(item, Box):
            raise TypeError(f"BoxObject requires a Box item. Received {type(item).__name__}.")
        kwargs.pop("u_resolution", None)
        kwargs.pop("v_resolution", None)
        super().__init__(item=item, **kwargs)
        self.show_fill = show_fill
        self.show_edges = show_edges
        self.edge_color = edge_color
        self.edge_width = edge_width
        self.show_vertices = show_vertices
        self.vertex_color = vertex_color
        self.vertex_size = vertex_size

    @property
    def box(self) -> Box:
        """Return the original box in item coordinates.

        Returns
        -------
        Box
            The analytic box bound to this scene object.

        Examples
        --------
        >>> box = Box()
        >>> BoxObject(box).box is box
        True

        """
        item = self.item
        if not isinstance(item, Box):
            raise TypeError(f"BoxObject {self.name!r} requires a Box binding. Received {type(item).__name__}.")
        return item

    @classmethod
    def _from_shape(cls, previous: "ShapeObject") -> "BoxObject":
        """Move a saved box's generic shape settings into its dedicated namespace.

        Parameters
        ----------
        previous
            An occurrence decoded from a saved generic shape record.

        Returns
        -------
        BoxObject
            The upgraded occurrence with its original name, GUID, and placement.

        Examples
        --------
        >>> from compas.scene import ShapeObject
        >>> old = ShapeObject(item=Box(), show_edges=False)
        >>> restored = BoxObject._from_shape(old)
        >>> restored.guid == old.guid and not restored.show_edges
        True

        """
        data = previous.__data__
        extensions = data["extensions"]
        legacy = extensions["compas.scene.ShapeObject"]
        box = extensions.setdefault(cls.__scene_state_namespace__, {})
        box.update({field.name: legacy.pop(field.name) for field in _SHAPE_DISPLAY_FIELDS})
        occurrence = cls.__from_data__(data)
        occurrence._guid = previous.guid
        occurrence._name = previous._name
        return occurrence
