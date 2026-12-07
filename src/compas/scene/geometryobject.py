"""Common authored display channels for Core geometry occurrences."""

from math import isfinite
from typing import cast

from compas.geometry import Geometry

from .sceneobject import SceneObject


def _reference_display_size(value: float) -> float:
    """Validate the length used to display finite reference geometry.

    Parameters
    ----------
    value
        The display size in scene units.

    Returns
    -------
    float
        The finite, nonnegative size.

    Examples
    --------
    >>> _reference_display_size(0)
    0.0

    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError("Size should be a number.")
    if not isfinite(value) or value < 0:
        raise ValueError("Size should be a finite, nonnegative number.")
    return float(value)


class GeometryObject(SceneObject):
    """Bind geometry to a scene occurrence with the common display settings.

    Examples
    --------
    >>> from compas.geometry import Bezier
    >>> curve = Bezier([[0, 0, 0], [1, 1, 0]])
    >>> GeometryObject(item=curve).geometry is curve
    True

    """

    @property
    def geometry(self) -> Geometry:
        """Return the bound geometry in item coordinates.

        Returns
        -------
        Geometry
            The represented geometry.

        Examples
        --------
        >>> from compas.geometry import Bezier
        >>> occurrence = GeometryObject(item=Bezier([[0, 0, 0], [1, 1, 0]]))
        >>> type(occurrence.geometry).__name__
        'Bezier'

        """
        return cast(Geometry, self.item)
