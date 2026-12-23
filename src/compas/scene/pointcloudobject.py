"""Scene display settings for a cloud of points."""

from typing import Any
from typing import Union

from compas.geometry import Pointcloud

from .sceneobject import SceneObject
from .sceneobject import SceneStateField
from .sceneobject import _positive_display_size
from .sceneobject import _visibility


class PointcloudObject(SceneObject):
    """Represent a cloud with a common base color and point marker size.

    Parameters
    ----------
    item
        The represented pointcloud, when it is already bound.
    show_points
        Whether to draw the cloud's points.
    pointsize
        The marker size in logical pixels.
    **kwargs
        Shared scene-object settings, including color and visibility.

    Examples
    --------
    >>> from compas.scene import Scene
    >>> cloud = Pointcloud([[0, 0, 0], [1, 0, 0]])
    >>> occurrence = Scene().add(cloud, pointsize=4)
    >>> occurrence.pointcloud is cloud
    True

    """

    __scene_state_namespace__ = "compas.scene.PointcloudObject"
    __scene_state_fields__ = (
        SceneStateField("show_points", bool, default=True, required=False, editable=True),
        SceneStateField("pointsize", (int, float), default=4.0, required=False, editable=True),
    )

    def __init__(self, item: Union[Pointcloud, None] = None, *, show_points: bool = True, pointsize: float = 4.0, **kwargs: Any) -> None:
        """Configure one pointcloud occurrence and its appearance.

        Parameters
        ----------
        item
            The bound pointcloud or None for an unresolved reference.
        show_points
            Whether to draw the points.
        pointsize
            The positive marker size in logical pixels.
        **kwargs
            Shared settings forwarded to the scene-object constructor.

        Examples
        --------
        >>> PointcloudObject(show_points=False).show_points
        False

        """
        if item is not None and not isinstance(item, Pointcloud):
            raise TypeError(f"PointcloudObject requires a Pointcloud item. Received {type(item).__name__}.")
        super().__init__(item=item, **kwargs)
        self.show_points = _visibility(show_points)
        self.pointsize = pointsize

    @property
    def pointcloud(self) -> Pointcloud:
        """Return the original pointcloud bound to the occurrence.

        Returns
        -------
        Pointcloud
            The cloud in item coordinates.

        Examples
        --------
        >>> cloud = Pointcloud([[0, 0, 0]])
        >>> PointcloudObject(item=cloud).pointcloud is cloud
        True

        """
        item = self.item
        if not isinstance(item, Pointcloud):
            raise TypeError(f"PointcloudObject {self.name!r} requires a Pointcloud binding.")
        return item

    @property
    def geometry(self) -> Pointcloud:
        """Return the represented pointcloud in item coordinates."""
        return self.pointcloud

    @property
    def pointsize(self) -> float:
        """Return the marker size in logical pixels.

        Returns
        -------
        float
            The positive marker size.

        Examples
        --------
        >>> PointcloudObject(pointsize=7).pointsize
        7.0

        """
        return self._pointsize

    @pointsize.setter
    def pointsize(self, value: float) -> None:
        """Set the marker size for the entire cloud.

        Parameters
        ----------
        value
            The positive, finite marker size in logical pixels.

        Examples
        --------
        >>> cloud = PointcloudObject()
        >>> cloud.pointsize = 8
        >>> cloud.pointsize
        8.0

        """
        self._pointsize = _positive_display_size(value, "Point size")
