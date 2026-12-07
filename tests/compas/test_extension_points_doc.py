"""Keep the extension point reference in the documentation complete and current."""

import ast
import re
from pathlib import Path

import pytest

import compas

DOCUMENT = Path(compas.HOME) / "docs" / "background" / "extension-points.md"

pytestmark = pytest.mark.skipif(not DOCUMENT.exists(), reason="Requires a source checkout with documentation.")


def declared_extension_points():
    points = set()
    for path in Path(compas.HERE).rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.FunctionDef):
                continue
            for decorator in node.decorator_list:
                if isinstance(decorator, ast.Call) and getattr(decorator.func, "id", None) == "pluggable":
                    category = next((k.value.value for k in decorator.keywords if k.arg == "category"), None)
                    points.add((category, node.name))
    return points


def documented_extension_points():
    points = set()
    category = None
    for line in DOCUMENT.read_text(encoding="utf-8").splitlines():
        heading = re.match(r"### `([^`]+)`$", line)
        if heading:
            category = heading.group(1)
            continue
        row = re.match(r"\| `([^`]+)` \|", line)
        if row and category:
            points.add((category, row.group(1)))
    return points


def test_every_extension_point_is_documented():
    assert declared_extension_points() - documented_extension_points() == set()


def test_documented_extension_points_exist():
    assert documented_extension_points() - declared_extension_points() == set()
