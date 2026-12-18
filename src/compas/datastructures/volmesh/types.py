from collections.abc import Sequence
from typing import TYPE_CHECKING
from typing import Any

if TYPE_CHECKING:
    from compas.typing import RealSequence as PointLike

__all__ = ["Vertex", "Halfface", "Face", "Cell", "Edge", "AttributeDict", "FaceVertices", "CellFaces", "PointLike"]

Vertex = int
Halfface = int
Face = int
Cell = int
Edge = tuple[Vertex, Vertex]
AttributeDict = dict[str, Any]
FaceVertices = Sequence[Vertex]
CellFaces = Sequence[FaceVertices]


def __getattr__(name: str) -> object:
    """Resolve the deprecated point type at its old import path."""
    if name != "PointLike":
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

    from compas._typing_compat import PointLike
    from compas._typing_compat import _deprecated_type

    return _deprecated_type(__name__, name, "compas.typing.RealSequence", PointLike)
