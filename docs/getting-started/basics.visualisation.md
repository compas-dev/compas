# Visualisation

COMPAS data objects can be visualised by placing them into a scene. Drawing
requires registered backend operations for the selected context.

```pycon
>>> from compas.scene import Scene
>>> from compas.geometry import Box
>>> box = Box(1)
>>> scene = Scene()
>>> scene.add(box)
>>> scene.draw()
```

When a COMPAS object is added, the scene creates a stable, backend-neutral scene
object for its semantic type. Visualisation backends are provided by separate
COMPAS packages and register operations for these stable objects. See the
[Scene call chain](#from-a-scene-to-a-drawing) for how Core connects the two.

## Scene Objects

When a COMPAS object is added to a scene, a scene object is created automatically, corresponding to the type of COMPAS object.

```pycon
>>> sceneobj = scene.add(box)
>>> type(sceneobj).__name__
'BoxObject'
```

The scene object holds a reference to the COMPAS data object, and stores its visualisation settings and transformation matrix.
Multiple scene objects can be created for the same COMPAS data object, each with different visualisation settings and transformations.

Core provides stable semantic scene-object types for data whose visualisation
needs additional backend-neutral settings:

- `BoxObject` adds optional corner markers with `show_vertices`, `vertexsize`, and `vertexcolor` alongside the box fill and edge controls.
- `BrepObject` keeps the original BRep bound to the scene. It displays trimmed faces by default and stores independent opt-in edge and vertex display settings. These channels refer to the BRep's topology.
- `ShapeObject` and `SurfaceObject` store the `uresolution` and `vresolution` discretization
  counts used to display analytic shapes and parametric surfaces. These counts
  are editable for producer axes that affect the polygonal representation;
  changing them does not mutate the represented analytic geometry.
- `FrameObject` and `PlaneObject` store an editable `axislength` or `basesize` in scene units. Frames expose `show_origin`. Planes expose `show_base` for the patch, perimeter, and base point, and `show_normal` for the normal arrow.
- `PointObject` uses `color` and `show` for its single marker and stores `pointsize`
  in logical pixels.
- `LineObject` uses `show` for the line segment and stores `linewidth` in
  logical pixels. An authored `linecolor` overrides the color derived from the
  base `color`. It keeps the original `Line` bound to the scene.
- `CircleObject` has separate line and center visibility switches. The line
  uses `linecolor` and `linewidth`. The center marker uses `centercolor` and
  `centersize`. It is hidden by default.
- `CurveObject` represents `Bezier`, `LineCurve`, and `NurbsCurve` with editable line and endpoint styles. Its `resolution` is the number of display segments over the curve's native domain.
- `VectorObject` stores the vector's editable display `anchor` in item coordinates and the `show_anchor` setting.
- `MeshObject` stores `hide_coplanaredges` and `use_vertexcolors` in addition
  to its vertex, edge, and face settings.
- `PolygonalSurfaceObject` provides the same component selection and styling using the original vertex, edge, and face indices of a `PolygonalSurface`.
- `PolyhedronObject` styles the original indexed boundary of a `Polyhedron`.
- `PlanarRegionObject` configures fill and the exterior and hole boundaries independently.
- `PointcloudObject` exposes `show_points` and `pointsize` for the cloud alongside its base color.

These settings describe durable presentation intent. A visualisation backend
decides how to draw them; changing the backend does not change the scene-object
type or its stored settings.

For a `FrameObject`, the inherited `geometry` property is the represented
[`Frame`][compas.geometry.Frame]. Its inherited `frame` property has the same
meaning as on every `SceneObject`: it is the world-placement frame derived from
the scene hierarchy. The two frames therefore serve different purposes.

```pycon
>>> sceneobj1 = scene.add(box)
>>> sceneobj2 = scene.add(box)
>>> sceneobj1 is sceneobj2
False
>>> sceneobj1.item is sceneobj2.item
True
```

## Visualisation Settings

Scene objects have visualisation settings that can be changed by setting the corresponding attributes.
All scene objects have a color attribute.

```pycon
>>> sceneobj = scene.add(box)
>>> sceneobj.color
Color(1.0, 1.0, 1.0, alpha=1.0)
```

Color attributes can be set using a COMPAS Color object, or a tuple of RGB values, with the color components specified as floats in the range 0.0-1.0 or as integers in the range 0-255.

!!! note

    For more information about working with colors in COMPAS, see `basics.colors`.

```pycon
>>> sceneobj.color = (255, 0, 0)
>>> sceneobj.color
Color(1.0, 0.0, 0.0, alpha=1.0)
```

Visualisation settings can be changed by modifying the corresponding attributes of the scene object, or by providing values or the attributes to the [`Scene.add`][compas.scene.Scene.add] method.

```pycon
>>> sceneobj = scene.add(box, color=(0, 255, 0))
>>> sceneobj.color
Color(0.0, 1.0, 0.0, alpha=1.0)
```

Some objects have additional color attributes, for more precise control over the visualisation.
For example, meshes can have different colors for the vertices, the edges, and the faces.
And the colors of vertices, edges, and faces can be specified individually, per element.
See the section about mesh visualisation for more information.

### Naming convention for display settings

Use the name of the component the setting affects. Write compound nouns
without underscores, as in `pointsize`, `vertexcolor`, and `edgewidth`. Use an
underscore after a verb, as in `show_vertices` and `hide_coplanaredges`. A
channel may expose `show_<component>`, `<component>color`, and a size or width. Use a plural noun
for a collection's visibility and a singular noun for its style. For example,
`show_vertices` controls a set of vertices styled by `vertexcolor` and
`vertexsize`. Use `size` for a point marker and `width` for linework. Both use
logical pixels. Name world-space dimensions for what they measure, such as
`axislength` and `basesize`.

Every scene object has `name`, `show`, `color`, and `opacity`. Use `show` for
the whole object. Use `color` as the primary color or the fallback for channels
with their own color overrides. Add component controls when users can show or
style that component independently.

| Type group | Component and setting names |
| --- | --- |
| Point, Line, Vector, Plane, Frame | A Point has `pointsize`. A Line and a Vector use `linewidth`. A Vector has `anchor`, `show_anchor`, `anchorcolor`, and `anchorsize`. A Plane uses `show_base` for the patch, perimeter, and base point, and `show_normal` for its normal arrow. Its dimensions and styles use `basesize`, `boundarycolor`, `boundarywidth`, `basepointcolor`, `basepointsize`, `normalcolor`, and `normalwidth` where applicable. A Frame uses `axislength`, `axiswidth`, `show_origin`, `origincolor`, and `originsize`. |
| Polyline, Polygon, PolygonalSurface | A Polyline uses `linewidth` and `linecolor` for its path. A Polygon uses `show_fill` and `show_boundary`, with `boundarycolor` and `boundarywidth` for the perimeter. PolygonalSurface uses the same indexed vertex, edge, and face settings as Mesh. |
| Curves | Use `linewidth` and `linecolor` for the drawn curve. Use `show_lines` when the line can be toggled separately. Use `show_center`, `centercolor`, and `centersize` for a center marker. Use `show_endpoints`, `endpointcolor`, and `endpointsize` for endpoint markers. When an authored display interval is needed, use `startparameter` and `endparameter`. Use `resolution` for a configurable curve sampling count. |
| Surfaces | Use `show_fill` for the surface and `show_boundary`, `boundarycolor`, and `boundarywidth` for its perimeter when available. An optional parametric grid uses `show_isocurves`, `isocurvecolor`, and `isocurvewidth`. Use `uresolution` and `vresolution` for the corresponding discretization counts. |
| Shapes | Use `show_fill` for the solid's shaded exterior and `show_edges`, `edgecolor`, and `edgewidth` for its geometric edges when available. Use `uresolution` and `vresolution` for discretization in the directions supported by the shape. |
| Meshes | Use `show_vertices`, `show_edges`, and `show_faces` with optional `vertexkeys`, `edgekeys`, and `facekeys`. Use `vertexcolor`, `edgecolor`, and `facecolor`, with `vertexsize` and `edgewidth`. Use `hide_coplanaredges` and `use_vertexcolors` where supported. Volumetric meshes also have `show_cells`, `cellkeys`, and `cellcolor`. |
| Graphs | Use `show_nodes` and `show_edges` with optional `nodekeys` and `edgekeys`. Use `nodecolor`, `nodesize`, `edgecolor`, and `edgewidth`. |

A component switch is a boolean and its key selection is a separate field.
An empty key selection means all source components of that kind. Turning a
channel off preserves its selection. Use `edges` and `boundary` for source
topology or geometric boundaries. Triangles generated for rendering and
parametric isocurves have their own meanings.

Core uses the same names in the Python API, editable declarations, and saved
scene settings.

On specialised objects, deprecated generic settings with an equivalent update
the current channel. For example, `ShapeObject.show_surfaces` maps to
`show_fill`. A broader setting can update several channels, as with
`SurfaceObject.show_lines`, which controls both the boundary and isocurves.
Explicit current settings take precedence at construction. For a point, an
explicit legacy `pointcolor` supplies the marker color even when a base
`color` argument is provided.

### Editable Attributes

Stable scene-object classes declare which of their attributes may be exposed by
an object editor. The resolved mapping contains only attribute names and
optional data-side update callbacks. Visualisation packages decide how to
construct controls and refresh their views.

```pycon
>>> attributes = type(sceneobj).editable_attributes()
>>> "show_fill" in attributes
True
>>> sceneobj.update_editable_attribute("opacity", 0.5)
>>> sceneobj.opacity
0.5
```

The declarations compose through the scene-object class hierarchy. A `None`
callback uses ordinary attribute assignment. A declaration may instead provide
an atomic, synchronous data-update callback when assignment alone is not
sufficient. Update callbacks never draw, rebuild render data, or refresh a user
interface.

Durable editable attributes are declared once as scene state:

```python
from compas.scene import SceneObject
from compas.scene import SceneStateField


class CustomObject(SceneObject):
    __scene_state_namespace__ = "example.CustomObject"
    __scene_state_fields__ = (SceneStateField("quality", int, required=False, editable=True),)
```

The separate `__editable_attributes__` mapping is reserved for editable
attributes that are not durable scene state. Derived callback overrides retain
the inherited attribute position, while new attributes append in declaration
order. Use
[`SceneObject.update_editable_attribute`][compas.scene.SceneObject.update_editable_attribute]
to apply the default assignment or the declared data-update callback.

Editability does not add presentation metadata to
[`SceneStateField`][compas.scene.SceneStateField] and is not serialized. A
durable scene-state field is not editable unless it explicitly sets
`editable=True`.

### Data, Scene State, and Extensions

Every scene object is a [`Data`][compas.data.Data] object. COMPAS serialization
wraps it in an envelope containing its data type, GUID, optional name, and the
payload returned by `SceneObject.__data__`. The represented geometry or
datastructure is another independent `Data` object; the scene object stores
only its GUID in the `item` field.

The scene-object payload has two state layers:

- Common state such as `transformation`, `color`, `opacity`, and `show` is
  stored directly in the payload.
- Type-specific state declared by `SceneStateField` is stored under the
  declaring class's namespace in the `extensions` mapping.

For example, a shape scene object stores its display channels and resolution
in its own namespace.

```python
from compas.colors import Color


payload = {
    "item": "<represented-data-guid>",
    "transformation": None,
    "color": Color.white(),
    "opacity": 1.0,
    "show": True,
    "extensions": {
        "compas.scene.ShapeObject": {
            "show_fill": True,
            "show_edges": True,
            "uresolution": 16,
            "vresolution": 16,
        },
    },
}
```

Namespaces let subclasses and external packages add durable state without
widening the common scene-object payload. Unknown namespaced values are
preserved during a round trip for forward compatibility. Runtime item
bindings, editable-attribute callbacks, Viewer controls, selection, and render
resources are not stored in `extensions` or elsewhere in the serialized scene.

#### Why scene objects share a serializer

A subclass could extend `super().__data__` to list the fields it saves directly
in its serialization method. For Scene objects, each subclass would then also
need a matching load path for its fields. That path would have to handle missing
values, validate types, and preserve unfamiliar extension fields within the
supported schema. Keeping those rules in `SceneObject.__data__` and
`SceneObject.__from_data__` gives all subclasses the same round-trip behavior.

A subclass declares its type-specific settings under a stable namespace with
`SceneStateField`. The shared serializer composes declarations from the class
hierarchy, so a subclass can add fields and inherit its parent's saved state.
The values live on ordinary Python attributes or properties. Each field also
declares whether it belongs in a generic editor. For example, a mesh saves
`use_vertexcolors` so the color-map result survives a round trip. The color-map
operation sets it together with the vertex colors.

When an omitted saved field should behave like an omitted constructor argument,
declare it with `required=False` and leave the field default unset. The constructor
then supplies the default for both paths. Keep translations of older names and
historical defaults in [explicit Scene migration](#migrating-older-scenes).
The shared serializer reads the current format, and legacy import can preserve
the meaning of settings from each supported older format.

## Scene Hierarchy

Scene objects are organised in a hierarchy under an ordinary root group. A
[`SceneNode`][compas.scene.SceneNode] contains only an object GUID and child
nodes. Presentation state and the referenced data GUID belong to the stable
[`SceneObject`][compas.scene.SceneObject]. Each scene object has exactly one
node in a scene.

```pycon
>>> scene = Scene()
>>> scene.root.name
'ROOT'
```

By default, every scene object is added as a direct child of the scene.

```pycon
>>> sceneobj = scene.add(box)
>>> sceneobj.parent is scene.root
True
>>> list(scene.root.children) == [sceneobj]
True
```

## Annotations

Text, arrows, and dimensions belong to a separate ordered annotation
collection. They are durable scene data, but they do not have a hierarchy node,
parent, children, or transformation. Fixed dimension anchors therefore store
world-coordinate points, while associative anchors resolve spatial scene
objects by GUID.

```pycon
>>> from compas.colors import Color
>>> from compas.geometry import Vector
>>> from compas.scene import DimensionStyle
>>> from compas.scene import DistanceDimension
>>> from compas.scene import DistanceDimensionLayout
>>> from compas.scene import PointAnchor
>>> dimension = DistanceDimension(
...     PointAnchor([0, 0, 0]),
...     PointAnchor([3, 4, 0]),
...     unit="m",
... )
>>> entry = scene.add_annotation(
...     dimension,
...     name="Diagonal",
...     style=DimensionStyle(color=Color.red(), text_size=14),
...     layout=DistanceDimensionLayout(offset=1.5, plane_normal=Vector(0, 0, 1)),
...     label_background=Color(1.0, 1.0, 1.0, 0.8),
...     label_background_padding=3.0,
... )
>>> scene.annotations == (entry,)
True
>>> entry in scene.objects
False
```

The layout offset is a signed world-coordinate distance. Its optional plane
normal fixes the displacement direction independently of the camera. The
stored normal magnitude is preserved; visualization backends normalize only
the derived cross-product direction. A zero offset needs no normal and retains
the ordinary anchor-to-anchor dimension line.

The unit declaration and fixed-point display precision remain durable semantic
data and may be corrected after construction:

```pycon
>>> dimension.unit = "mm"
>>> dimension.precision = 3
>>> (dimension.unit, dimension.precision)
('mm', 3)
```

`unit` accepts `None` or a string containing at least one non-whitespace
character; valid text is retained exactly as assigned. `precision` accepts a
non-boolean integer from 0 through 15 inclusive. A value outside that range
raises `ValueError` without changing the stored value; it is never clamped or
truncated. Neither property converts or rescales coordinates, anchors, or
measured distance. An explicit dimension label remains verbatim and therefore
takes precedence over the generated value, unit, and precision display, but it
does not relax validation. Existing serialized precision above 15 is rejected
without migration or a Scene schema change.

Text and distance entries may add an optional label background. Its alpha
controls opacity, and padding is a nonnegative logical-pixel distance around
the glyph bounds. These fields are durable presentation and do not change the
annotation's semantic text, anchors, value, unit, or precision. Arrow entries
have no label and accept only the transparent default and default padding.

A newly constructed `DimensionStyle()` uses magenta for its line and label.
Passing a color explicitly remains authoritative, and serialization preserves
the stored color. The default is a visible starting point, not a universal
contrast guarantee for every viewport background.

The main dimension line and its arrowheads use `line_width`, which defaults to
3 logical pixels. Displaced anchor-to-line extensions use the independent
`extension_line_width`, which defaults to 1 logical pixel. Both widths must be
positive and finite.

Annotation items remain independently serializable, just like geometry and
data structures. [`Scene.add_annotation`][compas.scene.Scene.add_annotation]
binds the supplied item for the current process. A scene loaded separately has
unresolved annotation entries until their items are restored with
[`Scene.bind`][compas.scene.Scene.bind] or
[`Scene.bind_many`][compas.scene.Scene.bind_many]. Use
[`Scene.remove_annotation`][compas.scene.Scene.remove_annotation] to remove an
entry without deleting its independently owned item.

## Saving Scenes and Data

Use `scene.add_annotation_group(name, members)` to organize annotations by
their entry GUIDs. A hidden group suppresses its members while retaining each
entry's own visibility. Groups are stored in the scene and carry no spatial
transformation.

A serialized scene contains its hierarchy, ordered annotation collection, annotation groups,
presentation state, and references to data objects by GUID. It does not embed
or own those data objects. Serialize the data separately when it should outlive
the current Python process.

After loading a scene, its objects and hierarchy can be inspected immediately.
Bind the independently loaded data explicitly before accessing an object's
`item` or drawing it.

```pycon
>>> description = scene.to_jsonstring()
>>> loaded_scene = Scene.from_jsonstring(description)
>>> loaded_scene.find_by_name(sceneobj.name).item_guid == box.guid
True
>>> loaded_scene.bind(box)
>>> loaded_scene.find_by_name(sceneobj.name).item is box
True
```

Use [`Scene.bind_many`][compas.scene.Scene.bind_many] when restoring several
referenced data objects at once. Bindings are runtime references: binding does
not copy the object or add it to the serialized scene description.

Use [`Scene.replace_item`][compas.scene.Scene.replace_item] to replace the item
of an attached scene object while preserving its placement. Direct assignment
to `mesh`, `graph`, or `volmesh` is deprecated until COMPAS 4.

To use a different scene object as the parent, pass it to `Scene.add`.

```pycon
>>> from compas.geometry import Point
>>> point = Point(1, 2, 3)
>>> pointobj = scene.add(point)
>>> boxobj = scene.add(box, parent=pointobj)
>>> type(boxobj.parent).__name__
'PointObject'
```

### Migrating older scenes

Load current scene files with `Scene.from_json`. To migrate a scene from schema
4 through 10 or an unversioned scene with embedded items, read the JSON with the
standard library and call `Scene.from_legacy_data`.

```python
import json

from compas.scene import Scene

with open("legacy-scene.json", encoding="utf-8") as source:
    scene = Scene.from_legacy_data(json.load(source))
```

Pass `item_store=` with independently saved items keyed by GUID to upgrade
generic shape occurrences that refer to boxes. Other references can also be
bound by GUID after migration. Saving the result writes the current schema.

## Object transformations

Every scene object stores an optional local `transformation` relative to its
parent. A value of `None` represents the identity transformation. The
`worldtransformation` property composes the local transformations of the object
and its ancestors from the hierarchy root to the object.

```pycon
>>> from compas.geometry import Box
>>> from compas.geometry import Translation
>>> parent = scene.add_group(
...     "Assembly",
...     transformation=Translation.from_vector([10.0, 0.0, 0.0]),
... )
>>> child = scene.add(
...     Box(1.0),
...     parent=parent,
...     transformation=Translation.from_vector([0.0, 2.0, 0.0]),
... )
>>> child.worldtransformation == Translation.from_vector([10.0, 2.0, 0.0])
True
```

Assigning `worldtransformation` converts the requested world transformation to
the corresponding local transformation through the inverse parent world
transformation. The parent remains unchanged.

```pycon
>>> child.worldtransformation = Translation.from_vector([20.0, 3.0, 0.0])
>>> child.transformation == Translation.from_vector([10.0, 3.0, 0.0])
True
>>> parent.transformation == Translation.from_vector([10.0, 0.0, 0.0])
True
```

`frame` is the frame represented by the current world transformation. Assigning
a frame is therefore another way to set `worldtransformation`; it is not a
separate local frame stored alongside `transformation`.

## Scene Context

The context selects the visualisation backend for drawing and clearing. Scene
objects keep their Python types and stored settings across contexts. You can
choose a context explicitly when creating the scene.

```pycon
>>> scene = Scene(context="MyContextName")
>>> scene.context
MyContextName
```

Consult the documentation of the installed visualisation package for its
context name and supported object types.

### From a scene to a drawing

![Scene creation, item binding, drawing, and cleanup, with plugin hooks beside their lookup steps](../assets/images/userguide/scene-call-chain.svg)

1. **Create the scene.** `Scene()` creates the root `Group`, its hierarchy node,
   and the stores for objects, items, annotations, and drawing resources. When
   `context` is omitted, `detect_current_context()` first ensures the operation
   plugins have run through `register_scene_operations()`. A single registered
   context is selected automatically. With several contexts, Core selects one
   only when exactly one registered context detector reports that it is active.
   The scene can still hold objects when no context has been selected.
2. **Add an item.** `scene.add(Box(1))` calls `get_sceneobject_cls(item)`. On first
   use, this runs the `register_scene_objects()` hook, including Core's built-in
   registrations. Core looks up the item type and then its base classes. The
   `Box` registration selects `BoxObject`. `Scene.add()` constructs that object
   with the item and supplied display settings, then calls `Scene.add_object()`
   to attach it. The scene adds a hierarchy node under the supplied parent
   or the root. With the item already in hand, `Scene.add_object()` calls
   `Scene.bind(item)` to put it in the runtime store under its GUID. Every
   occurrence with that `item_guid` can then resolve the same item. After
   loading a saved scene, bind the [independently loaded items](#saving-scenes-and-data)
   before drawing.
3. **Draw.** `scene.draw(context=..., runtime=...)` uses the supplied context,
   the scene's context, or automatic detection, in that order. It visits
   spatial objects visible through their ancestors and visible annotations.
   For a box, it calls `scene.draw_object(boxobject, ...)`, which clears any
   previous drawing for that object in the same context. It then uses
   `get_scene_operation(context, BoxObject, "draw")` to find the backend
   handler. Lookup runs the operation-registration hook if needed and checks
   the concrete scene-object type before its base classes. Core invokes
   `draw(scene, boxobject, runtime)` and records the returned handles and runtime
   by context and object GUID. Annotations use the parallel
   `draw_annotation()` path and their own registered types. Context resolution
   raises `ValueError` when no context can be selected. Operation lookup raises
   `SceneOperationNotRegisteredError` when the selected context lacks a handler.
4. **Clear or redraw.** `boxobject.clear()` delegates to `Scene.clear_object()`,
   which resolves the registered `clear` handler and supplies the previous
   handles and stored runtime. The object stays attached to the scene.
   `boxobject.draw()` similarly delegates to `Scene.draw_object()` for an
   explicit single-object draw. `Scene.draw()` also clears previously drawn
   objects or annotations that have become hidden in the active context.
   `Scene.redraw()` clears drawing resources and then draws the visible scene.

### Registering the plugins

A package that introduces a data type and its scene-object class implements
`register_scene_objects` in the `factories` category. The implementation calls
`register_sceneobject_type(ItemType, ItemObject)`. A visualisation package
implements `register_scene_operations` in the same category and registers its
handlers for the scene-object types it supports. Both hooks call all available
matching plugins. Packages expose their registration modules through the
[`compas.plugins` entry-point group](../background/plugins.md#declaring-a-plugin-package).

For example, an installed backend can register box operations in its plugin
module. Its drawing function accepts `(scene, sceneobject, runtime)` and returns
the handles to track, or `None` if it returns no handles. The clear function
accepts `(scene, sceneobject, runtime, handles)`.

```python
from compas.plugins import plugin
from compas.scene import BoxObject
from compas.scene import register_scene_operation


@plugin(category="factories")
def register_scene_operations():
    from example_backend.drawing import clear_box
    from example_backend.drawing import draw_box

    register_scene_operation("ExampleBackend", BoxObject, "draw", draw_box)
    register_scene_operation("ExampleBackend", BoxObject, "clear", clear_box)
```

Calling `Scene(context="ExampleBackend")` selects those operations when drawing
a box through that scene. A backend can also call
`register_scene_context_detector("ExampleBackend", is_running)` during
registration if Core must distinguish it from other installed contexts.
