# Issue templates

When someone selects **Issues → New issue**, GitHub reads the files in `.github/ISSUE_TEMPLATE/` on the default branch. The template provides two YAML forms and a separate configuration file for the chooser.

| File | What it controls |
| --- | --- |
| `bug_report.yml` | The [bug report form](bug-report-form.md) for a reproducible problem. |
| `feature_request.yml` | The [feature request form](feature-request-form.md) for an unmet need or proposed improvement. |
| `config.yml` | The chooser's blank-issue option and any links to other places to ask for help. |

## Change the chooser

The template sets `blank_issues_enabled: false` and defines no contact links. GitHub still shows a **Maintainers only** blank-issue option to people with write access or higher. Set `blank_issues_enabled` to `true` to show the option to everyone with access. Add a `contact_links` list when a request belongs elsewhere, such as in a support forum. Each entry needs a `name`, `url`, and `about` description. [GitHub's chooser configuration](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/configuring-issue-templates-for-your-repository#configuring-the-template-chooser)

Keep the individual forms in the same folder and make sure the labels named in their YAML files exist in your repository. Once your changes are on the default branch, open **Issues → New issue** and verify that both forms and any contact links appear. If the **Issues** tab is missing, check that issues are enabled in [your repository settings](../../how-to/configure-github.md).
