# Zensical

Zensical turns the public Markdown in `website/` into a browsable site with navigation and search. Internal development and agent guidance lives under `docs/`.

## Configuration in this template

`zensical.toml` points `docs_dir` at `website` and defines the navigation and metadata. The mise `docs` task starts a local preview through `uvx`. The documentation workflow builds the site into `site/` and deploys eligible builds to GitHub Pages.

## Preview and build

Run these from the repository root. Stop the preview before building separately.

```bash
mise run docs
uvx zensical build --clean --strict
```

Open the local URL printed by the preview. A strict build treats warnings as failures, which helps catch broken references and configuration problems before publishing.

## Customize the site

Update the project name, repository URL, canonical site URL, and navigation in `zensical.toml` for your derived repository. Add relative Markdown links between pages. [Write and publish your docs](../../how-to/publish-docs.md) · [Zensical navigation](https://zensical.org/docs/setup/navigation/)
