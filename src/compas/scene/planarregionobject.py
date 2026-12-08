"""Scene display settings for a planar region with optional holes."""

from compas.geometry import PlanarRegion

from ._planar_boundaryobject import _PLANAR_BOUNDARY_STATE_FIELDS
from ._planar_boundaryobject import _PlanarBoundaryObject


class PlanarRegionObject(_PlanarBoundaryObject[PlanarRegion]):
    """Hold display settings for the region's fill and all its boundary loops.

    Parameters
    ----------
    item
        The represented planar region when it is already bound.
    show_fill
        Whether to show the filled region.
    show_boundary
        Whether to show the exterior and hole loops.
    boundary_color
        The loop color, defaulting to the initial base color.
    boundary_width
        The positive loop stroke width in logical pixels.
    **kwargs
        Shared scene-object settings, including color and visibility.

    Examples
    --------
    >>> from compas.scene import Scene
    >>> region = PlanarRegion([[0, 0, 0], [1, 0, 0], [0, 1, 0]])
    >>> occurrence = Scene().add(region, show_fill=False)
    >>> occurrence.region is region
    True

    """

    _item_type = PlanarRegion
    __scene_state_namespace__ = "compas.scene.PlanarRegionObject"
    __scene_state_fields__ = _PLANAR_BOUNDARY_STATE_FIELDS

    @property
    def region(self) -> PlanarRegion:
        """Return the original planar region in item coordinates.

        Returns
        -------
        PlanarRegion
            The region bound to the occurrence.

        Examples
        --------
        >>> region = PlanarRegion([[0, 0, 0], [1, 0, 0], [0, 1, 0]])
        >>> PlanarRegionObject(item=region).region is region
        True

        """
        item = self.item
        if not isinstance(item, PlanarRegion):
            raise TypeError(f"PlanarRegionObject {self.name!r} requires a PlanarRegion binding.")
        return item
