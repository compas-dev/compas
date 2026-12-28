# Serialising Data

The data package provides a base class ([`compas.data.Data`][compas.data.Data]) for all data objects in the COMPAS framework,
the mechanism for serialization of data to JSON format,
and the base infrastructure for validation of the data of COMPAS objects in both the original Python and serialized JSON formats.

```pycon
>>> from compas.data import Data
>>> from compas.geometry import Point, Box, Rotation
>>> from compas.datastructures import Mesh
>>> from compas.robots import RobotModel
```

```pycon
>>> issubclass(Point, Data)
True
>>> issubclass(Box, Data)
True
>>> issubclass(Rotation, Data)
True
>>> issubclass(Mesh, Data)
True
>>> issubclass(RobotModel, Data)
True
```

## Interface

The base data class defines a common data interface for all objects.
Among other things, this interface provides a read-only GUID ([`compas.data.Data.guid`][compas.data.Data.guid]),
a modifiable object name ([`compas.data.Data.name`][compas.data.Data.name]) that defaults to the class name,
a read-only data type (`Data.__dtype__`),
and, most importantly, an attribute containing the underlying data of the object (`Data.__data__`).

```pycon
>>> from compas.geometry import Point
>>> point = Point(0, 0, 0)
>>> point.guid
UUID('48613a5b-4c9b-4d7c-8c88-59c28297fd75')
>>> point.name
'Point'
>>> point.__dtype__
'compas.geometry/Point'
>>> point.__data__
[0.0, 0.0, 0.0]
```

## JSON Serialization

All objects inheriting the data interface, can be serialized to a JSON string or file.

```pycon
>>> from compas.geometry import Point
>>> point = Point(0, 0, 0)
>>> point.to_jsonstring()
'[0.0, 0.0, 0.0]'
>>> point.to_json("point.json")
```

```pycon
>>> from compas.geometry import Frame
>>> frame = Frame.worldXY()
>>> frame.to_jsonstring()
'{"point": [0.0, 0.0, 0.0], "xaxis": [1.0, 0.0, 0.0], "yaxis": [0.0, 1.0, 0.0]}'
>>> frame.to_json("frame.json")
```

Conversely, COMPAS data objects can be reconstructed from a compatible JSON string or file.

Deserialization assumes that an object's data was produced by its corresponding
`__data__` implementation and therefore satisfies that object's invariants. For
performance, trusted reconstruction paths may not repeat work performed by the
public constructor. In particular, `Frame.__from_data__` copies its serialized X
and Y axes without validating or orthonormalizing them. Use `Frame(...)` rather
than `Frame.__from_data__` for arbitrary axes.

```pycon
>>> from compas.geometry import Frame, Box
>>> box = Box(Frame.worldXY(), 1, 1, 1)
>>> jsonstring = box.to_jsonstring()
>>> other = Box.from_jsonstring(jsonstring)
>>> box == other
True
```

```pycon
>>> from compas.datastructures import Mesh
>>> mesh = Mesh.from_obj("faces.obj")
>>> mesh.to_json("mesh.json")
>>> other = Mesh.from_json("mesh.json")
```

The serialization mechanism applies recursively to nested structures of objects as well.

```pycon
>>> from compas.datastructures import Network, Mesh
>>> from compas.geometry import Point, Transformation, Box, Frame
>>> point = Point(0, 0, 0)
>>> xform = Transformation()
>>> mesh = Box(Frame.worldXY(), 1, 1, 1).to_polygonal_surface().to_mesh()
>>> network = Network()
>>> a = network.add_node(point=point)
>>> b = network.add_node(transformation=xform)
>>> c = network.add_node(box=mesh)
>>> network.to_json("network.json")
```

```pycon
>>> other = Network.from_json("network.json")
>>> other.node_attribute(a, "point") == network.node_attribute(a, "point")
True
>>> other.node_attribute(b, "transformation") == network.node_attribute(b, "transformation")
True
```

## BReps with a shared geometry payload

Standard COMPAS JSON writes `Brep.__data__` into the usual object envelope.
Writing a BRep requires declared model units and a codec for its native
geometry. This example uses the OCC plugin in an environment with
`pythonocc-core`.

```python
import compas
from compas.geometry import Box, Brep, brep_json_context

# Interpret the box dimensions as millimetres.
brep = Brep.from_box(Box.from_width_height_depth(1, 2, 3))
brep.units = "mm"
brep.to_json("brep.json")
compas.json_dump({"geometry": [brep]}, "model.json")

with brep_json_context(backend="occ"):
    restored = Brep.from_json("brep.json")
    model = compas.json_load("model.json")
```

The envelope preserves object names and GUIDs. The payload restores model
units, shared topology, and trim geometry. Face surfaces and model-space
edge curves carry native COMPAS geometry data, including planes, spheres,
cylinders, cones, ring tori, and NURBS surfaces. Set the receiving application's
codec with `brep_json_context(backend="occ")`. Without an explicit key, the
available reader with the highest registered priority is used. The writer
is selected from the native geometry.

For a document with one authoritative length unit, use
`brep_json_context(units="mm")` while writing. The scope's units must
agree with any per-BRep declarations. Units describe existing
coordinates. The writer leaves their values unchanged. When writing BReps
with different units together, set each BRep's units and use codecs that
support those units. The current OCC and Rhino 8 codecs exchange millimetres.

To select a writer explicitly, pass both `backend` and `units` to
`brep_json_context`. Missing units, an unavailable codec, and unsupported
geometry raise errors at the serialization call.

Use [`Brep.to_interchange_data`][compas.geometry.Brep.to_interchange_data]
and [`Brep.from_interchange_data`][compas.geometry.Brep.from_interchange_data]
for the plain payload exchanged with tools such as the standalone Rhino 8
codec.

### Attributes on BRep topology

Vertices, edges, and faces expose a mutable `attributes` dictionary.
Use JSON-compatible values, including nested lists and dictionaries.
For example, extend the BRep in the preceding example before saving it.

```python
face = brep.faces[0]
face.attributes["material"] = "steel"
face.attributes["analysis"] = {"load_case": "wind", "zones": [1, 3]}
brep.to_json("attributed-brep.json")
```

With an attribute-aware codec, repeated queries for the same element
share its dictionary. The JSON file preserves the element's GUID and
attributes. The codec binds them to the corresponding native element
when loading the BRep.

## Working Sessions

One of the most useful features of the serialization meshanisms provided by the data package is the ability to store and load entire COMPAS working sessions.

```python
# script A

import compas
from compas.datastructures import Mesh
from compas.geometry import Pointcloud, Box

box = Box.from_width_height_depth(1, 1, 1)
mesh = Mesh.from_poyhedron(12)

boxes = []
for point in Pointcloud.from_bounds(10, 10, 10, 100):
    boxcopy = box.copy()
    boxcopy.frame.point = point

session = {"mesh": mesh, "boxes": boxes}
compas.json_dump(session, "session.json")
```

```python
# script B

import compas

session = compas.json_load("session.json")
mesh = session["mesh"]
boxes = session["boxes"]
```

Note that if you are working in Python 3.6 or higher, you could add some type information to script B
such that your editor knows what kind of objects have been loaded,
which will help with IntelliSense and code completion.

```python
# script B

from typing import List
import compas
from compas.datastructures import Mesh
from compas.geometry import Box

session = compas.json_load("session.json")
mesh: Mesh = session["mesh"]
boxes: List[Box] = session["boxes"]
```

## BRep interchange

Use [`Brep.to_interchange_data`][compas.geometry.Brep.to_interchange_data]
and [`Brep.from_interchange_data`][compas.geometry.Brep.from_interchange_data]
to exchange BReps between installed backend codecs. The interchange
document uses the `compas.brep.interchange` identifier and version 1.
The ordinary COMPAS data interface handles persistence of COMPAS objects.

```python
import json

from compas.geometry import Brep


def export_brep(brep: Brep, backend: str) -> str:
    return json.dumps(brep.to_interchange_data(backend=backend, units="mm"), allow_nan=False)


def import_brep(text: str, backend: str) -> Brep:
    return Brep.from_interchange_data(json.loads(text), backend=backend)
```

Choose the writer for the source's native geometry and the reader for the
destination kernel. Declare the units the source coordinates already use.
Each codec determines which geometry, units, and tolerances it can handle.
The packaged machine-readable schema is
`compas.geometry.brep/brep-interchange-v1.schema.json`.

## Inheritance

When working with custom classes that inherit from COMPAS datastructures, COMPAS will encode the inheritance chain in the serialized data. This allows the object to be reconstructed using the closest available superclass if the custom class is not available in the environment where the data is loaded.
For example, a user can create a custom mesh class and serialize it to JSON:

```python
from compas.datastructures import Mesh
from compas import json_dump


class CustomMesh(Mesh):
    def __init__(self, *args, **kwargs):
        super(CustomMesh, self).__init__(*args, **kwargs)
        self.custom_mesh_attr = "custom_mesh"

    @property
    def __data__(self):
        data = super(CustomMesh, self).__data__
        data["custom_mesh_attr"] = self.custom_mesh_attr
        return data

    @classmethod
    def __from_data__(cls, data):
        obj = super(CustomMesh, cls).__from_data__(data)
        obj.custom_mesh_attr = data.get("custom_mesh_attr", "")
        return obj


# Create and serialize a custom mesh
custom_mesh = CustomMesh(name="test")
json_dump(custom_mesh, "custom_mesh.json")
```

If another user loads "custom_mesh.json" in an environment where the CustomMesh class is not available, COMPAS will reconstruct the object as an instance of its closest available superclass, which in this case is the regular Mesh class:

```python
from compas.datastructures import Mesh
from compas import json_load

mesh = json_load("custom_mesh.json")
assert isinstance(mesh, Mesh)  # This will be True
```
