"""Read JSON written by COMPAS 2.16."""

from pathlib import Path

import pytest

import compas
from compas.colors import Color
from compas.colors import ColorDict
from compas.geometry import Frame
from compas.geometry import Hyperbola

FIXTURES = Path(__file__).parent.parent / "fixtures" / "compas2"


def test_colordict():
    colors = compas.json_load(FIXTURES / "colordict.json")
    assert isinstance(colors, ColorDict)
    assert colors.default == Color.red()
    # JSON stored the keys as strings, and COMPAS 2 read them back as strings.
    assert dict(colors) == {"0": Color.blue(), "1,2": Color.green()}


def test_hyperbola_without_branch():
    hyperbola = compas.json_load(FIXTURES / "hyperbola.json")
    assert isinstance(hyperbola, Hyperbola)
    assert (hyperbola.major, hyperbola.minor, hyperbola.branch) == (3.0, 2.0, 1)
    assert hyperbola.frame == Frame([1, 2, 3], [0, 1, 0], [-1, 0, 0])


def test_scene_is_rejected():
    with pytest.raises(ValueError, match="Unknown scene fields"):
        compas.json_load(FIXTURES / "scene.json")
