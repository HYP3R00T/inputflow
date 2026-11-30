# rumdl

rumdl checks and formats Markdown. Its diagnostics include a location and rule code, which help you find problems such as misplaced blank lines or inconsistent headings in the README and documentation.

## Configuration in this template

`rumdl.toml` selects the `standard` Markdown flavor and records the template's disabled rules. For example, it disables the line-length rule `MD013`, the raw HTML rule `MD033`, and the list indentation rule `MD007` so the repository can use four-space nesting. Prek registers the rumdl hook for applicable Markdown files.

## Check and fix Markdown

Run the check from the repository root. After applying fixes to an individual page, review the diff and run the check again for any remaining diagnostics.

```bash
rumdl check README.md docs website
rumdl fmt website/index.md
```

If your project adopts a different Markdown convention, update `rumdl.toml` and check a representative page in the terminal and the rendered [Zensical](zensical.md) site. The linter checks the source, and a site build can catch broken links and rendering problems. [rumdl commands](https://rumdl.dev/usage/cli/)
