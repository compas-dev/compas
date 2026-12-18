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
    point_size
        The marker size in logical pixels.
    **kwargs
        Shared scene-object settings, including color and visibility.

    Examples
    --------
    >>> from compas.scene import Scene
    >>> cloud = Pointcloud([[0, 0, 0], [1, 0, 0]])
    >>> occurrence = Scene().add(cloud, point_size=4)
    >>> occurrence.pointcloud is cloud
    True

    """

    __scene_state_namespace__ = "compas.scene.PointcloudObject"
    __scene_state_fields__ = (
        SceneStateField("show_points", bool, default=True, required=False, editable=True),
        SceneStateField("point_size", (int, float), default=4.0, required=False, editable=True),
    )

    def __init__(self, item: Union[Pointcloud, None] = None, *, show_points: bool = True, point_size: float = 4.0, **kwargs: Any) -> None:
        """Configure one pointcloud occurrence and its appearance.

        Parameters
        ----------
        item
            The bound pointcloud or None for an unresolved reference.
        show_points
            Whether to draw the points.
        point_size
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
        self.point_size = point_size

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
    def point_size(self) -> float:
        """Return the marker size in logical pixels.

        Returns
        -------
        float
            The positive marker size.

        Examples
        --------
        >>> PointcloudObject(point_size=7).point_size
        7.0

        """
        return self._point_size

    @point_size.setter
    def point_size(self, value: float) -> None:
        """Set the marker size for the entire cloud.

        Parameters
        ----------
        value
            The positive, finite marker size in logical pixels.

        Examples
        --------
        >>> cloud = PointcloudObject()
        >>> cloud.point_size = 8
        >>> cloud.point_size
        8.0

        """
        self._point_size = _positive_display_size(value, "Point size")
