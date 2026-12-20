"""Check that the public API of COMPAS 3.0.0 still works.

`fixtures/api/compas-3.0.0.json` records the public API of COMPAS 3.0.0, as
`api_snapshot.py` describes it. Until COMPAS 4, every name in it must stay
accessible, directly or as a deprecated alias,
and every call it allowed must stay valid.
"""

import importlib
import inspect
import json
import warnings
from pathlib import Path

import pytest  # pyright: ignore[reportMissingImports]
from api_snapshot import Kind
from api_snapshot import format_parameters
from api_snapshot import is_compas_function
from api_snapshot import parameters
from api_snapshot import parse_parameters

BASELINE = Path(__file__).parent / "fixtures" / "api" / "compas-3.0.0.json"
POSITIONAL = (Kind.POSITIONAL_ONLY, Kind.POSITIONAL_OR_KEYWORD)
NAMED = (Kind.POSITIONAL_ONLY, Kind.POSITIONAL_OR_KEYWORD, Kind.KEYWORD_ONLY)


def incompatible_parameters(old, new):
    """Return how the new parameters reject a call that the old ones accepted."""
    problems = []
    new_by_name = {param.name: param for param in new}
    new_kinds = {param.kind for param in new}
    old_positional = [param for param in old if param.kind in POSITIONAL]
    new_positional = [param for param in new if param.kind in POSITIONAL]

    for index, param in enumerate(old_positional):
        if index >= len(new_positional):
            if Kind.VAR_POSITIONAL not in new_kinds:
                problems.append(f"positional parameter {param.name!r} was removed")
            continue
        replacement = new_positional[index]
        if param.kind is Kind.POSITIONAL_OR_KEYWORD and (replacement.name != param.name or replacement.kind is not param.kind):
            problems.append(f"positional parameter {param.name!r} became {replacement.name!r}")
        elif param.has_default and not replacement.has_default:
            problems.append(f"parameter {param.name!r} lost its default")

    for param in old:
        if param.kind is Kind.KEYWORD_ONLY:
            replacement = new_by_name.get(param.name)
            if replacement is None or replacement.kind not in (Kind.KEYWORD_ONLY, Kind.POSITIONAL_OR_KEYWORD):
                if Kind.VAR_KEYWORD not in new_kinds:
                    problems.append(f"keyword parameter {param.name!r} was removed")
            elif param.has_default and not replacement.has_default:
                problems.append(f"parameter {param.name!r} lost its default")
        elif param.kind in (Kind.VAR_POSITIONAL, Kind.VAR_KEYWORD) and param.kind not in new_kinds:
            problems.append(f"parameter {param.name!r} was removed")

    known = {param.name for param in old} | {param.name for param in new_positional[: len(old_positional)]}
    for param in new:
        if param.name not in known and param.kind in NAMED and not param.has_default:
            problems.append(f"new required parameter {param.name!r}")
    return problems


def static_member(cls, name):
    for base in inspect.getmro(cls):
        if name in vars(base):
            return vars(base)[name]
    return None


def function_of(member):
    if isinstance(member, (classmethod, staticmethod)):
        return member.__func__
    return member if is_compas_function(member) else None


def incompatible_member(cls, name, old):
    try:
        getattr(cls, name)
    except AttributeError:
        return ["was removed"]
    member = static_member(cls, name)
    if old["kind"] == "property":
        if old["settable"] and isinstance(member, property) and member.fset is None:
            return ["is no longer settable"]
        return []
    function = function_of(member)
    if "signature" in old and function is not None:
        return incompatible_parameters(parse_parameters(old["signature"]), parameters(function))
    return []


def incompatibilities(module_name, name, old):
    """Return how a public name of COMPAS 3.0.0 no longer works as it did."""
    path = f"{module_name}.{name}"
    try:
        obj = getattr(importlib.import_module(module_name), name)
    except (ImportError, AttributeError):
        return [f"{path} was removed"]
    if old["kind"] == "class":
        if not inspect.isclass(obj):
            return [f"{path} is no longer a class"]
        return [f"{path}.{member} {problem}" for member, spec in old["members"].items() for problem in incompatible_member(obj, member, spec)]
    if old["kind"] == "function" and is_compas_function(obj):
        return [f"{path}: {problem}" for problem in incompatible_parameters(parse_parameters(old["signature"]), parameters(obj))]
    return []


@pytest.mark.parametrize(("module_name", "names"), json.loads(BASELINE.read_text(encoding="utf-8")).items())
def test_public_api_of_compas_3_0_0_still_works(module_name, names):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        problems = [problem for name, spec in names.items() for problem in incompatibilities(module_name, name, spec)]
    assert not problems, "\n".join(problems)


@pytest.mark.parametrize(
    "signature",
    ["()", "(self, x, y=..., *args, z, w=..., **kwargs)", "(a, /, b=..., *, c=...)", "(a, b=..., /)", "(*, key)"],
)
def test_signatures_survive_a_round_trip(signature):
    assert format_parameters(parse_parameters(signature)) == signature


@pytest.mark.parametrize(
    ("old", "new", "problem"),
    [
        ("(points, T)", "(points, T, *, use_numpy=...)", None),
        ("(points, T)", "(points, matrix)", "positional parameter 'T' became 'matrix'"),
        ("(points, T)", "(points)", "positional parameter 'T' was removed"),
        ("(points, T)", "(points, T, w)", "new required parameter 'w'"),
        ("(x, y=...)", "(x, y)", "parameter 'y' lost its default"),
        ("(self, *, vertexcolor=...)", "(self, **kwargs)", None),
        ("(self, *, vertexcolor=...)", "(self, *, vertex_color=...)", "keyword parameter 'vertexcolor' was removed"),
    ],
)
def test_incompatible_parameters_are_reported(old, new, problem):
    problems = incompatible_parameters(parse_parameters(old), parse_parameters(new))
    assert problems == ([problem] if problem else [])
