"""Common scene-object state and editable settings."""

from collections.abc import Callable
from collections.abc import Iterator
from collections.abc import Mapping
from dataclasses import dataclass
from functools import reduce
from math import isfinite
from operator import mul
from types import MappingProxyType
from typing import Any
from typing import ClassVar
from typing import Generic
from typing import Literal
from typing import TypeVar
from typing import Union
from typing import cast
from uuid import UUID

from typing_extensions import Self
from typing_extensions import TypeAlias

from compas.colors import Color
from compas.data import Data
from compas.geometry import Frame
from compas.geometry import Transformation

from .descriptors.color import ColorAttribute
from .descriptors.colordict import ColorDictAttribute
from .exceptions import SceneItemNotBoundError
from .exceptions import SceneStateError

_MISSING = object()
_DEFAULT_BASE_COLOR = "#AAB8C8"


OwnerT = TypeVar("OwnerT")

SceneAttributeUpdate: TypeAlias = Callable[[OwnerT, object], None]
_SceneAttributeUpdate: TypeAlias = Callable[[Any, object], None]


def _visibility(value: object) -> bool:
    """Validate the on/off state for a selected component set.

    Parameters
    ----------
    value
        The requested visibility.

    Returns
    -------
    bool
        The validated visibility value.

    Examples
    --------
    >>> _visibility(True)
    True

    """
    if not isinstance(value, bool):
        raise TypeError("Component visibility requires a boolean. Supply component keys separately.")
    return value


def _positive_display_size(value: float, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{label} should be a number.")
    if not isfinite(value) or value <= 0:
        raise ValueError(f"{label} should be a positive finite number.")
    return float(value)


@dataclass(frozen=True)
class SceneStateField(Generic[OwnerT]):
    """Declaration of one durable semantic scene-object field.

    Parameters
    ----------
    name
        Stable serialized field name.
    value_type
        Runtime type or tuple of accepted runtime types.
    attribute_name
        Object attribute carrying the value. Defaults to `name`.
    default
        Value used when an optional serialized field is omitted.
    required
        Whether omission without a default is an error.
    omit_default
        Whether a value equal to `default` is omitted.
    editable
        Whether the ordinary object attribute may be edited by a consumer.
    update
        Optional synchronous data-only update callback. The callback must
        leave the owner unchanged if it raises. The caller owns any rendering
        or user-interface effects after a successful update.

    """

    name: str
    value_type: Union[type[object], tuple[type[object], ...]] = object
    attribute_name: Union[str, None] = None
    default: object = _MISSING
    required: bool = True
    omit_default: bool = False
    editable: bool = False
    update: Union[SceneAttributeUpdate[OwnerT], None] = None

    @property
    def attribute(self) -> str:
        """Return the ordinary object attribute carrying the value."""
        return self.attribute_name or self.name


class SceneObject(Data):
    """Stable backend-neutral description of one visualized item.

    Parameters
    ----------
    item
        The independently serializable item represented by this object.
    item_guid
        The GUID of an unresolved represented item.
    name
        The scene-object name.
    color
        Base display color. Defaults to a neutral blue-gray.
    opacity
        Display opacity between zero and one.
    show
        Whether the object is visible.
    transformation
        Local transformation relative to the parent scene object.
    extensions
        Unknown namespaced state preserved for forward round trips.

    Notes
    -----
    Visualization backends provide context-keyed `draw` and `clear`
    operations. They never replace this object's Python type.

    """

    color = ColorAttribute()
    __editable_attributes__: ClassVar[Mapping[str, Union[_SceneAttributeUpdate, None]]] = {
        "name": None,
        "opacity": None,
        "show": None,
        "color": None,
    }
    __scene_state_namespace__: ClassVar[Union[str, None]] = None
    __scene_state_fields__: ClassVar[tuple[SceneStateField[Any], ...]] = ()

    @property
    def __data__(self) -> dict[str, Any]:
        """Return the backend-neutral durable representation."""
        extensions = {namespace: dict(values) for namespace, values in self._extensions.items()}
        for namespace, fields in self.scene_state_fields().items():
            values: dict[str, object] = {}
            for field in fields:
                value = getattr(self, field.attribute)
                if not isinstance(value, field.value_type):
                    raise SceneStateError(f"Invalid scene-state field {namespace}.{field.name}: {type(value).__name__}.")
                if field.omit_default and value == field.default:
                    continue
                values[field.name] = value
            if values:
                extensions.setdefault(namespace, {}).update(values)
            elif namespace not in extensions:
                extensions.pop(namespace, None)
        return {
            "item": str(self.item_guid) if self.item_guid is not None else None,
            "transformation": self.transformation,
            "color": self.color,
            "opacity": self.opacity,
            "show": self.show,
            "extensions": extensions,
        }

    @classmethod
    def __from_data__(cls, data: dict[str, Any]) -> Self:
        """Construct a stable scene object from its closed schema."""
        expected = {"item", "transformation", "color", "opacity", "show", "extensions"}
        unknown = set(data) - expected
        if unknown:
            raise ValueError("Unknown scene-object fields: {}.".format(", ".join(sorted(unknown))))
        missing = expected - set(data)
        if missing:
            raise ValueError("Missing scene-object fields: {}.".format(", ".join(sorted(missing))))
        extensions = data["extensions"]
        if not isinstance(extensions, dict):
            raise TypeError("Scene-object extensions should be a mapping.")
        kwargs: dict[str, Any] = {}
        unknown_extensions: dict[str, dict[str, object]] = {}
        for namespace, fields in cls.scene_state_fields().items():
            values = extensions.get(namespace, {})
            if not isinstance(values, dict):
                raise TypeError(f"Scene-object extension '{namespace}' should be a mapping.")
            field_names = {field.name for field in fields}
            # Keep unfamiliar values so another version or package can read
            # them after a round trip.
            extra = set(values) - field_names
            if extra:
                unknown_extensions[namespace] = {name: values[name] for name in extra}
            for field in fields:
                if field.name in values:
                    value = values[field.name]
                    if not isinstance(value, field.value_type):
                        raise SceneStateError(f"Invalid scene-state field {namespace}.{field.name}: {type(value).__name__}.")
                    kwargs[field.attribute] = value
                elif field.default is not _MISSING:
                    kwargs[field.attribute] = field.default
                elif field.required:
                    raise SceneStateError(f"Missing scene-state field {namespace}.{field.name}.")
        item_guid = UUID(data["item"]) if data["item"] is not None else None
        for namespace, values in extensions.items():
            if namespace not in cls.scene_state_fields():
                unknown_extensions[namespace] = dict(values)
        obj = cls(
            item_guid=item_guid,
            transformation=data["transformation"],
            color=data["color"],
            opacity=data["opacity"],
            show=data["show"],
            extensions=unknown_extensions,
            **kwargs,
        )
        return obj

    def __init__(
        self,
        item: Union[Data, None] = None,
        *,
        item_guid: Union[UUID, None] = None,
        name: Union[str, None] = None,
        color: Union[Color, None] = None,
        opacity: float = 1.0,
        show: bool = True,
        transformation: Union[Transformation, None] = None,
        extensions: Union[dict[str, dict[str, object]], None] = None,
        **kwargs: object,
    ) -> None:
        if item is not None and not isinstance(item, Data):
            raise TypeError("A scene-object item should be a Data object.")
        if item is not None and item_guid is not None and item.guid != item_guid:
            raise ValueError("The supplied item and item GUID do not match.")
        if isinstance(opacity, bool) or not isinstance(opacity, (int, float)):
            raise TypeError("Scene-object opacity should be a number.")
        if not 0.0 <= opacity <= 1.0:
            raise ValueError("Scene-object opacity should be between 0.0 and 1.0.")
        if not isinstance(show, bool):
            raise TypeError("Scene-object show should be a boolean.")
        if transformation is not None and not isinstance(transformation, Transformation):
            raise TypeError("Scene-object transformation should be a Transformation or None.")
        if kwargs:
            raise TypeError(f"Unexpected scene-object arguments: {', '.join(sorted(kwargs))}.")
        super().__init__(name=name or getattr(item, "name", None))
        self._item_guid = item.guid if item is not None else item_guid
        self._item = item
        self._scene: Any = None
        self._transformation = transformation
        self._transformation_revision = 0
        self._contrast_color: Union[Color, None] = None
        self.color = color if color is not None else Color.from_hex(_DEFAULT_BASE_COLOR)
        self.opacity = float(opacity)
        self.show = show
        self._extensions = {namespace: dict(values) for namespace, values in (extensions or {}).items()}

    @property
    def item_guid(self) -> Union[UUID, None]:
        """Return the GUID of the represented item."""
        return self._item_guid

    @property
    def item(self) -> Union[Data, None]:
        """Return the represented item, or raise if its reference is unresolved."""
        if self.item_guid is None:
            return None
        if self.scene is not None:
            return self.scene.item(self.item_guid, object_guid=self.guid)
        if self._item is None:
            raise SceneItemNotBoundError(self.guid, self.item_guid)
        return self._item

    @property
    def scene(self) -> Any:
        """Return the scene containing this object, if attached."""
        return self._scene

    @property
    def node(self) -> Any:
        """Return the hierarchy node, if attached."""
        return self.scene.node(self.guid) if self.scene is not None else None

    @property
    def parent(self) -> Union[Self, None]:
        """Return the parent scene object, if any."""
        node = self.node
        if node is None or node.parent is None:
            return None
        return self.scene.object(node.parent.object_guid)

    @property
    def children(self) -> tuple["SceneObject", ...]:
        """Return child scene objects in hierarchy order."""
        node = self.node
        if node is None:
            return ()
        return tuple(self.scene.object(child.object_guid) for child in node.children)

    @property
    def tree(self) -> Any:
        """Return the owning scene hierarchy, if attached."""
        return self.scene.tree if self.scene is not None else None

    @property
    def is_root(self) -> bool:
        """Return whether this object is the hierarchy root."""
        return bool(self.node and self.node.is_root)

    @property
    def is_leaf(self) -> bool:
        """Return whether this object has no children."""
        return not self.children

    @property
    def is_branch(self) -> bool:
        """Return whether this object is neither root nor leaf."""
        return not self.is_root and not self.is_leaf

    @property
    def ancestors(self) -> Iterator["SceneObject"]:
        """Iterate over ancestor scene objects."""
        if self.node is None:
            return iter(())
        return (self.scene.object(node.object_guid) for node in self.node.ancestors)

    @property
    def descendants(self) -> Iterator["SceneObject"]:
        """Iterate over descendant scene objects."""
        if self.node is None:
            return iter(())
        return (self.scene.object(node.object_guid) for node in self.node.descendants)

    @property
    def transformation(self) -> Union[Transformation, None]:
        """Return the local transformation."""
        return self._transformation

    @transformation.setter
    def transformation(self, transformation: Union[Transformation, None]) -> None:
        if transformation is not None and not isinstance(transformation, Transformation):
            raise TypeError("Scene-object transformation should be a Transformation or None.")
        self._transformation = transformation
        if hasattr(self, "_transformation_revision"):
            self._transformation_revision += 1
            self.invalidate()

    @property
    def frame(self) -> Frame:
        """Return the frame represented by the world transformation."""
        return Frame.from_transformation(self.worldtransformation)

    @frame.setter
    def frame(self, frame: Frame) -> None:
        self.worldtransformation = Transformation.from_frame(frame)

    @property
    def worldtransformation(self) -> Transformation:
        """Return the transformation from local to world coordinates."""
        transformations = [self.transformation] if self.transformation else []
        parent = self.parent
        while parent and not parent.is_root:
            if parent.transformation:
                transformations.append(parent.transformation)
            parent = parent.parent
        return reduce(mul, transformations[::-1]) if transformations else Transformation()

    @worldtransformation.setter
    def worldtransformation(self, transformation: Transformation) -> None:
        self.transformation = self.parent.worldtransformation.inverse() * transformation if self.parent else transformation

    @property
    def contrastcolor(self) -> Color:
        """Return the authored contrast color or the automatic stroke color.

        The automatic color mixes a light base 40 percent toward black
        and a dark base 25 percent toward white. Assign None to restore automatic contrast.

        Returns
        -------
        Color
            The edge and stroke fallback.

        Examples
        --------
        >>> SceneObject(color=Color.black()).contrastcolor == Color(0.25, 0.25, 0.25)
        True

        """
        return self._contrast_color if self._contrast_color is not None else self._contrast_variant(light=0.4, dark=0.25)

    @contrastcolor.setter
    def contrastcolor(self, color: Union[Color, None]) -> None:
        self._contrast_color = Color.coerce(color)

    @property
    def vertexcontrastcolor(self) -> Color:
        """Return the vertex color derived from the current base color.

        Returns
        -------
        Color
            The base mixed halfway toward black or white.

        Examples
        --------
        >>> SceneObject(color=Color.black()).vertexcontrastcolor == Color(0.5, 0.5, 0.5)
        True

        """
        return self._contrast_variant(light=0.5, dark=0.5)

    def automatic_color(self, name: str) -> Union[Color, None]:
        """Resolve the automatic fallback of a color channel.

        Parameters
        ----------
        name
            The editable channel attribute.

        Returns
        -------
        Color | None
            The fallback color, or None if the channel does not inherit.

        Examples
        --------
        >>> from compas.scene import MeshObject
        >>> occurrence = MeshObject(color=Color.red())
        >>> occurrence.automatic_color("facecolor") == Color.red()
        True

        """
        channel = getattr(type(self), name, None)
        if isinstance(channel, (ColorAttribute, ColorDictAttribute)) and channel.inherit is not None:
            return getattr(self, channel.inherit)
        return None

    def _contrast_variant(self, *, light: float, dark: float) -> Color:
        """Mix the base color toward the opposite end of the lightness range.

        Parameters
        ----------
        light
            The fraction of black to mix into a light base.
        dark
            The fraction of white to mix into a dark base.

        Returns
        -------
        Color
            The RGB blend with the original alpha.

        Examples
        --------
        >>> SceneObject(color=Color.white())._contrast_variant(light=0.4, dark=0.25) == Color(0.6, 0.6, 0.6)
        True

        """
        base = self.color or Color.from_hex(_DEFAULT_BASE_COLOR)
        destination, amount = (0.0, light) if base.is_light else (1.0, dark)
        r, g, b = (component + amount * (destination - component) for component in base.rgb)
        return Color(r, g, b, base.a)

    @classmethod
    def editable_attributes(cls) -> Mapping[str, Union[SceneAttributeUpdate[Self], None]]:
        """Return editable attributes composed across the MRO.

        The result combines non-state declarations with editable durable
        scene-state fields. A derived non-state declaration replaces an
        inherited callback without changing attribute order. New attributes
        append in declaration order.

        Returns
        -------
        Mapping[str, Union[SceneAttributeUpdate[Self], None]]
            Read-only ordered mapping from attribute names to optional
            data-side update callbacks. A value of `None` selects ordinary
            `setattr` mutation.

        Raises
        ------
        TypeError
            If a class declaration is not a mapping or a callback is not
            callable.
        SceneStateError
            If a non-state declaration duplicates an editable scene-state
            field.
        ValueError
            If an attribute name is empty.

        Examples
        --------
        >>> from compas.scene import VectorObject
        >>> fields = VectorObject.editable_attributes()
        >>> "show_anchor" in fields and "show_lines" not in fields
        True

        """
        declarations: dict[str, Union[SceneAttributeUpdate[Self], None]] = {}
        sources: dict[str, Literal["non-state", "state"]] = {}
        state_fields = cls.scene_state_fields()
        for owner in reversed(cls.mro()):
            local = owner.__dict__.get("__editable_attributes__", {})
            if not isinstance(local, Mapping):
                raise TypeError(f"Editable attributes on {owner.__name__} should be a mapping.")
            for name, update in local.items():
                if not isinstance(name, str):
                    raise TypeError(f"Editable attribute names on {owner.__name__} should be strings.")
                if not name:
                    raise ValueError(f"Editable attribute names on {owner.__name__} cannot be empty.")
                if update is not None and not callable(update):
                    raise TypeError(f"Editable attribute update for {owner.__name__}.{name} should be callable or None.")
                if sources.get(name) == "state":
                    raise SceneStateError(f"Editable attribute {owner.__name__}.{name} duplicates a scene-state field.")
                declarations[name] = cast(Union[SceneAttributeUpdate[Self], None], update)
                sources[name] = "non-state"

            namespace = owner.__dict__.get("__scene_state_namespace__")
            if namespace not in state_fields:
                continue
            for field in state_fields[namespace]:
                if not field.editable:
                    continue
                name = field.attribute
                if name in declarations:
                    raise SceneStateError(f"Editable scene-state field {namespace}.{field.name} duplicates {name}.")
                declarations[name] = cast(Union[SceneAttributeUpdate[Self], None], field.update)
                sources[name] = "state"

        return MappingProxyType(declarations)

    def update_editable_attribute(self, name: str, value: object) -> None:
        """Update one declared editable attribute.

        Ordinary declarations use `setattr`. A declaration-specific update
        callback replaces that assignment and must leave this object unchanged
        if it raises. This method performs no rendering or user-interface
        refresh.

        Parameters
        ----------
        name
            Name of a declared editable attribute.
        value
            New attribute value.

        Raises
        ------
        KeyError
            If `name` is not declared editable for this scene-object type.

        """
        try:
            update = self.editable_attributes()[name]
        except KeyError:
            raise KeyError(f"Scene object attribute is not editable: {name}.") from None
        if update is None:
            setattr(self, name, value)
        else:
            update(self, value)

    @classmethod
    def scene_state_fields(cls) -> dict[str, tuple[SceneStateField[Any], ...]]:
        """Return durable type-specific fields composed across the MRO.

        The result groups fields by their declaring class's scene-state
        namespace. During serialization, field values are written to the
        matching namespace in `SceneObject.__data__["extensions"]`. Common
        scene state such as `color`, `opacity`, and `show` remains in the base
        scene-object payload instead.

        Returns
        -------
        dict[str, tuple[SceneStateField, ...]]
            Field declarations keyed by stable extension namespace.

        Raises
        ------
        SceneStateError
            If namespaces, field declarations, defaults, or editability
            metadata are inconsistent.

        """
        declarations: dict[str, tuple[SceneStateField[Any], ...]] = {}
        attributes: set[str] = set()
        for owner in reversed(cls.mro()):
            fields = owner.__dict__.get("__scene_state_fields__", ())
            if not fields:
                continue
            namespace = owner.__dict__.get("__scene_state_namespace__")
            if not namespace:
                raise SceneStateError(f"{owner.__name__} declares scene state without a namespace.")
            if namespace in declarations:
                raise SceneStateError(f"Duplicate scene-state namespace: {namespace}.")
            names = [field.name for field in fields]
            if len(names) != len(set(names)):
                raise SceneStateError(f"Duplicate scene-state field in namespace {namespace}.")
            for field in fields:
                if not field.name or not field.attribute:
                    raise SceneStateError(f"Scene-state field names in namespace {namespace} cannot be empty.")
                try:
                    isinstance(None, field.value_type)
                except TypeError:
                    raise SceneStateError(f"Invalid value type for scene-state field {namespace}.{field.name}.") from None
                if field.default is not _MISSING and field.required:
                    raise SceneStateError(f"Scene-state field {namespace}.{field.name} cannot have a default and be required.")
                if field.default is not _MISSING and not isinstance(field.default, field.value_type):
                    raise SceneStateError(f"Invalid default for scene-state field {namespace}.{field.name}.")
                if field.omit_default and field.default is _MISSING:
                    raise SceneStateError(f"Scene-state field {namespace}.{field.name} cannot omit an undeclared default.")
                if not isinstance(field.editable, bool):
                    raise SceneStateError(f"Invalid editable flag for scene-state field {namespace}.{field.name}.")
                if field.update is not None and not callable(field.update):
                    raise SceneStateError(f"Invalid update callback for scene-state field {namespace}.{field.name}.")
                if field.update is not None and not field.editable:
                    raise SceneStateError(f"Scene-state field {namespace}.{field.name} cannot define update unless editable.")
                if field.attribute in attributes:
                    raise SceneStateError(f"Duplicate scene-state adapter attribute: {field.attribute}.")
                attributes.add(field.attribute)
            declarations[namespace] = tuple(fields)
        return declarations

    def create_child_objects(self) -> Iterator[tuple["SceneObject", "SceneObject"]]:
        """Yield new children and their parents in attachment order.

        Override this factory for items that comprise a scene branch. Every
        parent must be this object or an earlier child in the sequence. The
        scene attaches the objects and owns the resulting hierarchy.

        Returns
        -------
        Iterator[tuple[SceneObject, SceneObject]]
            New child and parent pairs in parent-first order.

        """
        return iter(())

    def add(self, item: Data, **kwargs: Any) -> "SceneObject":
        """Add a child item through the owning scene."""
        if self.scene is None:
            raise RuntimeError("A detached scene object cannot own children.")
        return self.scene.add(item, parent=self, **kwargs)

    def traverse(
        self,
        strategy: Literal["depthfirst", "breadthfirst"] = "depthfirst",
        order: Literal["preorder", "postorder"] = "preorder",
    ) -> Iterator["SceneObject"]:
        """Iterate over this hierarchy subtree."""
        if self.node is None:
            yield self
            return
        for node in self.node.traverse(strategy=strategy, order=order):
            yield self.scene.object(node.object_guid)

    def draw(self, context: Union[str, None] = None, runtime: Union[object, None] = None) -> list[object]:
        """Draw this object through a context-keyed operation."""
        if self.scene is None:
            raise RuntimeError("A detached scene object cannot be drawn.")
        return self.scene.draw_object(self, context=context, runtime=runtime)

    def clear(self, context: Union[str, None] = None, runtime: Union[object, None] = None) -> None:
        """Clear this object's transient context resources."""
        if self.scene is None:
            raise RuntimeError("A detached scene object has no context resources.")
        self.scene.clear_object(self, context=context, runtime=runtime)

    def invalidate(self) -> None:
        """Clear caches derived from the represented item or transformation."""
        self._invalidate_transformation_cache()

    def _invalidate_transformation_cache(self) -> None:
        pass

    def _worldtransformation_revision(self) -> tuple[int, ...]:
        revisions = [self._transformation_revision]
        parent = self.parent
        while parent and not parent.is_root:
            revisions.append(parent._transformation_revision)
            parent = parent.parent
        return tuple(reversed(revisions))
