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

    edgecolor: ColorAttribute = ColorAttribute(inherit="contrastcolor")
    vertexcolor: ColorAttribute = ColorAttribute(inherit="vertexcontrastcolor")
    _uses_generic_display_channels = False
    __scene_state_namespace__ = "compas.scene.BoxObject"
    __scene_state_fields__ = (
        *_SHAPE_DISPLAY_FIELDS,
        SceneStateField("show_vertices", bool, default=False, required=False, editable=True),
        SceneStateField("vertexcolor", (Color, type(None)), default=None, required=False, editable=True),
        SceneStateField("vertexsize", (int, float), default=6.0, required=False, editable=True),
    )

    def __init__(
        self,
        item: Union[Box, None] = None,
        *,
        show_fill: Union[bool, None] = None,
        show_edges: Union[bool, None] = None,
        edgecolor: ColorInput = None,
        edgewidth: Union[float, None] = None,
        show_vertices: Union[bool, None] = None,
        vertexcolor: ColorInput = None,
        vertexsize: Union[float, None] = None,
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
        edgecolor
            The stroke color, defaulting to the base color.
        edgewidth
            The stroke width in logical pixels.
        show_vertices
            Whether to display the box corners.
        vertexcolor
            The corner marker color, defaulting to the base color.
        vertexsize
            The marker diameter in logical pixels.
        kwargs
            The shared scene-object settings. Legacy U and V resolutions are ignored.

        Examples
        --------
        >>> BoxObject(Box(), show_vertices=True, vertexsize=9).vertexsize
        9

        """
        if item is not None and not isinstance(item, Box):
            raise TypeError(f"BoxObject requires a Box item. Received {type(item).__name__}.")
        kwargs.pop("uresolution", None)
        kwargs.pop("vresolution", None)
        if kwargs.get("color") is None and kwargs.get("surfacecolor") is not None:
            kwargs["color"] = kwargs["surfacecolor"]
        super().__init__(item=item, **kwargs)
        if show_fill is not None:
            self.show_fill = show_fill
        if show_edges is not None:
            self.show_edges = show_edges
        self.edgecolor = edgecolor if edgecolor is not None else kwargs.get("linecolor")
        self.edgewidth = edgewidth if edgewidth is not None else kwargs.get("linewidth", 1.0)
        if show_vertices is not None:
            self.show_vertices = show_vertices
        self.vertexcolor = vertexcolor if vertexcolor is not None else kwargs.get("pointcolor")
        self.vertexsize = vertexsize if vertexsize is not None else kwargs.get("pointsize", 6.0)

    @property
    def show_surfaces(self) -> bool:
        """Return the box fill visibility. Use `show_fill`."""
        return self.show_fill

    @show_surfaces.setter
    def show_surfaces(self, value: bool) -> None:
        self.show_fill = value

    @property
    def show_lines(self) -> bool:
        """Return the box edge visibility. Use `show_edges`."""
        return self.show_edges

    @show_lines.setter
    def show_lines(self, value: bool) -> None:
        self.show_edges = value

    @property
    def show_points(self) -> bool:
        """Return the box corner visibility. Use `show_vertices`."""
        return self.show_vertices

    @show_points.setter
    def show_points(self, value: bool) -> None:
        self.show_vertices = value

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
        from ._migration import _BOX_CORNERS
        from ._migration import _GEOMETRY_NAMESPACE

        data = previous.__data__
        extensions = data["extensions"]
        legacy = extensions["compas.scene.ShapeObject"]
        box = extensions.setdefault(cls.__scene_state_namespace__, {})
        box.update({field.name: legacy.pop(field.name) for field in _SHAPE_DISPLAY_FIELDS})
        channels = extensions.get(_GEOMETRY_NAMESPACE, {})
        for field, legacy_field in _BOX_CORNERS.items():
            if legacy_field in channels:
                box.setdefault(field, channels.pop(legacy_field))
        if not channels:
            extensions.pop(_GEOMETRY_NAMESPACE, None)
        occurrence = cls.__from_data__(data)
        occurrence._guid = previous.guid
        occurrence._name = previous._name
        return occurrence
