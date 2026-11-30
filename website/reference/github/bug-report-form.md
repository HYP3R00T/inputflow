# Bug report form

`.github/ISSUE_TEMPLATE/bug_report.yml` defines the **Bug Report** form. It adds a `[Bug]:` title prefix and requests the `bug` label. Choose it when something worked differently than expected and you can describe how to reproduce it. [Issue chooser](issue-templates.md)

## Fill out the form

Provide your operating system, installation method, the steps to reproduce the problem, and what actually happened. Include the command you ran and the first relevant error. The expected result, extra environment details, and any workaround give maintainers more context. Redact credentials and private information before attaching logs or screenshots.

The verification checklist requires reporters to confirm they searched for duplicates, can reproduce the problem, and included the relevant evidence. Testing the latest version is encouraged and is optional in the form.

## Adapt it for your project

Edit `body` to ask for the details you need to reproduce failures. For example, a command-line project might require its version and the exact command, while a library might ask for a short Python example. Set `validations.required` on individual fields only when you need the answer to triage the report. Set required checklist items under the relevant checkbox options. [GitHub's issue form syntax](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/syntax-for-issue-forms)
