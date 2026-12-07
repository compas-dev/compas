import os

import compas


def test_public_api_names_resolve():
    for name in compas.__all__:
        assert hasattr(compas, name), name


def test_star_import_exports_data_helpers():
    namespace = {}
    exec("from compas import *", namespace)
    assert namespace["get"] is compas.get
    assert namespace["json_loads"] is compas.json_loads


def test_get_returns_local_sample_path():
    path = compas.get("faces.obj")
    assert path == os.path.join(compas.DATA, "faces.obj")
    assert os.path.exists(path)


def test_get_returns_repository_url_for_missing_files():
    url = compas.get("/does-not-exist.obj")
    assert url == "https://raw.githubusercontent.com/compas-dev/compas/main/src/compas/data/samples/does-not-exist.obj"


def test_reference_page_lists_the_public_api():
    from pathlib import Path

    page = Path(compas.HOME) / "docs" / "reference" / "compas.md"
    if not page.exists():
        return
    members = [line.strip()[2:] for line in page.read_text(encoding="utf-8").splitlines() if line.strip().startswith("- ")]
    assert sorted(members) == sorted(compas.__all__)
