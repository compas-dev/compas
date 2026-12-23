"""Record the public API of the imported `compas`.

The public API is every name in the `__all__` of `compas` and of its direct
packages and modules. For classes it includes the public methods, properties,
and attributes they define, and for functions and methods their signatures.
Signatures are written as Python parameter lists with `...` for every default,
for example `(self, x, y=..., *, z=..., **kwargs)`.

Run this module against the sources of a release to record its public API:

```bash
PYTHONPATH=<release>/src python tests/compas/api_snapshot.py > tests/compas/fixtures/api/compas-<version>.json
```
"""

import importlib
import inspect
import json
import pkgutil
from collections import namedtuple

import compas

Kind = inspect.Parameter
Param = namedtuple("Param", "name kind has_default")


def public_modules():
    """Return the names of `compas` and of its public direct packages and modules."""
    names = ["compas"] + [f"compas.{info.name}" for info in pkgutil.iter_modules(compas.__path__) if not info.name.startswith("_")]
    return [name for name in names if hasattr(importlib.import_module(name), "__all__")]


def parameters(function):
    """Return the parameters of a function."""
    return [Param(p.name, p.kind, p.default is not p.empty) for p in inspect.signature(function).parameters.values()]


def format_parameters(params):
    """Write parameters as a Python parameter list with `...` for every default."""
    tokens = []
    for index, param in enumerate(params):
        if param.kind is Kind.KEYWORD_ONLY and (index == 0 or params[index - 1].kind not in (Kind.KEYWORD_ONLY, Kind.VAR_POSITIONAL)):
            tokens.append("*")
        prefix = {Kind.VAR_POSITIONAL: "*", Kind.VAR_KEYWORD: "**"}.get(param.kind, "")
        tokens.append(prefix + param.name + ("=..." if param.has_default else ""))
        if param.kind is Kind.POSITIONAL_ONLY and (index + 1 == len(params) or params[index + 1].kind is not Kind.POSITIONAL_ONLY):
            tokens.append("/")
    return "(" + ", ".join(tokens) + ")"


def parse_parameters(text):
    """Read parameters written by `format_parameters`."""
    tokens = [token for token in text[1:-1].split(", ") if token]
    positional_only = tokens.count("/") > 0
    kind = Kind.POSITIONAL_ONLY if positional_only else Kind.POSITIONAL_OR_KEYWORD
    params = []
    for token in tokens:
        if token == "/":
            kind = Kind.POSITIONAL_OR_KEYWORD
        elif token == "*":
            kind = Kind.KEYWORD_ONLY
        elif token.startswith("**"):
            params.append(Param(token[2:], Kind.VAR_KEYWORD, False))
        elif token.startswith("*"):
            params.append(Param(token[1:], Kind.VAR_POSITIONAL, False))
            kind = Kind.KEYWORD_ONLY
        else:
            name, _, default = token.partition("=")
            params.append(Param(name, kind, bool(default)))
    return params


def is_compas_function(obj):
    return inspect.isfunction(obj) and obj.__module__.startswith("compas")


def describe_member(member):
    """Describe a class member as a `kind` and, for properties and methods, how it is used."""
    if isinstance(member, property):
        return {"kind": "property", "settable": member.fset is not None}
    if isinstance(member, (classmethod, staticmethod)):
        return {"kind": type(member).__name__, "signature": format_parameters(parameters(member.__func__))}
    if is_compas_function(member):
        return {"kind": "method", "signature": format_parameters(parameters(member))}
    return {"kind": "attribute"}


def describe(obj):
    """Describe a public name as a `kind` and, for classes and functions, how it is used."""
    if inspect.isclass(obj):
        members = {name: describe_member(member) for name, member in vars(obj).items() if not name.startswith("_") or name == "__init__"}
        return {"kind": "class", "members": dict(sorted(members.items()))}
    if is_compas_function(obj):
        return {"kind": "function", "signature": format_parameters(parameters(obj))}
    return {"kind": "value"}


def snapshot():
    """Return the public API of the imported `compas`."""
    api = {}
    for module_name in public_modules():
        module = importlib.import_module(module_name)
        api[module_name] = {name: describe(getattr(module, name)) for name in sorted(module.__all__)}
    return api


if __name__ == "__main__":
    print(json.dumps(snapshot(), indent=1))
