<!-- Thank you for your pull request!  -->
<!-- Please start by describing your change in a few sentences. -->
<!-- You can erase any parts of this template not applicable to your Pull Request. -->

Follow the [code conventions](https://github.com/compas-dev/compas/blob/main/docs/background/code.md)
and include the [review evidence](https://github.com/compas-dev/compas/blob/main/docs/background/workflow.md#reviewing-changes)
that applies to the change. For example, give a reproduction for a bug fix,
the source and assumptions for a numerical method, or measured baseline and
revised workloads for a performance claim.

### What type of change is this?

- [ ] Bug fix in a **backwards-compatible** manner.
- [ ] New feature in a **backwards-compatible** manner.
- [ ] Breaking change: bug fix or new feature that involve incompatible API changes.
- [ ] Other (e.g. doc update, configuration, etc)

### Checklist

_Put an `x` in the boxes that apply. You can also fill these out after creating the PR. If you're unsure about any of them, don't hesitate to ask. We're here to help! This is simply a reminder of what we are going to look for before merging your code._

- [ ] I added a line to the `CHANGELOG.md` file in the `Unreleased` section under the most fitting heading (e.g. `Added`, `Changed`, `Removed`).
- [ ] I ran `uv run pytest` and all tests pass.
- [ ] I ran `uv run ruff check .` and `uv run ruff format --check .`.
- [ ] I ran `uv run pyright` and `uv run mkdocs build --strict`.
- [ ] I added new functions/classes and made them available on a second-level import, e.g. `compas.datastructures.Mesh`.
- [ ] I have added tests that prove my fix is effective or that my feature works.
- [ ] I have added necessary documentation (if appropriate)
