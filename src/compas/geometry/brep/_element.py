"""Shared identity and user attributes for BRep topology elements."""

from typing import Any
from typing import Union
from uuid import UUID

from compas.data import Data


class _BrepElement(Data):
    def __init__(self, name: Union[str, None] = None) -> None:
        super().__init__(name=name)
        self._attributes: dict[str, Any] = {}

    @property
    def attributes(self) -> dict[str, Any]:
        """The live attribute dictionary of this topological element.

        Edit the dictionary in place. A BRep backend can share it with other
        wrappers for the same element. Use JSON-compatible values to persist
        attributes with the owning BRep.

        """
        return self._attributes

    def _bind_attributes(self, identifier: UUID, attributes: dict[str, Any]) -> None:
        self._guid = identifier
        self._attributes = attributes
