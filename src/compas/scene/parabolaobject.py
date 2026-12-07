"""Scene settings for an analytic parabola."""

from compas.geometry import Parabola

from ._unboundedconicobject import _UNBOUNDED_CONIC_STATE_FIELDS
from ._unboundedconicobject import _UnboundedConicObject


class ParabolaObject(_UnboundedConicObject[Parabola]):
    """Represent a parabola with an editable finite display span.

    Parameters
    ----------
    item
        The represented parabola, when it is already bound.
    start_parameter
        The finite local x-coordinate of the first displayed point. Defaults to -1.
    end_parameter
        The finite local x-coordinate of the last displayed point. Defaults to 1.
    stroke_width
        The positive stroke width in logical pixels.
    show_endpoints
        Whether to display markers at the ends of the span.
    endpoint_color
        Color of the endpoint markers. Defaults to the base color.
    endpoint_size
        The positive endpoint marker size in logical pixels.
    kwargs
        Shared scene-object settings, including color and visibility.

    Examples
    --------
    >>> from compas.scene import Scene
    >>> parabola = Parabola(1)
    >>> occurrence = Scene().add(parabola, start_parameter=-2)
    >>> occurrence.parabola is parabola
    True
    >>> occurrence.display_domain
    (-2.0, 1.0)

    """

    _conic_type = Parabola
    __scene_state_namespace__ = "compas.scene.ParabolaObject"
    __scene_state_fields__ = _UNBOUNDED_CONIC_STATE_FIELDS

    @property
    def parabola(self) -> Parabola:
        """Return the analytic parabola bound to the occurrence.

        Returns
        -------
        Parabola
            The bound parabola in item coordinates.

        Examples
        --------
        >>> parabola = Parabola(1)
        >>> ParabolaObject(parabola).parabola is parabola
        True

        """
        return self._bound_conic()
