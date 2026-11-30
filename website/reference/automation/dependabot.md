# Dependabot

Dependabot opens version-update pull requests. The template configures it in `.github/dependabot.yml` for GitHub Actions and for uv-managed Python dependencies. The uv entry becomes relevant once the repository has Python dependency metadata.

## Template defaults

Both ecosystems are configured to check monthly at 09:00 in the `Asia/Kolkata` time zone, with a seven-day cooldown for newly released versions and a limit of two open version-update pull requests per ecosystem. Patch updates and minor updates have separate groups, and major version updates are ignored by the version-update policy. Pull requests are labeled by ecosystem and the commit-message prefix is `chore(deps)`.

## Review or customize updates

Read the dependency changelogs and the pull request's checks before you merge an update. A minor update can change behavior even when CI passes. For Python, check the application and the resolved dependencies in `uv.lock` when the update touches them.

Edit the entry for the relevant ecosystem to change the schedule, increase the pull request limit, or track dependencies in a different directory. If your project uses another package manager, update the uv entry to match it. The [Dependabot policy workflow](dependabot-policy-workflow.md) controls the separate auto-merge step for patch pull requests.

[Dependabot options](https://docs.github.com/en/code-security/reference/supply-chain-security/dependabot-options-reference) · [Manage Python dependencies](../../how-to/manage-python-dependencies.md)
