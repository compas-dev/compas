# Gaussian Splats

[Gaussian splatting](https://repo-sam.inria.fr/fungraph/3d-gaussian-splatting/)
represents a scene as millions of small, semi-transparent 3D Gaussians, the
splats. They are trained from photographs and rendered in real time.
[`GaussianSplats`][compas.geometry.GaussianSplats] stores a set of splats
in NumPy arrays, so that they can be loaded, inspected, edited, transformed,
and saved together with other COMPAS geometry.

Each splat has

- a position, the center of the Gaussian,
- three scales, its standard deviations along its local axes,
- a rotation, the orientation of its local axes as a unit quaternion
  $(w, x, y, z)$,
- an opacity between 0 and 1,
- spherical harmonic coefficients, which describe its color as seen from
  different directions.

## Reading and writing PLY files

Most training tools write splats to PLY files, in the layout of the reference
implementation of Gaussian splatting.

```python
from compas.geometry import GaussianSplats

splats = GaussianSplats.from_ply("scene.ply")
print(len(splats), splats.degree)

splats.to_ply("scene-edited.ply")
```

## Reading and writing SPZ files

[SPZ](https://github.com/nianticlabs/spz) is a compressed format for splats,
about ten times smaller than PLY according to its authors. It stores positions
as fixed-point numbers and the other values with 8 bits or less, so writing SPZ
loses some precision.

```python
splats = GaussianSplats.from_spz("scene.spz")
splats.to_spz("scene-edited.spz")
```

Versions 2 and 3 of SPZ are read and written with the Python standard library.
Version 4 uses Zstandard compression and requires Python 3.14 or newer, or the
[`zstandard`](https://pypi.org/project/zstandard/) package. Use
[`read_spz`][compas.files.read_spz] and [`write_spz`][compas.files.write_spz]
for more control over the encoding.

Neither format defines a coordinate system. SPZ files of Niantic usually have
their Y axis pointing up and their Z axis pointing backwards, whereas PLY files
of training tools usually have their Y axis pointing down and their Z axis
pointing forwards. A rotation of 180 degrees about the X axis converts between
the two.

## Inspecting and selecting splats

The values of the splats are NumPy arrays, which can be used for queries and
selections.

```python
import numpy as np

from compas.geometry import Box

box = Box(10)
inside = np.array(box.contains_points(splats.positions.tolist()))
opaque = splats.opacities > 0.1

cropped = splats.select(inside & opaque)
```

[`colors`][compas.geometry.GaussianSplats.colors] gives the base color of
each splat, and [`to_pointcloud`][compas.geometry.GaussianSplats.to_pointcloud]
converts the centers to a point cloud, for example for a quick preview in a
CAD environment.

## Transforming splats

Splats can be transformed by translations, rotations, reflections, and uniform
scaling. The colors are rotated with the splats, so that their appearance does
not change.

```python
from math import pi

from compas.geometry import Rotation

# Splats trained from photographs often have their Y axis pointing down.
# Rotate them to make Z point up.
splats.transform(Rotation.from_axis_and_angle([1, 0, 0], -pi / 2))
```

Non-uniform scaling and shear are not supported, because they would distort
the view-dependent colors.
