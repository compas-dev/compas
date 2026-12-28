from __future__ import annotations

from collections.abc import Iterable
from collections.abc import Iterator
from collections.abc import Mapping
from dataclasses import replace
from types import MappingProxyType
from typing import TYPE_CHECKING
from typing import Any
from typing import Union
from typing import cast
from uuid import UUID

from typing_extensions import Self

import compas.data  # noqa: F401
import compas.datastructures  # noqa: F401
import compas.geometry  # noqa: F401
from compas.colors import Color
from compas.colors.color import ColorInput
from compas.data import Data
from compas.datastructures import Tree

from ._scenenode import SceneNode
from .annotationgroup import AnnotationGroup
from .annotations import ArrowAnnotation
from .annotations import DistanceDimension
from .annotations import TextAnnotation
from .context import detect_current_context
from .context import get_scene_operation
from .context import get_sceneobject_cls
from .exceptions import SceneItemNotBoundError
from .group import Group
from .sceneannotation import _DEFAULT_ANNOTATION_COLOR
from .sceneannotation import DimensionStyle
from .sceneannotation import DistanceDimensionLayout
from .sceneannotation import SceneAnnotation
from .sceneobject import SceneObject

if TYPE_CHECKING:
    from compas.files import GLTFDocument


class Scene(Data):
    """Backend-neutral spatial hierarchy and ordered annotations.

    Referenced data items remain independently serializable and are bound by
    GUID. Spatial scene objects belong to the hierarchy. Annotation entries
    belong to a separate collection and can be organized into named groups.
    Visualization backends provide
    context-keyed `draw` and `clear` operations without replacing durable
    scene types.

    Parameters
    ----------
    name
        Scene name.
    context
        Optional default runtime visualization context.
    item_store
        Optional external dictionary keyed by item GUID. The scene uses it directly and leaves
        unreferenced items in it. By default the scene manages its own bindings.

    Examples
    --------
    >>> from compas.geometry import Point
    >>> items = {}
    >>> scene = Scene(item_store=items)
    >>> point = Point(1, 2, 3)
    >>> occurrence = scene.add(point)
    >>> items[point.guid] is occurrence.item
    True

    """

    SCHEMA_VERSION = 11

    @property
    def __data__(self) -> dict[str, Any]:
        """Return the spatial hierarchy, annotation entries, and annotation groups."""
        return {
            "version": self.SCHEMA_VERSION,
            "name": self.name,
            "objects": [self._objects[node.object_guid] for node in self.tree.nodes],
            "hierarchy": self.root_node.__data__,
            "annotations": list(self._annotations),
            "annotation_groups": [group._to_data() for group in self._annotation_groups],
        }

    @classmethod
    def __from_data__(cls, data: dict[str, Any]) -> Self:
        """Construct the scene hierarchy and retain its bindings as references.

        Parameters
        ----------
        data
            The current scene payload with its COMPAS objects decoded.

        Returns
        -------
        Self
            The reconstructed scene.

        Examples
        --------
        >>> Scene.__from_data__(Scene("Survey").__data__).name
        'Survey'

        """
        version = data.get("version")
        if "version" in data and (type(version) is not int or version != cls.SCHEMA_VERSION):
            raise ValueError(f"Unsupported scene schema version: {version}. Use Scene.from_legacy_data to migrate supported older scenes.")
        expected = {"version", "name", "objects", "hierarchy", "annotations", "annotation_groups"}
        unknown = set(data) - expected
        if unknown:
            raise ValueError("Unknown scene fields: {}.".format(", ".join(sorted(unknown))))
        missing = expected - set(data)
        if missing:
            raise ValueError("Missing scene fields: {}.".format(", ".join(sorted(missing))))
        if not isinstance(data["name"], str):
            raise TypeError("Scene name should be a string.")
        if not isinstance(data["objects"], list) or not all(isinstance(obj, SceneObject) for obj in data["objects"]):
            raise TypeError("Scene objects should be a list of SceneObject values.")
        if not isinstance(data["annotations"], list) or not all(isinstance(entry, SceneAnnotation) for entry in data["annotations"]):
            raise TypeError("Scene annotations should be a list of SceneAnnotation values.")
        if any(entry._source_entry_version != SceneAnnotation.ENTRY_SCHEMA_VERSION for entry in data["annotations"]):
            raise ValueError(f"Scene schema version {version} requires current scene-annotation entries.")
        if any(entry.style is not None and entry.style._source_style_version != DimensionStyle.STYLE_SCHEMA_VERSION for entry in data["annotations"]):
            raise ValueError(f"Scene schema version {version} requires current dimension-style payloads.")
        objects: dict[UUID, SceneObject] = {}
        for obj in data["objects"]:
            if obj.guid in objects:
                raise ValueError(f"Duplicate scene-object GUID: {obj.guid}.")
            objects[obj.guid] = obj
        annotation_guids: set[UUID] = set()
        for entry in data["annotations"]:
            if entry.guid in annotation_guids:
                raise ValueError(f"Duplicate scene-annotation GUID: {entry.guid}.")
            if entry.guid in objects:
                raise ValueError(f"Scene GUID is shared by an object and annotation: {entry.guid}.")
            annotation_guids.add(entry.guid)
        raw_groups = data["annotation_groups"]
        if not isinstance(raw_groups, list):
            raise TypeError("Scene annotation groups should be a list.")
        root = SceneNode.__from_data__(data["hierarchy"])
        return cls(
            data["name"],
            context=None,
            _detect_context=False,
            _objects=objects,
            _root=root,
            _annotations=data["annotations"],
            _annotation_groups=tuple(AnnotationGroup._from_data(group) for group in raw_groups),
        )

    @classmethod
    def _from_legacy_tree(cls, data: dict[str, Any]) -> Self:
        """Rebuild an unversioned tree from its embedded data store.

        Parameters
        ----------
        data
            A legacy scene payload containing a root tree and bound items.

        Returns
        -------
        Self
            The rebuilt scene with its embedded data bound by GUID.

        Examples
        --------
        >>> Scene._from_legacy_tree({"name": "Survey", "root": {"settings": {}, "children": []}, "items": []}).name
        'Survey'

        """
        from ._migration import _migrate_tree_settings

        if set(data) != {"name", "root", "items"}:
            raise ValueError("An unversioned scene tree requires name, root, and items.")
        if not isinstance(data["items"], list) or not all(isinstance(item, Data) for item in data["items"]):
            raise TypeError("Unversioned scene items should be a list of COMPAS Data values.")
        items = {str(item.guid): item for item in data["items"]}
        if len(items) != len(data["items"]):
            raise ValueError("Duplicate item GUID in the unversioned scene.")
        root = data["root"]
        root_settings = dict(root["settings"])
        result = cls(data["name"], _detect_context=False)
        for attribute in ("name", "color", "opacity", "show", "transformation"):
            if attribute in root_settings:
                setattr(result.root, attribute, root_settings[attribute])
        pending: list[tuple[SceneObject, Iterator[dict[str, Any]]]] = [(result.root, iter(root["children"]))]
        while pending:
            parent, siblings = pending[-1]
            try:
                child = next(siblings)
            except StopIteration:
                pending.pop()
                continue
            settings = dict(child["settings"])
            if "item" in child:
                guid = child["item"]
                if guid not in items:
                    raise ValueError(f"An unversioned scene references missing item {guid}.")
                item = items[guid]
                object_type = get_sceneobject_cls(item)
                occurrence = result.add_object(object_type(item=item, **_migrate_tree_settings(object_type.__name__, settings)), parent=parent)
            else:
                occurrence = result.add_group(parent=parent, **settings)
            pending.append((occurrence, iter(child["children"])))
        return result

    def __init__(
        self,
        name: str = "Scene",
        context: Union[str, None] = None,
        *,
        item_store: Union[dict[UUID, Data], None] = None,
        _detect_context: bool = True,
        _objects: Union[dict[UUID, SceneObject], None] = None,
        _root: Union[SceneNode, None] = None,
        _annotations: Union[list[SceneAnnotation], None] = None,
        _annotation_groups: tuple[AnnotationGroup, ...] = (),
    ) -> None:
        super().__init__(name=name)
        self.context = context if context is not None or not _detect_context else detect_current_context()
        self._items: dict[UUID, Data] = {}
        self._owns_items = True
        self._objects: dict[UUID, SceneObject] = _objects or {}
        # How many spatial objects reference each item GUID, so that binding stays O(1).
        self._object_item_references: dict[UUID, int] = {}
        self._annotations: list[SceneAnnotation] = list(_annotations or [])
        self._annotation_index: dict[UUID, SceneAnnotation] = {}
        self._nodes: dict[UUID, SceneNode] = {}
        self._resources: dict[str, dict[UUID, tuple[Union[object, None], list[object]]]] = {}
        self.tree: Tree[SceneNode] = Tree(name=name)
        if _root is None:
            root_object = Group(name="ROOT")
            self._objects[root_object.guid] = root_object
            _root = SceneNode(root_object.guid)
        self.tree.add(_root)
        self._index_nodes()
        if set(self._objects) != set(self._nodes):
            raise ValueError("Scene objects and hierarchy references should match exactly.")
        if not isinstance(self.root, Group):
            raise ValueError("The scene root should reference a Group.")
        for obj in self._objects.values():
            obj._scene = self
            self._reference_item(obj)
        for entry in self._annotations:
            if entry.guid in self._objects or entry.guid in self._annotation_index:
                raise ValueError(f"Duplicate scene element GUID: {entry.guid}.")
            self._annotation_index[entry.guid] = entry
            entry._scene = self
        self.annotation_groups = _annotation_groups
        if item_store is not None:
            self.attach_item_store(item_store)

    def __str__(self) -> str:
        return str(self.tree)

    @property
    def root_node(self) -> SceneNode:
        """Return the hierarchy root node."""
        if self.tree.root is None:
            raise RuntimeError("The scene hierarchy has no root.")
        return self.tree.root

    @property
    def root(self) -> Group:
        """Return the stable root group."""
        return cast(Group, self._objects[self.root_node.object_guid])

    @property
    def nodes(self) -> Iterator[SceneNode]:
        """Iterate over hierarchy nodes, including the root."""
        return iter(self.tree.nodes)

    @property
    def objects(self) -> list[SceneObject]:
        """Return non-root scene objects in hierarchy order."""
        return [self._objects[node.object_guid] for node in self.tree.nodes if not node.is_root]

    @property
    def annotations(self) -> tuple[SceneAnnotation, ...]:
        """Return annotation entries in durable collection order.

        Returns
        -------
        tuple[SceneAnnotation, ...]
            The immutable ordered view of the scene annotation entries.

        """
        return tuple(self._annotations)

    @property
    def annotation_groups(self) -> tuple[AnnotationGroup, ...]:
        """Return the named groups in display order.

        Assignment replaces all groups atomically. Each member must reference
        an existing annotation entry and may belong to at most one group.

        Returns
        -------
        tuple[AnnotationGroup, ...]
            The immutable ordered group records.

        Examples
        --------
        >>> scene = Scene()
        >>> scene.annotation_groups = (AnnotationGroup("Dimensions"),)
        >>> scene.annotation_groups[0].name
        'Dimensions'

        """
        return self._annotation_groups

    @annotation_groups.setter
    def annotation_groups(self, groups: Iterable[AnnotationGroup]) -> None:
        records = tuple(groups)
        used_guids = self._objects.keys() | self._annotation_index.keys()
        members: set[UUID] = set()
        for group in records:
            if not isinstance(group, AnnotationGroup):
                raise TypeError("Expected an AnnotationGroup.")
            if group.guid in used_guids:
                raise ValueError(f"Duplicate scene element GUID: {group.guid}.")
            used_guids.add(group.guid)
            for guid in group.members:
                if guid not in self._annotation_index:
                    raise ValueError(f"Annotation group member {guid} does not belong to the scene.")
                if guid in members:
                    raise ValueError(f"Annotation {guid} belongs to multiple groups.")
                members.add(guid)
        self._annotation_groups = records

    @property
    def visible_annotations(self) -> tuple[SceneAnnotation, ...]:
        """Return entries whose own visibility and group visibility allow drawing.

        Returns
        -------
        tuple[SceneAnnotation, ...]
            Visible entries in the scene's annotation order.

        Examples
        --------
        >>> scene = Scene()
        >>> label = scene.add_annotation(TextAnnotation("North", (0, 0, 0)))
        >>> scene.annotation_groups = (AnnotationGroup("Notes", (label.guid,), show=False),)
        >>> len(scene.visible_annotations)
        0

        """
        hidden = {guid for group in self._annotation_groups if not group.show for guid in group.members}
        return tuple(entry for entry in self._annotations if entry.show and entry.guid not in hidden)

    @property
    def item_store(self) -> Mapping[UUID, Data]:
        """Return a read-only view of the active item store.

        An external store can also contain items that have no occurrence in this scene.

        Returns
        -------
        Mapping[UUID, Data]
            The items keyed by GUID.

        Examples
        --------
        >>> scene = Scene()
        >>> scene.item_store == {}
        True

        """
        return MappingProxyType(self._items)

    @property
    def object_store(self) -> Mapping[UUID, SceneObject]:
        """Return read-only durable scene-object storage."""
        return MappingProxyType(self._objects)

    @classmethod
    def from_gltf(cls, document: "GLTFDocument", scene_key: Union[int, None] = None) -> Self:
        """Construct a scene from a glTF document."""
        from compas.files.gltf.gltf_conversions import gltf_to_scene

        return gltf_to_scene(document, scene_key, scene_type=cls)

    @classmethod
    def from_legacy_data(cls, data: dict[str, Any], *, item_store: Union[dict[UUID, Data], None] = None) -> Self:
        """Migrate a saved scene into the current schema.

        Parameters
        ----------
        data
            A Scene payload or COMPAS JSON envelope read with `json.load` or
            `json.loads` from the standard library. Supported older formats
            include schemas 4 through 10 and the unversioned embedded tree.
        item_store
            Optional external items keyed by GUID. Supply the store to upgrade
            generic shape occurrences that reference independently saved boxes.
            The returned scene shares the store.

        Returns
        -------
        Self
            The reconstructed scene. References to independently saved items
            remain unresolved until their items are supplied.

        Examples
        --------
        >>> import json
        >>> saved = json.loads(Scene("Survey").to_jsonstring())
        >>> saved["data"]["version"] = 10
        >>> Scene.from_legacy_data(saved).name
        'Survey'

        """
        from ._migration import _decode_scene_migration

        envelope: dict[str, Any] = data if "dtype" in data else {"data": data}
        payload = envelope["data"]
        if not isinstance(payload, dict):
            raise TypeError("Scene data should be a dictionary.")
        decoded = _decode_scene_migration(payload, cls.SCHEMA_VERSION)
        root = decoded.get("root")
        guid = envelope.get("guid")
        name = envelope.get("name")
        if "version" not in decoded and isinstance(root, dict) and "settings" in root:
            scene = cls._from_legacy_tree(decoded)
            if guid is not None:
                scene._guid = UUID(guid)
            if name is not None:
                scene.name = name
        else:
            scene = cls.__jsonload__(decoded, guid=guid, name=name)
        if item_store is not None:
            if payload.get("version") in {None, 4, 5, 6, 7, 8}:
                scene._restore_legacy_boxes(item_store)
            scene.attach_item_store(item_store)
        return scene

    def to_gltf(self) -> "GLTFDocument":
        """Convert the scene to a glTF document."""
        from compas.files.gltf.gltf_conversions import scene_to_gltf

        return scene_to_gltf(self)

    def attach_item_store(self, item_store: Union[dict[UUID, Data], None] = None) -> dict[UUID, Data]:
        """Give a document or another caller responsibility for item lifetime.

        Existing items are reused by identity and merged into the supplied dictionary.
        Existing references may resolve to items already present in that dictionary.
        The scene shares the dictionary and leaves item removal to its owner.

        Parameters
        ----------
        item_store
            The external dictionary. Omit it to hand over the scene's existing
            dictionary or get back the external dictionary already attached.

        Returns
        -------
        dict[UUID, Data]
            The actual dictionary now shared with the caller.

        Raises
        ------
        ValueError
            If a different external dictionary is already attached, an item GUID
            collides with a distinct item, or an annotation's presentation is invalid.
        TypeError
            If a reference resolves to an item from the wrong scene domain.

        Examples
        --------
        >>> from compas.geometry import Point
        >>> scene = Scene()
        >>> point = Point(1, 2, 3)
        >>> occurrence = scene.add(point)
        >>> items = scene.attach_item_store()
        >>> scene.remove(occurrence)
        >>> items[point.guid] is point
        True

        """
        if not self._owns_items and item_store is not None and item_store is not self._items:
            raise ValueError("The scene already uses a different external item store.")
        if item_store is not None and item_store is not self._items:
            for guid, item in self._items.items():
                if guid in item_store and item_store[guid] is not item:
                    raise ValueError(f"A different data item with GUID {guid} is already bound.")
            for obj in self._objects.values():
                guid = obj.item_guid
                if guid is not None and guid in item_store:
                    self._validate_spatial_binding(item_store[guid])
            entries = [(entry, item_store[entry.item_guid]) for entry in self._annotations if entry.item_guid in item_store]
            for entry, item in entries:
                self._validate_annotation_binding(entry, item)
            item_store.update(self._items)
            self._items = item_store
            for entry, item in entries:
                self._normalize_annotation_presentation(entry, item)
        self._owns_items = False
        return self._items

    def bind(self, item: Data) -> None:
        """Bind an independently loaded item to every matching scene reference.

        Spatial objects and annotation entries resolve items through the same
        GUID-indexed runtime store. Annotation entries additionally verify that
        the item is supported and that any durable style matches its type.

        Parameters
        ----------
        item
            Independently loaded data item referenced by the scene.

        Raises
        ------
        KeyError
            If no spatial object or annotation entry references the item GUID.
        TypeError
            If an annotation item is referenced from the spatial hierarchy, or
            an annotation entry references a non-annotation item.
        ValueError
            If a different item with the same GUID is already bound, or a
            dimension style is attached to an unsupported annotation type.

        """
        entries = [entry for entry in self._annotations if entry.item_guid == item.guid]
        spatial = item.guid in self._object_item_references
        if not spatial and not entries:
            raise KeyError(f"Scene does not reference item {item.guid}.")
        existing = self._items.get(item.guid)
        if existing is not None and existing is not item:
            raise ValueError(f"A different data item with GUID {item.guid} is already bound.")
        if spatial:
            self._validate_spatial_binding(item)
        for entry in entries:
            self._validate_annotation_binding(entry, item)
        self._items[item.guid] = item
        for entry in entries:
            self._normalize_annotation_presentation(entry, item)

    def bind_many(self, items: Iterable[Data]) -> None:
        """Bind multiple independently loaded items atomically.

        Validation covers both spatial-object and annotation-entry references.
        Bindings and presentation updates are applied after all items are validated.

        Parameters
        ----------
        items
            Independently loaded data items referenced by the scene.

        Raises
        ------
        KeyError
            If any item GUID is not referenced by the scene.
        TypeError
            If any item is referenced from the wrong scene domain.
        ValueError
            If a different item with the same GUID is already bound, or an
            annotation style is incompatible with its item.

        """
        staged: dict[UUID, Data] = {}
        references = self._referenced_item_guids()
        annotation_items: list[tuple[SceneAnnotation, Data]] = []
        for item in items:
            if item.guid not in references:
                raise KeyError(f"Scene does not reference item {item.guid}.")
            existing = staged.get(item.guid, self._items.get(item.guid))
            if existing is not None and existing is not item:
                raise ValueError(f"A different data item with GUID {item.guid} is already bound.")
            if item.guid in self._object_item_references:
                self._validate_spatial_binding(item)
            for entry in self._annotations:
                if entry.item_guid == item.guid:
                    self._validate_annotation_binding(entry, item)
                    annotation_items.append((entry, item))
            staged[item.guid] = item
        self._items.update(staged)
        for entry, item in annotation_items:
            self._normalize_annotation_presentation(entry, item)

    def item(self, guid: UUID, *, object_guid: Union[UUID, None] = None) -> Data:
        """Return a bound item or raise a precise unresolved-reference error."""
        try:
            return self._items[guid]
        except KeyError:
            raise SceneItemNotBoundError(object_guid or "unknown", guid) from None

    def object(self, reference: Union[SceneNode, UUID]) -> SceneObject:
        """Return a stable scene object by node or GUID."""
        guid = reference.object_guid if isinstance(reference, SceneNode) else reference
        return self._objects[guid]

    def annotation(self, guid: UUID) -> SceneAnnotation:
        """Return a scene annotation by its stable entry GUID.

        Parameters
        ----------
        guid
            Annotation-entry GUID.

        Returns
        -------
        SceneAnnotation
            The matching durable annotation entry.

        Raises
        ------
        KeyError
            If the scene has no annotation with the given GUID.

        """
        return self._annotation_index[guid]

    def node(self, object_guid: UUID) -> SceneNode:
        """Return the hierarchy node for a scene-object GUID."""
        return self._nodes[object_guid]

    def add(self, item: Data, parent: Union[SceneObject, SceneNode, None] = None, **kwargs: Any) -> SceneObject:
        """Create and attach the stable semantic scene object for an item."""
        if isinstance(item, (TextAnnotation, ArrowAnnotation, DistanceDimension)):
            raise TypeError("Annotations must be added with Scene.add_annotation().")
        if not isinstance(item, Data):
            raise TypeError("Scene.add expects a Data item. Use add_object for an existing scene object.")
        sceneobject_type = get_sceneobject_cls(item)
        return self.add_branch(sceneobject_type(item=item, **kwargs), parent=parent)

    def add_branch(
        self,
        sceneobject: SceneObject,
        parent: Union[SceneObject, SceneNode, None] = None,
    ) -> SceneObject:
        """Attach a new occurrence and its generated children as a branch.

        Parameters
        ----------
        sceneobject
            The detached root of the branch to generate.
        parent
            The destination parent. Defaults to the scene root.

        Returns
        -------
        SceneObject
            The attached branch root.

        """
        children = tuple(sceneobject.create_child_objects())
        if not children:
            return self.add_object(sceneobject, parent=parent)
        root_guid = sceneobject.item_guid
        introduced = {root_guid} if root_guid is not None and root_guid not in self._items else set()
        self.add_object(sceneobject, parent=parent)
        attached = {sceneobject}
        try:
            for child, owner in children:
                if owner not in attached:
                    raise ValueError("A generated child must reference an earlier parent in the same branch.")
                if child.item_guid is not None and child.item_guid not in self._items:
                    introduced.add(child.item_guid)
                self.add_object(child, parent=owner)
                attached.add(child)
        except Exception:
            self.remove(sceneobject)
            for guid in introduced:
                self._items.pop(guid, None)
            raise
        return sceneobject

    def add_object(
        self,
        sceneobject: SceneObject,
        parent: Union[SceneObject, SceneNode, None] = None,
        *,
        index: Union[int, None] = None,
    ) -> SceneObject:
        """Attach an existing scene object and bind its item when available.

        Parameters
        ----------
        sceneobject
            Detached object to attach.
        parent
            Parent object or node. Defaults to the root group.
        index
            Position among the parent's children using `list.insert` semantics.
            By default, append.

        Returns
        -------
        SceneObject
            The same object attached to this scene.

        """
        if not isinstance(sceneobject, SceneObject):
            raise TypeError("Expected a SceneObject.")
        item = sceneobject._item
        if item is None and sceneobject.item_guid is not None:
            item = self._items.get(sceneobject.item_guid)
        if item is not None:
            self._validate_spatial_binding(item)
        if sceneobject.scene is not None:
            raise ValueError("The scene object already belongs to a scene.")
        if sceneobject.guid in self._objects or sceneobject.guid in self._annotation_index or any(group.guid == sceneobject.guid for group in self._annotation_groups):
            raise ValueError(f"Scene object {sceneobject.guid} is already stored.")
        parent_node = self._parent_node(parent)
        node = SceneNode(sceneobject.guid)
        self.tree.add(node, parent=parent_node, index=index)
        self._nodes[sceneobject.guid] = node
        self._objects[sceneobject.guid] = sceneobject
        # Binding requires an existing scene reference. Register it first,
        # then undo the attachment if the item cannot be bound.
        self._reference_item(sceneobject)
        sceneobject._scene = self
        if sceneobject.item_guid is not None and sceneobject._item is not None:
            try:
                self.bind(sceneobject._item)
            except Exception:
                self.tree.remove(node)
                del self._nodes[sceneobject.guid]
                del self._objects[sceneobject.guid]
                self._unreference_item(sceneobject)
                sceneobject._scene = None
                raise
        return sceneobject

    def add_reference(
        self,
        item_guid: UUID,
        *,
        name: str,
        parent: Union[SceneObject, SceneNode, None] = None,
        object_type: type[SceneObject] = SceneObject,
        **kwargs: Any,
    ) -> SceneObject:
        """Create a scene object that resolves its item by GUID.

        Parameters
        ----------
        item_guid
            Identifier in the item store.
        name
            The occurrence name.
        parent
            Parent object or node. Defaults to the root group.
        object_type
            The scene-object class constructed for the reference.
        **kwargs
            Presentation settings passed to the scene-object constructor.

        Returns
        -------
        SceneObject
            The attached occurrence, which can resolve as soon as its item is available.

        Examples
        --------
        >>> from compas.geometry import Point
        >>> point = Point(1, 2, 3)
        >>> scene = Scene(item_store={point.guid: point})
        >>> scene.add_reference(point.guid, name="Marker").item is point
        True

        """
        return self.add_object(object_type(item_guid=item_guid, name=name, **kwargs), parent=parent)

    def add_group(self, name: str, parent: Union[SceneObject, SceneNode, None] = None, **kwargs: Any) -> Group:
        """Create and attach a stable group object."""
        return cast(Group, self.add_object(Group(name=name, **kwargs), parent=parent))

    def add_annotation_group(self, name: str, members: Iterable[UUID] = (), *, show: bool = True) -> AnnotationGroup:
        """Append a named group for existing annotation entries.

        Parameters
        ----------
        name
            The group's display name.
        members
            Stable GUIDs of ungrouped annotation entries.
        show
            Whether the group allows its members to be displayed.

        Returns
        -------
        AnnotationGroup
            The new group record.

        Examples
        --------
        >>> scene = Scene()
        >>> label = scene.add_annotation(TextAnnotation("North", (0, 0, 0)))
        >>> scene.add_annotation_group("Notes", [label.guid]).members == (label.guid,)
        True

        """
        group = AnnotationGroup(name, tuple(members), show)
        self.annotation_groups = (*self.annotation_groups, group)
        return group

    def add_annotation(
        self,
        item: Union[TextAnnotation, ArrowAnnotation, DistanceDimension],
        *,
        name: Union[str, None] = None,
        show: bool = True,
        style: Union[DimensionStyle, None] = None,
        layout: Union[DistanceDimensionLayout, None] = None,
        color: ColorInput = _DEFAULT_ANNOTATION_COLOR,
        label_background: Union[Color, None] = None,
        label_background_padding: float = 2.0,
    ) -> SceneAnnotation:
        """Create and attach one annotation entry.

        Parameters
        ----------
        item
            Independently serializable annotation data.
        name
            Entry name.
        show
            Whether the annotation is visible.
        style
            Optional distance-dimension style. Distance entries receive a
            default style when omitted.
        layout
            Optional distance-dimension world-space layout. Distance entries
            receive a zero-offset layout when omitted.
        color
            Text or arrow color. Defaults to magenta. None uses the renderer's foreground.
        label_background
            Optional background color for text-bearing annotation labels.
        label_background_padding
            Nonnegative logical-pixel padding around label glyph bounds.

        Returns
        -------
        SceneAnnotation
            The attached durable annotation entry.

        Raises
        ------
        TypeError
            If the item, visibility, or style has the wrong type.
        ValueError
            If the style is incompatible with the annotation item.

        """
        return self.add_annotation_entry(
            SceneAnnotation(
                item,
                name=name,
                show=show,
                style=style,
                layout=layout,
                color=color,
                label_background=label_background,
                label_background_padding=label_background_padding,
            )
        )

    def add_annotation_entry(self, entry: SceneAnnotation) -> SceneAnnotation:
        """Attach an existing detached annotation entry.

        Parameters
        ----------
        entry
            Detached annotation entry to attach without copying.

        Returns
        -------
        SceneAnnotation
            The same attached entry.

        Raises
        ------
        TypeError
            If `entry` is not a `SceneAnnotation`, or its resolved item belongs
            to the spatial hierarchy.
        ValueError
            If the entry already belongs to a scene, its GUID collides with
            another scene element, or its style is incompatible with its item.

        """
        if not isinstance(entry, SceneAnnotation):
            raise TypeError("Expected a SceneAnnotation.")
        if entry.scene is not None:
            raise ValueError("The scene annotation already belongs to a scene.")
        if entry.guid in self._objects or entry.guid in self._annotation_index or any(group.guid == entry.guid for group in self._annotation_groups):
            raise ValueError(f"Scene annotation {entry.guid} is already stored.")
        bound_item = entry._item or self._items.get(entry.item_guid)
        if bound_item is not None:
            self._validate_annotation_binding(entry, bound_item)
        self._annotations.append(entry)
        self._annotation_index[entry.guid] = entry
        entry._scene = self
        if entry._item is not None:
            try:
                self.bind(entry._item)
            except Exception:
                self._annotations.remove(entry)
                del self._annotation_index[entry.guid]
                entry._scene = None
                raise
        elif bound_item is not None:
            self._normalize_annotation_presentation(entry, bound_item)
        return entry

    def add_annotation_reference(
        self,
        item_guid: UUID,
        *,
        name: str,
        show: bool = True,
        style: Union[DimensionStyle, None] = None,
        layout: Union[DistanceDimensionLayout, None] = None,
        color: ColorInput = _DEFAULT_ANNOTATION_COLOR,
        label_background: Union[Color, None] = None,
        label_background_padding: float = 2.0,
    ) -> SceneAnnotation:
        """Create and attach an unresolved annotation entry.

        Parameters
        ----------
        item_guid
            GUID of the independently stored annotation item.
        name
            Entry name available before the item is bound.
        show
            Whether the annotation is visible.
        style
            Optional distance-dimension style. A reference with no style stays
            unstyled until binding identifies a distance dimension.
        layout
            Optional distance-dimension layout. A reference with no layout
            stays unset until binding identifies a distance dimension.
        color
            Text or arrow color. Defaults to magenta. None uses the renderer's foreground.
        label_background
            Optional background color for a text-bearing annotation reference.
        label_background_padding
            Nonnegative logical-pixel padding around label glyph bounds.

        Returns
        -------
        SceneAnnotation
            The attached unresolved entry.

        Raises
        ------
        TypeError
            If the item GUID, visibility, or style has the wrong type.
        ValueError
            If the generated entry GUID collides with another scene element.

        """
        return self.add_annotation_entry(
            SceneAnnotation(
                item_guid=item_guid,
                name=name,
                show=show,
                style=style,
                layout=layout,
                color=color,
                label_background=label_background,
                label_background_padding=label_background_padding,
            )
        )

    def remove(self, sceneobject: Union[SceneObject, SceneNode]) -> None:
        """Remove an object hierarchy while preserving stable object identity."""
        node = sceneobject if isinstance(sceneobject, SceneNode) else self.node(sceneobject.guid)
        if node.object_guid not in self._nodes:
            raise ValueError("The scene object does not belong to this scene.")
        if node.is_root:
            raise ValueError("The root group cannot be removed.")
        removed_nodes = list(node.traverse())
        for removed_node in removed_nodes:
            obj = self._objects[removed_node.object_guid]
            for context_name, resources in tuple(self._resources.items()):
                if obj.guid in resources:
                    self.clear_object(obj, context=context_name)
        self.tree.remove(node)
        for removed_node in removed_nodes:
            obj = self._objects.pop(removed_node.object_guid)
            self._unreference_item(obj)
            self._nodes.pop(removed_node.object_guid)
            obj._item = self._items.get(obj.item_guid) if obj.item_guid is not None else None
            obj._scene = None
        self._prune_items()

    def remove_annotation(self, entry: Union[SceneAnnotation, UUID]) -> None:
        """Remove an annotation entry while preserving its identity and state.

        Membership and runtime resources are cleared. A standalone scene releases an
        unused binding. An external store retains the annotation item.

        Parameters
        ----------
        entry
            Attached annotation entry or its stable GUID.

        Raises
        ------
        KeyError
            If a supplied GUID does not identify an annotation in this scene.
        ValueError
            If a supplied entry does not belong to this scene.

        """
        annotation = self.annotation(entry) if isinstance(entry, UUID) else entry
        if annotation.scene is not self or annotation.guid not in self._annotation_index:
            raise ValueError("The scene annotation does not belong to this scene.")
        for context_name, resources in tuple(self._resources.items()):
            if annotation.guid in resources:
                self.clear_annotation(annotation, context=context_name)
        self._annotations.remove(annotation)
        del self._annotation_index[annotation.guid]
        self._annotation_groups = tuple(
            replace(group, members=tuple(guid for guid in group.members if guid != annotation.guid)) if annotation.guid in group.members else group
            for group in self._annotation_groups
        )
        annotation._item = cast(
            Union[TextAnnotation, ArrowAnnotation, DistanceDimension, None],
            self._items.get(annotation.item_guid),
        )
        annotation._scene = None
        self._prune_items()

    def replace_item(self, sceneobject: SceneObject, item: Data) -> None:
        """Replace an attached scene object's item while preserving its placement."""
        if sceneobject.scene is not self:
            raise ValueError("The scene object does not belong to this scene.")
        self._validate_spatial_binding(item)
        existing = self._items.get(item.guid)
        if existing is not None and existing is not item:
            raise ValueError("A different data item with the same GUID is already bound.")
        old_guid = sceneobject.item_guid
        self._unreference_item(sceneobject)
        sceneobject._item_guid = item.guid
        self._reference_item(sceneobject)
        sceneobject._item = item
        self._items[item.guid] = item
        sceneobject.invalidate()
        if old_guid is not None:
            self._prune_items()

    def draw_object(self, sceneobject: SceneObject, context: Union[str, None] = None, runtime: Union[object, None] = None) -> list[object]:
        """Draw an object attached to this scene through a registered operation."""
        if sceneobject.scene is not self:
            raise ValueError("The scene object does not belong to this scene.")
        context_name = self._context_name(context)
        if sceneobject.guid in self._resources.get(context_name, {}):
            self.clear_object(sceneobject, context=context_name)
        implementation = get_scene_operation(context_name, type(sceneobject), "draw")
        result = implementation(self, sceneobject, runtime)
        handles = list(result or [])
        # Cleanup may need the runtime that created the drawing, even when
        # the caller supplies no runtime or the handler returns no handles.
        self._resources.setdefault(context_name, {})[sceneobject.guid] = (runtime, handles)
        return handles

    def clear_object(self, sceneobject: SceneObject, context: Union[str, None] = None, runtime: Union[object, None] = None) -> None:
        """Clear transient context resources of an object attached to this scene."""
        if sceneobject.scene is not self:
            raise ValueError("The scene object does not belong to this scene.")
        context_name = self._context_name(context)
        stored_runtime, resources = self._resources.get(context_name, {}).get(sceneobject.guid, (runtime, []))
        implementation = get_scene_operation(context_name, type(sceneobject), "clear")
        implementation(self, sceneobject, runtime if runtime is not None else stored_runtime, tuple(resources))
        self._resources.get(context_name, {}).pop(sceneobject.guid, None)

    def draw_annotation(self, entry: SceneAnnotation, context: Union[str, None] = None, runtime: Union[object, None] = None) -> list[object]:
        """Draw one annotation entry through a registered operation.

        Parameters
        ----------
        entry
            Attached annotation entry to draw.
        context
            Visualization context. The scene default is used when omitted.
        runtime
            Optional context-specific runtime object.

        Returns
        -------
        list[object]
            Backend-specific runtime handles.

        Raises
        ------
        ValueError
            If the entry does not belong to this scene or no unambiguous
            visualization context is available.
        SceneOperationNotRegisteredError
            If the selected context has no compatible draw operation.

        """
        if entry.scene is not self:
            raise ValueError("The scene annotation does not belong to this scene.")
        context_name = self._context_name(context)
        if entry.guid in self._resources.get(context_name, {}):
            self.clear_annotation(entry, context=context_name)
        implementation = get_scene_operation(context_name, type(entry), "draw")
        result = implementation(self, entry, runtime)
        handles = list(result or [])
        self._resources.setdefault(context_name, {})[entry.guid] = (runtime, handles)
        return handles

    def clear_annotation(self, entry: SceneAnnotation, context: Union[str, None] = None, runtime: Union[object, None] = None) -> None:
        """Clear one annotation entry's transient context resources.

        Parameters
        ----------
        entry
            Attached annotation entry whose resources should be cleared.
        context
            Visualization context. The scene default is used when omitted.
        runtime
            Optional context-specific runtime object overriding the stored
            runtime.

        Raises
        ------
        ValueError
            If the entry does not belong to this scene or no unambiguous
            visualization context is available.
        SceneOperationNotRegisteredError
            If the selected context has no compatible clear operation.

        """
        if entry.scene is not self:
            raise ValueError("The scene annotation does not belong to this scene.")
        context_name = self._context_name(context)
        stored_runtime, resources = self._resources.get(context_name, {}).get(entry.guid, (runtime, []))
        implementation = get_scene_operation(context_name, type(entry), "clear")
        implementation(self, entry, runtime if runtime is not None else stored_runtime, tuple(resources))
        self._resources.get(context_name, {}).pop(entry.guid, None)

    def draw(self, context: Union[str, None] = None, runtime: Union[object, None] = None) -> list[object]:
        """Draw spatial objects visible through their ancestors and visible annotations.

        Clear resources in this context for objects or annotations that become hidden.

        Parameters
        ----------
        context
            Visualization context. The scene default is used when omitted.
        runtime
            Optional context-specific runtime passed to each handler.

        Returns
        -------
        list[object]
            The backend-specific results in drawing order.

        """
        context_name = self._context_name(context)
        resources = self._resources.get(context_name, {})
        drawn: list[object] = []
        for sceneobject in self.objects:
            if sceneobject.show and all(parent.show for parent in sceneobject.ancestors):
                drawn.extend(self.draw_object(sceneobject, context=context_name, runtime=runtime))
            elif sceneobject.guid in resources:
                self.clear_object(sceneobject, context=context_name)
        visible_annotations = {entry.guid for entry in self.visible_annotations}
        for entry in self.annotations:
            if entry.guid in visible_annotations:
                drawn.extend(self.draw_annotation(entry, context=context_name, runtime=runtime))
            elif entry.guid in resources:
                self.clear_annotation(entry, context=context_name)
        return drawn

    def clear(self, clear_scene: bool = True, clear_context: bool = True, context: Union[str, None] = None, runtime: Union[object, None] = None) -> None:
        """Clear durable scene content and annotation groups, transient resources, or both."""
        if clear_context:
            contexts = [context] if context is not None else ([self.context] if self.context is not None else list(self._resources))
            for context_name in contexts:
                for sceneobject in tuple(self.objects):
                    if sceneobject.guid in self._resources.get(context_name, {}):
                        self.clear_object(sceneobject, context=context_name, runtime=runtime)
                for entry in self.annotations:
                    if entry.guid in self._resources.get(context_name, {}):
                        self.clear_annotation(entry, context=context_name, runtime=runtime)
        if clear_scene:
            self._annotation_groups = ()
            for child in tuple(self.root_node.children):
                self.remove(child)
            for entry in self.annotations:
                self.remove_annotation(entry)

    def redraw(self, context: Union[str, None] = None, runtime: Union[object, None] = None) -> None:
        """Clear transient resources and draw the durable scene again."""
        self.clear(clear_scene=False, clear_context=True, context=context, runtime=runtime)
        self.draw(context=context, runtime=runtime)

    def find_node_by_name(self, name: str) -> Union[SceneNode, None]:
        """Find the first hierarchy node whose scene object has a name."""
        return next((node for node in self.tree.nodes if not node.is_root and self.object(node).name == name), None)

    def find_by_name(self, name: str) -> Union[SceneObject, None]:
        """Find the first scene object with a name."""
        node = self.find_node_by_name(name)
        return self.object(node) if node is not None else None

    def find_by_itemtype(self, itemtype: type[Data]) -> Union[SceneObject, None]:
        """Find the first resolved object representing an item type."""
        return next((obj for obj in self.objects if obj.item_guid in self._items and isinstance(obj.item, itemtype)), None)

    def find_all_by_itemtype(self, itemtype: type[Data]) -> list[SceneObject]:
        """Find all resolved objects representing an item type."""
        return [obj for obj in self.objects if obj.item_guid in self._items and isinstance(obj.item, itemtype)]

    def _index_nodes(self) -> None:
        indexed: dict[UUID, SceneNode] = {}
        for node in self.tree.nodes:
            if node.object_guid in indexed:
                raise ValueError(f"Scene object {node.object_guid} appears more than once in the hierarchy.")
            indexed[node.object_guid] = node
        self._nodes = indexed

    def _parent_node(self, parent: Union[SceneObject, SceneNode, None]) -> SceneNode:
        if parent is None:
            return self.root_node
        node = self.node(parent.guid) if isinstance(parent, SceneObject) else parent
        if node.object_guid not in self._nodes:
            raise ValueError("The parent does not belong to this scene.")
        return node

    def _restore_legacy_boxes(self, items: Mapping[UUID, Data]) -> None:
        """Replace legacy generic box occurrences while preserving their GUIDs."""
        from compas.geometry import Box

        from .boxobject import BoxObject
        from .shapeobject import ShapeObject

        for guid, previous in self._objects.items():
            if type(previous) is ShapeObject and previous.item_guid is not None and isinstance(items.get(previous.item_guid), Box):
                occurrence = BoxObject._from_shape(previous)
                occurrence._scene = self
                self._objects[guid] = occurrence
                previous._scene = None

    def _referenced_item_guids(self) -> set[UUID]:
        return set(self._object_item_references) | {entry.item_guid for entry in self._annotations}

    def _reference_item(self, obj: SceneObject) -> None:
        if obj.item_guid is not None:
            self._object_item_references[obj.item_guid] = self._object_item_references.get(obj.item_guid, 0) + 1

    def _unreference_item(self, obj: SceneObject) -> None:
        if obj.item_guid is not None:
            count = self._object_item_references[obj.item_guid] - 1
            if count:
                self._object_item_references[obj.item_guid] = count
            else:
                del self._object_item_references[obj.item_guid]

    def _prune_items(self) -> None:
        """Release unused bindings from a scene-managed item store.

        Examples
        --------
        >>> Scene()._prune_items()

        """
        if not self._owns_items:
            return
        for guid in set(self._items) - self._referenced_item_guids():
            del self._items[guid]

    def _context_name(self, context: Union[str, None]) -> str:
        context_name = context or self.context or detect_current_context()
        if context_name is None:
            raise ValueError("No unambiguous visualization context is available.")
        return context_name

    @staticmethod
    def _validate_annotation_binding(entry: SceneAnnotation, item: Data) -> None:
        if not isinstance(item, (TextAnnotation, ArrowAnnotation, DistanceDimension)):
            raise TypeError("A scene-annotation item should be a TextAnnotation, ArrowAnnotation, or DistanceDimension.")
        if entry.style is not None and not isinstance(item, DistanceDimension):
            raise ValueError("DimensionStyle is supported only for DistanceDimension entries.")
        if entry.layout is not None and not isinstance(item, DistanceDimension):
            raise ValueError("DistanceDimensionLayout is supported only for DistanceDimension entries.")
        if isinstance(item, ArrowAnnotation) and (entry.label_background is not None or entry.label_background_padding != 2.0):
            raise ValueError("ArrowAnnotation entries accept only default label-background presentation.")

    @staticmethod
    def _normalize_annotation_presentation(entry: SceneAnnotation, item: Data) -> None:
        if isinstance(item, DistanceDimension) and entry.style is None:
            entry.style = DimensionStyle()
        if isinstance(item, DistanceDimension) and entry.layout is None:
            entry.layout = DistanceDimensionLayout()

    @staticmethod
    def _validate_spatial_binding(item: Data) -> None:
        if isinstance(item, (TextAnnotation, ArrowAnnotation, DistanceDimension)):
            raise TypeError("Annotation items belong in Scene.annotations, not the spatial hierarchy.")
