<div align="center">

<h1>python-project-template</h1>

<p>A Python tooling template with a Dev Container, repository checks, and a documentation site.</p>

<p>
  <a href="https://python-template.hyperoot.dev/"><img alt="Docs" src="https://img.shields.io/badge/docs-online-0A66C2?style=for-the-badge" /></a>
  <a href="https://github.com/sponsors/HYP3R00T"><img alt="Sponsor" src="https://img.shields.io/badge/sponsor-GitHub-EA4AAA?style=for-the-badge&amp;logo=githubsponsors&amp;logoColor=white" /></a>
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/license-MIT-1F883D?style=for-the-badge" /></a>
</p>

<p><strong><a href="https://github.com/HYP3R00T/python-project-template/generate">Use this template →</a></strong></p>

</div>

## Features

- 🌍 An Ubuntu [Dev Container](https://containers.dev/) with Python and uv. The [setup script](scripts/setup.sh) installs the rest of the toolchain when the container is created.
- 🛠️ [mise](https://mise.jdx.dev/) manages tools and tasks inside the container or in a local shell. [EditorConfig](https://editorconfig.org/) shares formatting settings across compatible editors.
- ⚡ [uv](https://docs.astral.sh/uv/) initializes your Python project and manages dependencies, [Ruff](https://docs.astral.sh/ruff/) lints and formats Python, and [ty](https://docs.astral.sh/ty/) checks types.
- 🧹 [Tombi](https://tombi-toml.github.io/tombi/) checks TOML, [rumdl](https://rumdl.dev/) checks Markdown, [Biome](https://biomejs.dev/) checks web files, and [ShellCheck](https://www.shellcheck.net/) checks shell scripts.
- ✅ [Prek](https://prek.j178.dev/) runs the configured checks locally and in [GitHub Actions](https://docs.github.com/en/actions), including JSON and YAML validation.
- 🔒 Prek includes Git hooks for staged files and [Commitizen](https://commitizen-tools.github.io/commitizen/) checks commit messages against [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/). [Gitleaks](https://github.com/gitleaks/gitleaks) is available for manual secret scans.
- 🔁 [Dependabot](https://docs.github.com/en/code-security/concepts/supply-chain-security/dependabot-version-updates) is configured for monthly minor and patch updates to GitHub Actions and uv dependencies. A workflow can [auto-merge](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/automatically-merging-a-pull-request) patch updates when repository settings allow it.
- 📚 A [Zensical](https://zensical.org/docs/get-started/) documentation site to customize. The included workflow can publish docs changes after you configure [GitHub Pages](https://docs.github.com/en/pages) to use GitHub Actions.
- 🤝 [GitHub issue forms and a pull request template](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/about-issue-and-pull-request-templates), plus repository guidance for coding agents in [`AGENTS.md`](AGENTS.md).

## Quick start

1. Select **Use this template** on GitHub and clone the repository you create.

2. With [Docker](https://docs.docker.com/learn/) running, open your checkout in VS Code with the [Dev Containers extension](https://code.visualstudio.com/docs/devcontainers/containers) and choose **Dev Containers: Reopen in Container**.

3. Once the container is ready, initialize the Python project from your new repository’s root.

   ```bash
   uv init
   ```

From there, choose your package layout, dependencies, and test suite. The [setup guide](https://python-template.hyperoot.dev/get-started/development-environment/) covers both the Dev Container and local development. The [testing guide](https://python-template.hyperoot.dev/how-to/add-tests/) shows how to add and run tests.
