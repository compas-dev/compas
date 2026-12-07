"""Scene settings for an analytic hyperbola."""

from compas.geometry import Hyperbola

from ._unboundedconicobject import _UNBOUNDED_CONIC_STATE_FIELDS
from ._unboundedconicobject import _UnboundedConicObject


class HyperbolaObject(_UnboundedConicObject[Hyperbola]):
    """Represent a hyperbola with an editable finite display span.

    Parameters
    ----------
    item
        The represented hyperbola, when it is already bound.
    start_parameter
        The finite hyperbolic parameter of the first displayed point. Defaults to -1.
    end_parameter
        The finite hyperbolic parameter of the last displayed point. Defaults to 1.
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
    >>> hyperbola = Hyperbola(2, 1)
    >>> occurrence = Scene().add(hyperbola, start_parameter=-2)
    >>> occurrence.hyperbola is hyperbola
    True
    >>> occurrence.display_domain
    (-2.0, 1.0)

    """

    _conic_type = Hyperbola
    __scene_state_namespace__ = "compas.scene.HyperbolaObject"
    __scene_state_fields__ = _UNBOUNDED_CONIC_STATE_FIELDS

    @property
    def hyperbola(self) -> Hyperbola:
        """Return the analytic hyperbola bound to the occurrence.

        Returns
        -------
        Hyperbola
            The bound hyperbola in item coordinates.

        Examples
        --------
        >>> hyperbola = Hyperbola(2, 1)
        >>> HyperbolaObject(hyperbola).hyperbola is hyperbola
        True

        """
        return self._bound_conic()
