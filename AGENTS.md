# Repository instructions

Read the [development guide](docs/development.md) for setup, tooling, checks, and deployment. Before implementation, consult the [design index](docs/designs/SITEMAP.md) and inspect the affected source, configuration, and tests.

When registering the first design, replace the design index's empty-state note and fenced example with the real entry. Update the index in the same change when a design's title, path, summary, or status changes. Track review and implementation status separately.

Keep developer and agent guidance under `docs/` and in this file. The README and `website/` serve end users. Leave them untouched during internal documentation maintenance. Update them when the task calls for a change to end-user material.

Preserve unrelated changes and accepted requirements. Work within the task's authorization. Staging, committing, pushing, installing tools or hooks, and deploying require authorization from the task or existing project policy. Keep credentials and private content out of docs and logs.

Run the relevant checks, review files rewritten by tooling, and report what was verified. Update the affected internal guidance and design status when the evidence changes.
