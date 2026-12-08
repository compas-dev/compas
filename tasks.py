import os
import sys

from compas_invocations2 import build
from compas_invocations2 import docs
from compas_invocations2 import mkdocs
from compas_invocations2 import tests
from invoke.collection import Collection
from invoke.context import Context
from invoke.exceptions import Exit
from invoke.tasks import task


@task
def typecheck(ctx):
    """Run static type checking."""
    ctx.run(f'"{sys.executable}" -m pyright --pythonpath "{sys.executable}"')


@task
def lint(ctx):
    """Run the non-mutating Ruff lint check."""
    ctx.run(f'"{sys.executable}" -m ruff check .')


@task
def format(ctx):
    """Format the configured repository files."""
    ctx.run(f'"{sys.executable}" -m ruff format .')


@task
def check(ctx):
    """Run the non-mutating Ruff lint and format checks."""
    ctx.run(f'"{sys.executable}" -m ruff check .')
    ctx.run(f'"{sys.executable}" -m ruff format --check .')


@task(help={"release_type": "Version component to bump. Choose patch, minor, or major."})
def release(ctx: Context, release_type: str) -> None:
    """Start the GitHub workflow that opens a release pull request from main."""
    if release_type not in ("patch", "minor", "major"):
        raise Exit("Choose patch, minor, or major for the release type.")
    ctx.run(f"gh workflow run prepare-release.yml --repo compas-dev/compas --ref main --raw-field release-type={release_type}")


ns = Collection(
    docs.help,
    check,
    lint,
    format,
    typecheck,
    release,
    mkdocs.docs,
    tests.test,
    tests.testdocs,
    build.clean,
)
ns.configure(
    {
        "base_folder": os.path.dirname(__file__),
    }
)
