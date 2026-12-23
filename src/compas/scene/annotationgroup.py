"""Semantic groups of scene annotation entries."""

from dataclasses import dataclass
from dataclasses import field
from typing import Any
from uuid import UUID
from uuid import uuid4


@dataclass(frozen=True)
class AnnotationGroup:
    """Organize scene annotations and control their visibility as a group.

    A group references annotation-entry GUIDs in one scene. Scene entries keep
    their own visibility, anchors, and order. A group can be empty.

    Parameters
    ----------
    name
        Display name for the group.
    members
        GUIDs of the annotation entries in the group.
    show
        Whether visible members of this group can be drawn.
    guid
        Stable identity of the group. Defaults to a new GUID.

    Examples
    --------
    >>> from compas.scene import Scene, TextAnnotation
    >>> scene = Scene()
    >>> entry = scene.add_annotation(TextAnnotation("Section A–A", (0, 0, 0)))
    >>> group = AnnotationGroup("Section A–A", (entry.guid,), show=False)
    >>> scene.annotation_groups = (group,)
    >>> scene.visible_annotations
    ()

    """

    name: str
    members: tuple[UUID, ...] = ()
    show: bool = True
    guid: UUID = field(default_factory=uuid4)

    def __post_init__(self) -> None:
        """Validate the group record before it can be used by a scene.

        Examples
        --------
        >>> AnnotationGroup("Survey", show=False).members
        ()

        """
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("An annotation group requires a nonempty name.")
        if not isinstance(self.show, bool):
            raise TypeError("Annotation group visibility should be a boolean.")
        if not isinstance(self.guid, UUID):
            raise TypeError("Annotation group GUID should be a UUID.")
        if not isinstance(self.members, tuple) or not all(isinstance(member, UUID) for member in self.members):
            raise TypeError("Annotation group members should be a tuple of UUIDs.")
        if len(self.members) != len(set(self.members)):
            raise ValueError("An annotation group cannot contain duplicate members.")

    def _to_data(self) -> dict[str, Any]:
        """Encode the group as part of a scene's JSON payload.

        Returns
        -------
        dict[str, Any]
            The group fields and serialized GUID references.

        Examples
        --------
        >>> AnnotationGroup("Survey")._to_data()["members"]
        []

        """
        return {"guid": str(self.guid), "name": self.name, "show": self.show, "members": [str(member) for member in self.members]}

    @classmethod
    def _from_data(cls, data: dict[str, Any]) -> "AnnotationGroup":
        """Decode one group record from a scene's JSON payload.

        Parameters
        ----------
        data
            The group fields with their serialized GUID references.

        Returns
        -------
        AnnotationGroup
            The reconstructed group.

        Examples
        --------
        >>> group = AnnotationGroup("Survey")
        >>> AnnotationGroup._from_data(group._to_data()) == group
        True

        """
        if not isinstance(data, dict) or set(data) != {"guid", "name", "show", "members"} or not isinstance(data["members"], list):
            raise ValueError("Invalid annotation group record.")
        return cls(data["name"], tuple(UUID(member) for member in data["members"]), data["show"], UUID(data["guid"]))
