# Development

Run commands from the repository root in a shell with mise activated. Use the checkout's tool declarations, hook configuration, and CI workflows to confirm tool versions and task behavior.

## Setup

### Local development

1. Install Git and mise.

2. Activate mise in your shell with `eval "$(mise activate zsh)"` for Zsh or `eval "$(mise activate bash)"` for Bash. Add the same line to your shell startup file to activate it in future terminals.

3. Review the project's mise configuration, then run:

   ```sh
   mise trust mise.toml
   mise install
   ```

   The first command records trust for the project configuration. The second installs the declared tools.

### Dev Container

1. Install Docker, VS Code, and the Dev Containers extension.
2. Open the checkout and select **Dev Containers: Reopen in Container**. The image sets up mise activation in Bash and Zsh. The post-create command trusts the project configuration and installs its tools.

The mise shell-entry hook can install Commitizen and install or replace local Git hooks. See [Hooks and CI](#hooks-and-ci) for manual hook installation.

## Common commands

- Preview the public site with `mise run docs`.
- Build the public site locally with `uvx zensical build --clean`. This regenerates the site output. Previewing or building can fetch Zensical.
- Use `uv sync --locked` to set up the Python environment from the lockfile. Use `mise run sync` for an intentional dependency upgrade that can rewrite the lockfile.

## Demo project

Run `mise run demo` from the repository root to open the demo menu. The project has its own environment and lockfile and imports the local InputFlow package as an editable dependency.

Add demos to the `DEMOS` menu in [the examples package](../examples/src/inputflow_examples/__init__.py). Each demo should exercise InputFlow through its public API.

## Checks by file type

### Markdown

Run `rumdl check AGENTS.md docs` for the internal documentation. Pass other Markdown paths explicitly when they change.

### TOML

Run `tombi lint <paths>` to check TOML or `tombi format <paths>` to rewrite it. The hook suite also validates TOML syntax.

### JSON and web files

Run `biome check <paths>` for lint and formatting checks. The hook suite also validates JSON syntax.

### YAML

Run `prek run check-yaml --files <paths>` to validate YAML syntax.

### Python

Run `ruff check .` for lint, `ruff format --check .` for formatting, and `ty check` for types. The configured Ruff hooks can rewrite files.

Run the standard-library tests with `uv run --locked python -m unittest discover -s tests`.

### Shell scripts

Run `shellcheck scripts/*.sh` to lint the repository's Bash scripts.

## Hooks and CI

- Configure hooks in [`prek.toml`](../prek.toml). The `builtin` group uses checks bundled with prek. The other groups pin tool-specific hooks to upstream revisions.
- Install the configured pre-commit and commit-msg hooks with `prek install`. This writes local Git hooks. Commitizen checks commit messages at the commit-msg stage.
- Run `prek run --all-files` to check tracked files. Use `prek run --files <paths>` to include untracked files, or `prek run <hook-id> --files <paths>` to select a hook. Hooks can fetch tools and rewrite files. Inspect any changes before proceeding.
- The repository CI workflow invokes Prek across tracked files. Gitleaks is installed through mise for manual use and has no configured hook or CI invocation.

## Public site deployment

Build the site locally before publishing. The documentation workflow builds the public site on qualifying pull requests and deploys to GitHub Pages on qualifying pushes to `main` or `master`. Publishing requires GitHub Pages configured to use GitHub Actions. After deployment, check the build and deploy jobs and open the published page.

Zensical reads `website/`. The documentation workflow watches `website/**`, the workflow definition, and the Zensical configuration.
