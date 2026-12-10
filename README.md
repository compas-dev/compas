# COMPAS

[![Made with COMPAS](https://compas.dev/badge.svg)](https://compas.dev/mission-control/#compas)
[![build](https://github.com/compas-dev/compas/actions/workflows/build.yml/badge.svg?branch=main)](https://github.com/compas-dev/compas/actions/workflows/build.yml)
[![codecov](https://codecov.io/github/compas-dev/compas/graph/badge.svg?token=wpkfew9szQ)](https://codecov.io/github/compas-dev/compas)
[![PyPI](https://img.shields.io/pypi/v/compas.svg)](https://pypi.org/project/compas/)
[![conda-forge](https://img.shields.io/conda/vn/conda-forge/compas.svg)](https://anaconda.org/conda-forge/compas)
[![Python versions](https://img.shields.io/pypi/pyversions/compas.svg)](https://pypi.org/project/compas/)
[![pip downloads](https://img.shields.io/pypi/dm/compas)](https://pypi.org/project/compas/)
[![conda downloads](https://img.shields.io/conda/dn/conda-forge/compas)](https://anaconda.org/conda-forge/compas)
[![License](https://img.shields.io/github/license/compas-dev/compas.svg)](LICENSE)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.2594510.svg)](https://doi.org/10.5281/zenodo.2594510)

**COMPAS** is an open-source, Python-based framework for computational research
and collaboration in architecture, engineering, digital fabrication and
construction.

This repository contains the core library: geometry, data structures,
serialization, plugins and scene management, independent of any CAD host.
Dedicated packages integrate it with
[Rhino](https://github.com/compas-dev/compas_rhino),
[Grasshopper](https://github.com/compas-dev/compas_ghpython) and
[Blender](https://github.com/compas-dev/compas_blender), and a growing
collection of extensions is listed in
[COMPAS Mission Control](https://compas.dev/mission-control/).

## Installation

```bash
pip install compas
```

or

```bash
conda install -c conda-forge compas
```

Requires Python 3.9 or newer. See [Installation](https://compas.dev/compas/latest/getting-started/installation/)
for more options, and [Upgrading from COMPAS 2](https://compas.dev/compas/latest/getting-started/migration/)
for what changed in COMPAS 3.

## Documentation

- [First steps](https://compas.dev/compas/latest/getting-started/first-steps/)
- [Examples](https://compas.dev/compas/latest/examples/)
- [API reference](https://compas.dev/compas/latest/reference/)

## Questions and feedback

Ask questions on the [forum](https://forum.compas-framework.org/) and report
bugs on the [issue tracker](https://github.com/compas-dev/compas/issues).

## Contributing

See the [development guide](https://compas.dev/compas/latest/background/) and
the [changelog](CHANGELOG.md).

## Citing

If you use COMPAS in your research, please [cite it](https://compas.dev/compas/latest/getting-started/citing/).

## License

MIT; see [LICENSE](LICENSE). COMPAS is developed by the `compas-dev` core team
with contributions from the open-source community; see [AUTHORS.md](AUTHORS.md).
