"""Scene settings for an analytic circle."""

from compas.geometry import Circle

from ._closedconicobject import _CLOSED_CONIC_STATE_FIELDS
from ._closedconicobject import _ClosedConicObject


class CircleObject(_ClosedConicObject[Circle]):
    """Represent a circle with an independent stroke and center marker.

    Parameters
    ----------
    item
        The represented circle, when it is already bound.
    show_lines
        Whether to display the stroke in the base color.
    linewidth
        The positive line width in logical pixels.
    show_center
        Whether to display the center marker.
    centercolor
        Color of the center marker. Defaults to the initial base color.
    centersize
        The positive marker size in logical pixels.
    kwargs
        Shared scene-object settings, including color and visibility.

    Examples
    --------
    >>> from compas.scene import Scene
    >>> circle = Circle(2)
    >>> occurrence = Scene().add(circle, linewidth=3)
    >>> occurrence.circle is circle
    True
    >>> occurrence.linewidth
    3.0

    """

    _conic_type = Circle
    __scene_state_namespace__ = "compas.scene.CircleObject"
    __scene_state_fields__ = _CLOSED_CONIC_STATE_FIELDS

    @property
    def circle(self) -> Circle:
        """Return the analytic circle bound to the occurrence.

        Returns
        -------
        Circle
            The bound circle in item coordinates.

        Examples
        --------
        >>> circle = Circle(2)
        >>> CircleObject(circle).circle is circle
        True

        """
        return self._bound_conic()
