# Development tools

Each page explains when to use the tool, which configuration the template supplies, and how to adapt it in your own repository.

## Environment and dependencies

- [Dev Container](dev-container.md) provides a shared development environment.
- [mise](mise.md) installs and exposes the repository's tools.
- [uv](uv.md) manages Python projects, dependencies, and environments.
- [EditorConfig](editorconfig.md) tells editors how to handle whitespace and indentation.

## Python

- [Ruff](ruff.md) lints and formats Python.
- [ty](ty.md) checks Python types.

## Markdown and the docs site

- [rumdl](rumdl.md) checks and formats Markdown.
- [Zensical](zensical.md) builds the public documentation site.

## Configuration files and shell scripts

- [Tombi](tombi.md) checks and formats TOML.
- [Biome](biome.md) handles JSON and supported web files.
- [ShellCheck](shellcheck.md) analyzes shell scripts.

## Git checks and secret scanning

- [Prek](../automation/prek.md) runs the configured checks.
- [Gitleaks](gitleaks.md) scans files or Git history for secrets when you run it.
