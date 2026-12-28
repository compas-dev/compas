"""Scene settings for an analytic ellipse."""

from compas.geometry import Ellipse

from ._closedconicobject import _CLOSED_CONIC_STATE_FIELDS
from ._closedconicobject import _ClosedConicObject


class EllipseObject(_ClosedConicObject[Ellipse]):
    """Represent an ellipse with an independent stroke and center marker.

    Parameters
    ----------
    item
        The represented ellipse, when it is already bound.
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
    >>> ellipse = Ellipse(2, 1)
    >>> occurrence = Scene().add(ellipse, linewidth=3)
    >>> occurrence.ellipse is ellipse
    True
    >>> occurrence.linewidth
    3.0

    """

    _conic_type = Ellipse
    __scene_state_namespace__ = "compas.scene.EllipseObject"
    __scene_state_fields__ = _CLOSED_CONIC_STATE_FIELDS

    @property
    def ellipse(self) -> Ellipse:
        """Return the analytic ellipse bound to the occurrence.

        Returns
        -------
        Ellipse
            The bound ellipse in item coordinates.

        Examples
        --------
        >>> ellipse = Ellipse(2, 1)
        >>> EllipseObject(ellipse).ellipse is ellipse
        True

        """
        return self._bound_conic()
