# Make the project yours

GitHub gives your repository the name you chose when you created it. The copied files still identify the original template and its maintainer. Update the items below before sharing your repository or publishing its site.

## Rename the project

| File | What to replace |
| --- | --- |
| `README.md` | Set the project title and description. Update the Docs badge, setup and testing links, and Sponsor destination. If this repository is an app or library, replace **Use this template** with the way people should get or use your project. |
| `.devcontainer/devcontainer.json` | Set `name` to the name you want developers to see when they open the container in VS Code. |
| `website/index.md` | Rewrite the title and introduction. Replace the template creation button and update the links to your own onboarding pages. |
| `website/get-started/create-a-project.md` | Replace the original **Use this template on GitHub** link and instructions with the way contributors should obtain your project. If you remove this page, update `nav` and any links to it. |
| `pyproject.toml`, after `uv init` | Review `[project].name`, `description`, `authors` if present, and any project URLs you add. For an installable project, check `[project.scripts]` if present and the import package under `src/`. If you rename a package, update imports and command entry points that refer to it. |

If you created a uv workspace, check the metadata in each member's `pyproject.toml`. After Python metadata changes, run `uv sync` from the project root and review the updated `uv.lock`. For an installable CLI, run its entry point to confirm it still works.

## Update the site identity

Edit these fields under `[project]` in `zensical.toml`.

| Field | What to set |
| --- | --- |
| `site_name` and `site_description` | The title and short description of your own docs site. |
| `site_url` | Your published docs URL, including the repository path if your Pages site uses one. |
| `site_author` and `copyright` | The author metadata and footer text for your docs site. Keep the original license notices when you reuse the template. |
| `repo_name` and `repo_url` | Your `OWNER/REPOSITORY` and its GitHub URL. |
| `edit_uri` | The path to the docs on your default branch. For example, use `edit/main/website/` when your default branch is `main` and your public Markdown lives in `website/`. |

Check the links under `website/` as you adapt its content. Start with `website/contributing.md`, which links to the template's issue chooser and sponsor, and `website/reference/index.md`, which links to its license. The Funding and CODEOWNERS reference pages also show the inherited account. Replace links that should lead to your own repository, and keep upstream links where you mean to credit or refer to the template.

## Replace maintainers and contact details

| File | What to replace |
| --- | --- |
| `.github/CODEOWNERS` | Replace the default `*` owner with a GitHub user or team that has write access to your repository. [Code owners](../reference/github/codeowners.md) |
| `.github/FUNDING.yml` | Replace the `github` account with your GitHub Sponsors account, configure another funding destination, or remove the file if you don't use sponsorship. [Funding links](../reference/github/funding.md) |
| `.github/CODE_OF_CONDUCT.md` | Under **Reporting an Issue**, replace the email address with a monitored contact for your project. Keep the Contributor Covenant attribution. [Code of conduct](../reference/github/code-of-conduct.md) |
| `LICENSE` | Retain the original copyright and permission notices for copied material as required by the [MIT License](https://opensource.org/license/mit). This file is separate from the website footer. |

The reporting address is visible wherever you publish the file. Choose a contact you intend to share. If your default branch or GitHub Pages domain differs from the template, review the branch filters and Pages settings for your repository. [Configure your GitHub repository](../how-to/configure-github.md)

## Check for inherited values

From your repository root, search for the old owner, project title, docs domain, and reporting contact. Replace the placeholder terms with the original values from your checkout. This command lists matching tracked files without printing the lines.

```bash
git grep -Iil -F -e 'OLD_OWNER' -e 'OLD_PROJECT_NAME' -e 'OLD_DOCS_HOST' -e 'OLD_CONTACT'
```

Review each result before replacing it. Search new files in your editor as well, because `git grep` normally searches tracked files. Confirm `git remote -v` points to your repository. Preview the site with `mise run docs` and open the README's docs links and the site's **Edit this page** link. After publishing, check the live site and the issue, sponsor, and contact destinations you configured.
