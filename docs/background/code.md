# Code Contributions

Use these conventions when writing and reviewing Core code. The
[development workflow](workflow.md) covers local checks and pull requests.

## Design goals

COMPAS aims to be a high-performance framework for production workflows, an
approachable foundation for developers, and a resource for learning and
teaching. Implementations should be clear enough that a beginning programmer
can follow the steps and understand the decisions.

## Contracts and compatibility

- Define what callers can rely on before changing the implementation. Specify
  accepted inputs, outputs, ordering, orientation, exceptions, and whether an
  operation changes or copies its inputs wherever those details affect use.
- Keep Core host-independent. Put host-specific behaviour in the integration
  package and use the shared [plugin contracts](plugins.md) at the boundary.
- Preserve the behaviour of released COMPAS 3.x APIs. When changing a public
  name, keep the old name working with a `DeprecationWarning` that names the
  replacement. Coordinate changes to the implementation, tests, docs,
  changelog, and internal callers.
- Treat saved data as a contract of its own. Test representative payloads from
  supported older versions. For Scene data, translate older names and
  historical defaults through `Scene.from_legacy_data()` and keep ordinary
  decoding on the current format.

## Algorithms and numerical behaviour

- Choose an established, peer-reviewed algorithm where one suits the problem.
  Cite the paper, standard, or authoritative reference near the implementation.
  Explain the assumptions, adaptations, and any limits on the domain or
  accuracy. For routine operations, a clear explanation of the invariant may
  be sufficient.
- Make units, coordinate frames, parameter directions, and topology explicit
  where they affect the result. For geometry represented in several ways,
  keep the defining geometry, discretisation, and rendering representation
  distinct in the public API.
- Choose tolerances for the quantity being compared and the scale at which
  the comparison is meaningful. Reuse `compas.tolerance.TOL` where its
  semantics match. Document the treatment of degeneracy and ambiguity.
- Use examples with known answers or an independent reference to check new
  algorithms. Include relevant edge cases such as near-degeneracy,
  large or small scales, and orientation changes. Check invariants such as
  endpoint order or transformation equivalence where the operation promises
  them.

## Performance and measurement

- Start with the clearest implementation that expresses the contract and
  meets the workload. Reuse established Core operations and add an
  abstraction when it gives callers a meaningful shared contract.
- Check the work done on common paths. Avoid repeated traversal,
  unnecessary copying or conversion, and eager computation when an existing
  representation can be used directly. Document what invalidates a cache
  and exercise each relevant invalidation path.
- Support performance claims with a reproducible comparison. Record the
  baseline, the revised implementation, the workload and input sizes, and
  the relevant environment. Include setup and conversion costs when callers
  pay them. Distinguish an isolated operation from an end-to-end workload
  and record regressions as well as improvements.

## Python conventions

Use the supported Python versions in `pyproject.toml`, the repository's Ruff
configuration, and the [typing conventions](typing.md). Prefer ordinary
Python protocols and direct code. Type annotations should describe the inputs
the runtime API accepts.

### Naming conventions

Use `CamelCase` for classes, `snake_case` for functions, methods, variables,
and modules, and `UPPER_CASE` for constants. Prefix private names with an
underscore. In domain APIs, follow established COMPAS names, including the
[Scene naming conventions](../getting-started/basics.visualisation.md#naming-convention-for-display-settings).
Use names that make it clear whether a value is a single item, a collection,
or a mapping.

### Line length

Use four spaces for indentation. The Ruff configuration in `pyproject.toml`
sets the line length. Break up an expression if naming its intermediate
values helps a reader follow the calculation.

### Imports

Group imports with a blank line between groups.

1. Python standard library imports
2. Third-party imports
3. Package-local imports

Use one imported name per line and explicit imports. Keep optional backend
imports inside the code that uses them so importing Core stays lightweight.

### Second-level imports

Export supported public names from their direct `compas.*` package and list
them in its `__all__`. This is the import path that applications should rely
on, such as `from compas.datastructures import Mesh`.

## Comments

Use names and structure to make each step readable. Add a comment where it
explains why the step exists, which invariant it protects, or what tradeoff
it makes. Put the explanation near the decision so both can be updated
together. Use a docstring for the public contract and a longer guide for
background that spans several functions or classes.

## Scene object settings

See [why scene objects share a serializer](../getting-started/basics.visualisation.md#why-scene-objects-share-a-serializer)
when adding or changing a saved Scene setting.

## Docstrings

Docstrings in the COMPAS ecosystem follow the [NumPy style](https://numpydoc.readthedocs.io/en/latest/format.html), with Markdown content for MkDocs and mkdocstrings.

Explain what the operation does and the applicable preconditions, return
values, and side effects. Keep examples small enough to run as doctests. Show
a complete path from imports and data to an observable result so that a
reader can repeat it independently.

```python
def rectangle_area(width: float, height: float) -> float:
    """Return the area of a rectangle.

    Parameters
    ----------
    width, height
        Dimensions in the same units.

    Returns
    -------
    float
        Area in squared input units.

    Examples
    --------
    >>> rectangle_area(2.0, 3.0)
    6.0

    """
    return width * height
```

## Testing contracts

Use the public entry point and assert a result, invariant, or documented error
that a caller can observe. Keep a regression case for a fixed bug. For changes
to saved data, test the supported old input and the resulting current-schema
round trip. For performance work, check that the revised path still produces
the expected result before comparing timings. See
[reviewing changes](workflow.md#reviewing-changes) for what to include in a pull request.

