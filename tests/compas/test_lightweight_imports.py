"""Primitive geometry stays usable before a scientific backend is loaded."""

import subprocess
import sys


def test_geometry_import_does_not_require_scipy():
    script = """
import importlib.abc
import sys
class BlockScipy(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname == 'scipy' or fullname.startswith('scipy.'):
            raise ModuleNotFoundError('SciPy deliberately unavailable')
sys.meta_path.insert(0, BlockScipy())
from compas.geometry import Box, Frame, Point
from compas.linalg import transform_points_with_matrix4x4
assert Box(1).volume == 1
assert list(Point(1, 2, 3)) == [1, 2, 3]
assert transform_points_with_matrix4x4([[1, 2, 3]], Frame.worldXY().to_transformation().matrix) == [[1, 2, 3]]
assert not any(name == 'scipy' or name.startswith('scipy.') for name in sys.modules)
"""
    subprocess.run([sys.executable, "-c", script], check=True)


def test_geometry_import_does_not_require_mapbox_earcut():
    script = """
import importlib.abc
import sys
class BlockEarcut(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname == 'mapbox_earcut' or fullname.startswith('mapbox_earcut.'):
            raise ModuleNotFoundError('mapbox_earcut deliberately unavailable')
sys.meta_path.insert(0, BlockEarcut())
from compas.geometry import Box, Polygon
assert Box(1).volume == 1
assert abs(Polygon([[0, 0, 0], [1, 0, 0], [0, 1, 0]]).area - 0.5) < 1e-12
assert 'mapbox_earcut' not in sys.modules
"""
    subprocess.run([sys.executable, "-c", script], check=True)
