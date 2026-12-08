# Development Workflow

## Setup

To set up a developer environment

1. Fork [the repository](https://github.com/compas-dev/compas) and clone the fork. See [Fork a repo](https://help.github.com/articles/fork-a-repo/) for more information.

2. Install the locked development environment:

   ```bash
   cd path/to/compas
   uv sync --frozen --extra dev --extra docs
   ```

3. Make sure all tests and checks pass. The Invoke tasks are convenient local
   aliases:

   ```bash
   uv run invoke check
   uv run invoke typecheck
   uv run invoke test
   uv run invoke docs
   ```

   The underlying direct commands are the authoritative CI contract:

   ```bash
   uv run ruff check .
   uv run ruff format --check .
   uv run pyright
   uv run pytest
   uv run mkdocs build --strict
   ```

## Making changes

1. Create a branch for your contributions.

   Prefix your branch name with the type of contribution you are making (e.g. `feature-`, `bugfix-`, `doc-`, etc), followed by a short title of the proposed changes.

   ```
   git branch feature-new-method
   git checkout feature-new-method
   ```

2. Making and pushing changes.

   Go ahead and make a few changes to the project using your favorite text editor. When you're ready to submit your changes, stage and commit your changes. Please use clear commit messages detailing the changes made.

   ```bash
   git add .
   git commit -m "add functionality X to compas"
   git push origin feature-new-method
   ```

   You can continue to make more changes, and take more commit snapshots.

3. Keeping your branch up to date.

   If you are working on a branch for a longer period of time, it is a good idea to keep your branch up to date with the main branch. This way, you can avoid merge conflicts when you submit your changes through a pull request.

   ```bash
   git checkout main
   git pull origin main
   git checkout feature-new-method
   git merge main
   ```

   If there are any conflicts, you will have to resolve them manually. Once you are done, you can push your changes to your fork.

   ```bash
   git push origin feature-new-method
   ```

## Submitting a PR

!!! note

    The smaller the PR, the easier it is to review and merge. If you are working on a larger feature, consider splitting it up into multiple PRs. This will make it easier for us to review your changes and provide feedback. Alternatively, you can open a draft PR to get feedback on your work in progress.

Once you are done making changes, you have to submit your contribution through a pull request (PR).
The procedure for submitting a PR is the following.

1. Please merge the `main` branch into your feature branch and resolve any conflicts (see above).

2. Make sure all tests still pass, the code is free of lint, and the
   documentation builds strictly. You may run the convenience tasks:

   ```bash
   uv run invoke check
   uv run invoke typecheck
   uv run invoke test
   uv run invoke docs
   ```

   Or run the authoritative commands directly:

   ```bash
   uv run ruff check .
   uv run ruff format --check .
   uv run pyright
   uv run pytest
   uv run mkdocs build --strict
   ```

3. Add yourself to `AUTHORS.md`.

4. Summarize the changes you made in `CHANGELOG.md` in the `Unreleased` section under the most fitting heading (e.g. `Added`, `Changed`, `Removed`).

5. Commit your changes and push your branch to GitHub.

   ```bash
   git add .
   git commit -m "add functionality X to compas"
   git push origin feature-new-method
   ```

5) Create a [pull request](https://help.github.com/articles/about-pull-requests/).

   - Give your PR a title and describe your change in a few sentences.
   - If your PR fixes an issue, add `Fixes #123` to the description, where `123` is the issue number.
   - If your PR adds a new feature, add `New feature` to the description.
   - If your PR fixes a bug, add `Bug fix` to the description.
   - If your PR changes the API, add `Breaking change` to the description.

6) Wait for the tests to pass and for the code to be reviewed.

   We review pull requests as soon as we can, typically within a week. If you get no review comments within two weeks, feel free to ask for feedback by adding a comment on your PR (this will notify maintainers). Thank you!

## Preparing a release

Maintainers can start release preparation from a local checkout using the
authenticated GitHub CLI (`gh`).

```bash
uv run invoke release major
```

Choose `patch`, `minor`, or `major`. The command runs the
[prepare release workflow](https://github.com/compas-dev/compas/actions/workflows/prepare-release.yml)
against `main` on GitHub. The workflow uses the source already on GitHub,
bumps the version and changelog, and opens a release pull request. Review
and merge that pull request to start the publishing workflow.

## Candidate wheel artifacts

The Linux Python 3.12 build is the producer for the core wheel used by the
framework-wide candidate integration gate. The build creates the wheel from a
clean `git archive`, verifies its contents and installed typing contract, and
then uploads that same file as the `candidate-linux-py312` Actions artifact.
The upload step does not rebuild the distribution and runs only after the
verification step succeeds.

The artifact contains exactly one wheel and is retained for 14 days. Its
workflow run, source commit, artifact identifier, archive digest, wheel
filename, and wheel digest are recorded separately in the framework candidate
manifest. The framework gate accepts the artifact only when all recorded
provenance and digests match. Producing this artifact does not publish or
release COMPAS.
