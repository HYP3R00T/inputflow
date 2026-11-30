# Maintain project metadata

Use **Inputflow** in display names and `inputflow` in repository paths and Python project metadata.

- Update the project introduction in `README.md` and `website/index.md` together.
- Set the VS Code Dev Container display name in `.devcontainer/devcontainer.json`.
- Keep the repository links and edit path in `zensical.toml` in sync with GitHub. If the published URL changes, update `site_url` before the next deployment.
- When adding Python metadata, set `[project].name` to `inputflow` in `pyproject.toml`. Run `uv sync` and review the generated lockfile.

See [Configure GitHub](../how-to/configure-github.md) for repository settings and [Write and publish your docs](../how-to/publish-docs.md) for site checks and deployment.
