"""Scene display settings for a Core plane."""

from typing import Any

from compas.geometry import Plane

from .geometryobject import GeometryObject
from .geometryobject import _reference_display_size
from .sceneobject import SceneStateField


class PlaneObject(GeometryObject):
    """Represent a plane with a finite display size.

    Parameters
    ----------
    size
        The side length of the square patch in scene units.
    show_base
        Whether to draw the square patch, its perimeter, and its base point.
    show_normal
        Whether to draw the plane normal from the patch center.
    pointsize
        The base point size in logical pixels.
    kwargs
        The bound plane and shared scene-object settings.

    Examples
    --------
    >>> from compas.scene import Scene
    >>> occurrence = Scene().add(Plane.worldXY(), size=2)
    >>> occurrence.size
    2.0

    """

    _inactive_display_attributes = frozenset({"show_lines", "show_surfaces", "show_points"})
    __scene_state_namespace__ = "compas.scene.PlaneObject"
    __scene_state_fields__ = (
        SceneStateField("size", (int, float), default=1.0, required=False, editable=True),
        SceneStateField("show_base", bool, default=True, required=False, editable=True),
        SceneStateField("show_normal", bool, default=False, required=False, editable=True),
    )

    def __init__(self, size: float = 1.0, *, show_base: bool = True, show_normal: bool = False, pointsize: float = 6.0, **kwargs: Any) -> None:
        """Create an occurrence with an authored display size.

        Parameters
        ----------
        size
            The side length of the square patch in scene units.
        show_base
            Whether to draw the square patch, its perimeter, and its base point.
        show_normal
            Whether to draw the plane normal from the patch center.
        pointsize
            The base point size in logical pixels.
        kwargs
            The bound plane and shared scene-object settings.

        Examples
        --------
        >>> PlaneObject(size=3).size
        3.0

        """
        super().__init__(pointsize=pointsize, **kwargs)
        self.size = size
        self.show_base = show_base
        self.show_normal = show_normal

    @property
    def plane(self) -> Plane:
        """Return the plane bound to the occurrence.

        Returns
        -------
        Plane
            The bound plane in item coordinates.

        Examples
        --------
        >>> item = Plane.worldXY()
        >>> PlaneObject(item=item).plane is item
        True

        """
        item = self.item
        if not isinstance(item, Plane):
            raise TypeError(f"PlaneObject {self.name!r} requires a Plane binding. Received {type(item).__name__}.")
        return item

    @property
    def size(self) -> float:
        """Return the configured display size.

        Returns
        -------
        float
            The side length of the square patch in scene units.

        Examples
        --------
        >>> PlaneObject().size
        1.0

        """
        return self._size

    @size.setter
    def size(self, value: float) -> None:
        """Set the display size in scene units. A size of zero collapses the patch and its normal.

        Parameters
        ----------
        value
            The finite, nonnegative display size.

        Examples
        --------
        >>> occurrence = PlaneObject()
        >>> occurrence.size = 2.5
        >>> occurrence.size
        2.5

        """
        self._size = _reference_display_size(value)

    @property
    def show_base(self) -> bool:
        """Return whether to draw the patch, perimeter, and base point.

        Returns
        -------
        bool
            The authored visibility of the complete plane base.

        Examples
        --------
        >>> PlaneObject(show_base=True).show_base
        True

        """
        return self._show_base

    @show_base.setter
    def show_base(self, show: bool) -> None:
        """Set the visibility of the patch, perimeter, and base point.

        Parameters
        ----------
        show
            Whether the complete plane base is visible.

        Examples
        --------
        >>> occurrence = PlaneObject()
        >>> occurrence.show_base = True
        >>> occurrence.show_base
        True

        """
        if not isinstance(show, bool):
            raise TypeError("Plane base visibility should be a boolean.")
        self._show_base = show

    @property
    def show_normal(self) -> bool:
        """Return whether to draw the normal arrow.

        Returns
        -------
        bool
            The authored visibility of the normal arrow.

        Examples
        --------
        >>> PlaneObject(show_normal=True).show_normal
        True

        """
        return self._show_normal

    @show_normal.setter
    def show_normal(self, show: bool) -> None:
        """Set the visibility of the normal arrow.

        Parameters
        ----------
        show
            Whether the normal arrow is visible.

        Examples
        --------
        >>> occurrence = PlaneObject()
        >>> occurrence.show_normal = True
        >>> occurrence.show_normal
        True

        """
        if not isinstance(show, bool):
            raise TypeError("Plane normal visibility should be a boolean.")
        self._show_normal = show
