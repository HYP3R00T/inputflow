# Checks and automation

Use this overview to find when a check runs and which file controls it. [Run repository checks](../../how-to/run-checks.md) for the usual local workflow.

## Before a commit

- [Git hooks](pre-commit-hooks.md) explains what runs before a commit and what happens when a hook changes files.
- [Prek](prek.md) runs the configured file checks and describes the TOML and YAML hook configurations.
- [Commitizen](commitizen.md) validates commit messages.

## On a pull request or push to main

- [CI workflow](ci-workflow.md) explains when GitHub Actions runs the repository checks and where to find failures.

## When the website changes

- [Documentation workflow](documentation-workflow.md) explains the build, artifact upload, and Pages deployment.

## When Dependabot proposes an update

- [Dependabot](dependabot.md) explains how GitHub proposes dependency updates.
- [Dependabot policy workflow](dependabot-policy-workflow.md) explains when the template requests patch auto-merge and which settings affect it.
