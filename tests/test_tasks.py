from importlib.util import module_from_spec
from importlib.util import spec_from_file_location
from pathlib import Path
import sys

import pytest
from invoke.exceptions import Exit


spec = spec_from_file_location("compas_tasks", Path(__file__).parents[1] / "tasks.py")
assert spec
assert spec.loader
tasks = module_from_spec(spec)
spec.loader.exec_module(tasks)


class RecordingContext:
    def __init__(self):
        self.commands: list[str] = []

    def run(self, command: str) -> None:
        self.commands.append(command)


def test_lint_task_is_non_mutating_and_repository_wide():
    context = RecordingContext()

    tasks.ns["lint"].body(context)

    assert context.commands == [f'"{sys.executable}" -m ruff check .']


def test_check_task_matches_the_canonical_ruff_commands():
    context = RecordingContext()

    tasks.ns["check"].body(context)

    assert context.commands == [
        f'"{sys.executable}" -m ruff check .',
        f'"{sys.executable}" -m ruff format --check .',
    ]


@pytest.mark.parametrize("release_type", ("patch", "minor", "major"))
def test_release_task_dispatches_release_preparation(release_type):
    context = RecordingContext()

    tasks.ns["release"].body(context, release_type)

    assert context.commands == [f"gh workflow run prepare-release.yml --repo compas-dev/compas --ref main --raw-field release-type={release_type}"]


def test_release_task_rejects_an_unsupported_bump_before_dispatch():
    context = RecordingContext()

    with pytest.raises(Exit, match="Choose patch, minor, or major"):
        tasks.ns["release"].body(context, "prerelease")

    assert context.commands == []
