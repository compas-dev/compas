"""Scene settings for a single polygon face and its boundary."""

from compas.geometry import Polygon

from ._planar_boundaryobject import _PLANAR_BOUNDARY_STATE_FIELDS
from ._planar_boundaryobject import _PlanarBoundaryObject


class PolygonObject(_PlanarBoundaryObject[Polygon]):
    """Hold independent display settings for a polygon fill and boundary.

    Parameters
    ----------
    item
        The represented polygon, when it is already bound.
    show_fill
        Whether to display the fill in the shared base color.
    show_boundary
        Whether to display the polygon perimeter.
    boundary_color
        Perimeter color. Defaults to the initial base color.
    boundary_width
        Width of the perimeter stroke in logical pixels.
    kwargs
        Shared scene-object settings such as color and visibility.

    Examples
    --------
    >>> from compas.colors import Color
    >>> from compas.scene import Scene
    >>> polygon = Polygon([[0, 0, 0], [1, 0, 0], [0, 1, 0]])
    >>> occurrence = Scene().add(polygon, show_fill=False, boundary_color=Color.blue())
    >>> occurrence.polygon is polygon
    True
    >>> occurrence.show_fill, occurrence.show_boundary
    (False, True)

    """

    _item_type = Polygon
    __scene_state_namespace__ = "compas.scene.PolygonObject"
    __scene_state_fields__ = _PLANAR_BOUNDARY_STATE_FIELDS

    @property
    def polygon(self) -> Polygon:
        """Return the original polygon bound to the occurrence.

        Returns
        -------
        Polygon
            The bound polygon in item coordinates.

        Examples
        --------
        >>> polygon = Polygon([[0, 0, 0], [1, 0, 0], [0, 1, 0]])
        >>> PolygonObject(polygon).polygon is polygon
        True

        """
        polygon = self.item
        if not isinstance(polygon, Polygon):
            raise TypeError(f"PolygonObject {self.name!r} requires a Polygon binding. Received {type(polygon).__name__}.")
        return polygon
