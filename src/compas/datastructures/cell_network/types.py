from typing import Any

from typing_extensions import TypeAlias

from compas.typing import PointLike as _PointLike

PointLike: TypeAlias = _PointLike

Vertex = int
Face = int
Cell = int
Edge = tuple[Vertex, Vertex]
AttributeDict = dict[str, Any]
