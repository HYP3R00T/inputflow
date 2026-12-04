# InputFlow themes and picker presentation

- **Author** — hyperoot
- **Date** — 2026-12-04
- **Review status** — Proposed
- **Implementation state** — Theme loader and prompt presentation implemented. Preset resources and terminal legibility sign-off pending.

## Overview

InputFlow will ship a terminal-adaptive default and four opt-in accent presets for text input, single choice, and multiple choice. Developers will be able to select a preset or supply JSON that adjusts colors, emphasis, and markers. The prompts share a layout, so changing a theme keeps labels, focus, selection, and controls in predictable places.

This proposal carries forward the private inline frame and terminal color-depth policy from the [visual-layer design](inputflow-visual-layer.md). The [package foundation](inputflow-package-foundation.md) still governs prompt signatures and results, cancellation and interruption, transient rendering, terminal ownership, and cleanup. For the proposed theme release, this design defines the public theme API and JSON schema, preset roster, marker slots and profiles, picker geometry, and footer behavior. Text suggestions remain private. Use this design's fixtures for the revised contracts and the earlier verification record for the private checkpoint.

## The Problem

The default needs legible focus and selection cues, stable label alignment, and a footer that keeps the primary actions readable at 32 columns. In the current picker, a crowded footer makes useful actions harder to find, and terminal fonts can render selected and unselected marks with different visual weights. Movement and selection also need separate cues that remain visible without color.

Named palettes introduce a separate contrast problem. InputFlow draws over the user's terminal background, which may vary independently of the chosen preset. The design needs accents that work on representative light and dark canvases and a readable default that follows the terminal palette.

## Goals

- Make the default consistent across all three prompts. Keep focus and selection distinct, labels fixed during interaction, and footer actions readable at 80 and 32 columns.
- Bundle Nord, Dracula Classic, Rosé Pine main, and Catppuccin Mocha using shared InputFlow roles.
- Give CLI authors one JSON format for extending a preset or supplying a custom appearance, including Unicode markers.
- Keep focus and selection understandable in monochrome. Verify at least 4:1 marker contrast on both reference canvases and assess legibility in actual terminal sessions.

## Non-Goals

- Theme-controlled prompt geometry, terminal canvas colors, and custom key bindings expressed in theme JSON.
- New prompt types or changes to the existing prompt results, validation, key behavior, cancellation, or transient rendering.

## Open Questions

- How do the proposed accent shades and default hint dimming look in real terminal sessions on light and dark backgrounds?
- What redistribution terms and notices apply to the four named presets?

## Technical Plan

### Theme loading and resolution

Export `Theme` from [the package entry point](../../src/inputflow/__init__.py). Extend the keyword-only constructor in [the session](../../src/inputflow/_session.py) with `theme: str | Theme | None = None`. `None` uses the adaptive default. A string selects a bundled preset ID. `Theme.from_json(path)` reads a UTF-8 file, and `Theme.from_mapping(mapping)` accepts the equivalent decoded data. Both loaders validate and snapshot theme data before a prompt can acquire the terminal. The prompt method signatures stay the same.

Replace the former private style module `src/inputflow/_theme.py` with `src/inputflow/_themes/`. Put the validated, immutable theme model in `model.py`, loading of explicit paths and bundled resources in `load.py`, and merging and Prompt Toolkit style conversion in `resolve.py`. Package the four preset JSON files under `_themes/presets/` and read them as package resources so the same lookup works from an installed wheel.

Resolve the adaptive default, the selected preset or custom file's built-in base, and the custom fields in that order. Merge structured theme properties field by field. At construction, snapshot the resolved theme and copy the session style mapping separately. For each prompt, apply session and per-prompt legacy replacements in that order using the span coverage below. Resolve keys independently using the existing session and per-prompt precedence. The runner keeps its existing color-depth policy, ownership guard, and cleanup.

```text
Built-in preset ID or custom theme data
    -> load and validate -> resolve style roles and markers -> Session theme snapshot
    -> apply stored session style and current per-prompt style -> prepare prompt and frame
    -> Prompt Toolkit runner -> terminal output at the selected color depth
```

### Shared roles

| Role | Used for | Adaptive default |
| --- | --- | --- |
| `message` | Question or title | Terminal foreground, bold |
| `input` | Editable text | Terminal foreground |
| `option` | All picker labels | Terminal foreground |
| `focus` | Picker pointer and text input marker | Terminal cyan, bold |
| `selected` | Checked marker | Terminal green |
| `hint` | Suggestion, description, unchecked marker, count, action labels | Terminal foreground, dim |
| `key` | Names of keys in the footer | Terminal foreground |
| `error` | Validation message | Terminal red |

In particular, the focused label uses `option` and the pointer uses `focus`. A checked row uses `selected` on its checkbox whether it has focus or not. All labels get the same baseline contrast. Help can be quieter because the question, current row, and selected state are visible without it.

Themes set foreground colors and emphasis on spans. The terminal provides the canvas. Keep spacing, wrapping, and footer placement in the shared presentation layer. Keep key bindings in the session so the footer always describes the actual actions.

### Legacy style overrides

The shared roles above describe structured themes. The existing session and per-prompt `style=` mappings keep their seven role keys and historical span coverage. Each supplied legacy string replaces the whole style on its spans, including when the string is empty. Apply the session mapping first and the per-prompt mapping second.

| Legacy role | Spans affected |
| --- | --- |
| `focus` | Focused picker pointer and label, and the text input marker |
| `option` | Unfocused picker option labels |
| `hint` | Footer key names and action text |
| `message` | Prompt title |
| `input` | Occupied editable value cells |
| `selected` | Checked marker |
| `error` | Validation message |

Suggestions, descriptions, unchecked markers, and counts use their structured theme styles even when a legacy `hint` is present. The `key` role is configurable in theme data. Keep legacy backgrounds on styled visible fragments and leave spacer rows, separators, alignment padding, and unused terminal cells to the terminal.

### JSON format

```json
{
  "version": 1,
  "extends": "nord",
  "styles": {
    "focus": {"fg": "#4A8094", "bold": true},
    "hint": {"dim": false},
    "key": {"bold": true}
  },
  "markers": {
    "focus": "›",
    "checked": "[x]",
    "unchecked": "[ ]",
    "input": "›"
  }
}
```

| Field | Contract |
| --- | --- |
| `version` | Required integer, currently `1` |
| `extends` | Optional bundled preset ID. Omit to start from the adaptive default |
| `styles` | Optional map keyed by the eight roles above |
| Style properties | Optional `fg`, `bold`, and `dim`. Colors accept six-digit hex or `"default"`. Emphasis fields are booleans |
| `markers` | Optional map keyed by `focus`, `checked`, `unchecked`, and `input` |

Omitted fields inherit individually. `"fg": "default"` restores the terminal foreground and `false` clears inherited emphasis. A custom file without `extends` can override any or all fields of the adaptive default. Bundled files use the same format and omit `extends`. Confining inheritance to one bundled preset keeps resolution local and removes inheritance cycles.

#### Loader failures

The public loaders are `Theme.from_json(path: str | os.PathLike[str]) -> Theme` and `Theme.from_mapping(mapping: Mapping[str, object]) -> Theme`. Raise `TypeError` for unsupported top-level Python argument types, including invalid `Session(theme=...)` types. Raise `ValueError` for invalid theme data, unknown preset IDs, malformed JSON, duplicate keys, and invalid UTF-8. Preserve file access errors as their original `OSError` subclasses. If a recognized preset's bundled resource is missing, raise `RuntimeError` naming the preset.

Use the supplied file path, `theme mapping`, or the preset ID to identify the source. Include the dotted field path for bad fields, the duplicate key when its parent path is unavailable, and the line and column for syntax errors. Reject `true` and `1.0` as schema versions. Complete validation before acquiring the terminal and compare markers after inheritance using the rules below.

Markers accept printable Unicode, including CJK, Nerd Font glyphs, combining marks, and supported emoji sequences. Reject controls, bidirectional formatting, invisible separators, edge whitespace, and markers with zero display width. Internal spaces such as the one in `[ ]` are valid. Allow zero-width joiners only between visible bases and variation selectors only after a base.

After inheritance, compare the marker strings by normalizing each to NFC and ignoring whitespace, joiners, and variation selectors for comparison only. Require checked and unchecked markers to differ and focus to differ from both checkbox markers. Render the original strings. Exact glyph shape, cell width in a particular font, and color emoji rendering depend on the terminal and font.

Choose the marker profile before applying width fallback. Public sessions use the resolved theme markers, falling back to the built-in compact markers when the full gutter leaves fewer than four label cells. Reserve the width of the wider checkbox marker in either state, using the same width measurement as the terminal renderer. The internal ASCII profile uses its built-in markers, compact ASCII fallback, ASCII shortcut labels, and ASCII truncation cues. Supplying ASCII strings in JSON changes those markers alone. Apply the one-cell picker and narrow text rules within the chosen profile. Output color depth never selects the marker profile.

### Built-in presets

| Preset ID | Focus pointer | Checked marker | Error |
| --- | --- | --- | --- |
| `nord` | `#4A8094` | `#63834B` | `#BA6068` |
| `dracula` | `#9065C1` | `#1C8D4B` | `#C45B5B` |
| `rose-pine` | `#946BB1` | `#42858D` | `#C35D78` |
| `catppuccin-mocha` | `#9866BF` | `#5C8652` | `#BC6081` |

The candidate foreground colors are InputFlow-adjusted shades inspired by Nord, Dracula Classic, Rosé Pine main, and Catppuccin Mocha. The JSON files contain InputFlow role names and hex values. All other roles and markers inherit the adaptive default. Check the accents against a dark and a light canvas in the demo, and record redistribution terms and required notices before packaging the presets. [Nord palette](https://www.nordtheme.com/docs/colors-and-palettes/) · [Dracula spec](https://draculatheme.com/spec) · [Rosé Pine palette](https://rosepinetheme.com/palette/) · [Catppuccin palette](https://catppuccin.com/palette/)

Use the existing terminal color-depth policy. Prompt Toolkit encodes RGB on true-color output and converts colors for 256-color or ANSI output. In monochrome, the pointer, checked marker, and validation message still convey state. Default to the adaptive theme on every canvas. Named accents are an explicit choice because InputFlow generally cannot know the contrast against a user's terminal background.

### Presentation integration

The [picker](../../src/inputflow/_elements/pickers.py) owns option-row formatting, including the gutter, indentation, and wrapped labels. It uses shared width and wrapping helpers and supplies the measured option heights and control to the [frame](../../src/inputflow/_presentation/layout.py). The frame allocates rows for the title, options, spacers, count, and footer. The picker uses the existing [marker profiles](../../src/inputflow/_presentation/markers.py) and keeps the gutter fixed as focus or checked state changes at a given width.

Use the effective bindings from [the key definitions](../../src/inputflow/_terminal/keys.py) to build whole key-and-action pairs. Draw key names with the `key` role and action labels with `hint`. Put confirmation and, for multiple choice, toggling in the primary group. Put movement and cancellation in the secondary group. Reserve one row for the active control before allocating any other row. In a picker, that row begins the focused option. In text input, it contains the input and caret. Recompute the row budget on resize without changing focus, checked values, or the text buffer.

Pass the same resolved roles and markers to [text input](../../src/inputflow/_elements/text.py) for its title, input, suggestion, validation, and footer. The [terminal runner](../../src/inputflow/_terminal/runner.py) receives the prepared prompt and styles. Prompt Toolkit renders the styled spans at the chosen output color depth, with the terminal's own background showing through.

### Theme comparison reference

Use the same three states at 80 columns and 24 rows for each theme: text input with a validation error, single choice with Standard focused, and multiple choice with Scheduled backups focused and checked. The preview canvases are `#FAFAF9` and `#18181B`. The default follows the terminal ANSI palette, and the named presets use the same proposed colors on both canvases.

### Shared picker frame

Use a two-cell inset for rows and the footer. In one-based columns, the default pointer starts at column 3. Single-choice labels start at column 5. Multiple-choice checkboxes start at column 5 and labels start at column 9. Single choice shows `focus` on the active row and leaves the same gutter blank on other rows. The former single-choice circle slots have no public JSON equivalents. Multiple choice uses the same focus cue plus its own checked or unchecked mark. Wrapped labels align under the first label cell. For a custom marker set, compute the gutter once for the active width and keep it fixed as focus and checked state change. At very narrow widths the existing compact fallback takes precedence over the normal inset.

Use the normal inset and leave one blank line before and after the options when the full footer, count if present, and preferred option viewport fit. The preferred viewport is the smaller of the total option lines and the greater of three lines or the focused option's wrapped height. If the normal frame does not fit, omit both blank rows. Allocate space after the reserved active row in this order: title, the remaining lines in the preferred option viewport, multi-select count, primary shortcuts, secondary shortcuts, and additional option lines. Emit allocated rows in normal display order. The count is the first footer line when visible.

At one row, show only the active control. If the compact checkbox gutter still leaves no room for a label, omit the checkbox column before omitting the label. If only one cell fits, render the focus cue in that cell. These fallbacks change visibility only.

Pack whole key/action pairs using the available width after the footer inset. Use one space within a pair and three spaces between pairs. If both groups fit on one row, use one row. Otherwise start the secondary group on its own row and pack pairs within each group left to right. Omit a pair if it cannot fit even on an empty row. Under height pressure, remove secondary pairs from the end before removing primary pairs, repacking after each omission. Keep the toggle as the last visible help pair for multiple choice if it fits. Keep confirmation as the last visible help pair for single choice if it fits. Bindings stay active when help is omitted.

#### Single choice

80 columns

```text
Choose a project template

    Minimal
  › Standard
    Full

  Enter Select   ↑↓ Move   Esc Cancel
```

32 columns

```text
Choose a project template

    Minimal
  › Standard
    Full

  Enter Select
  ↑↓ Move   Esc Cancel
```

#### Multiple choice

80 columns, focused and unchecked

```text
Enable project features

    [ ] Usage metrics
  › [ ] Scheduled backups
    [ ] Email notifications
    [ ] Audit log

  0 selected
  Space Toggle   Enter Confirm   ↑↓ Move   Esc Cancel
```

32 columns, same row after Space

```text
Enable project features

    [ ] Usage metrics
  › [x] Scheduled backups
    [ ] Email notifications
    [ ] Audit log

  1 selected
  Space Toggle   Enter Confirm
  ↑↓ Move   Esc Cancel
```

At either width, pressing Space leaves the pointer and all labels in place. Only the checkbox and count change. Moving to another row keeps the check beside Scheduled backups. The count line remains present when the count is zero.

#### Text input

Render the `input` marker immediately before the editor, followed by one unstyled space. For a custom prefix that would leave no editable cell, use the built-in one-cell input cue with a separator where it fits. At two columns, show the one-cell cue without a separator. At one column, give the cell to the editor. The caret starts after the prefix and its position within the text stays fixed when validation appears or clears.

Keep the private suggestion mechanism and its content separate from the editable buffer. Suggestions use the hint treatment and typed text uses `input`. Show validation as styled text below the editor without a marker prefix. Editing clears the validation message as it does today. The picker-specific blank lines and count apply only to lists.

## Code examples

### Package-side example

```json
{
  "version": 1,
  "styles": {
    "focus": {"fg": "#4A8094"},
    "selected": {"fg": "#63834B"},
    "error": {"fg": "#BA6068"}
  }
}
```

This is the candidate `nord.json`. The following sketch shows the picker formatting its own rows and supplying measurements and a control to the frame. The frame uses those measurements to allocate the option viewport.

```python
frame = Frame(
    message,
    bindings,
    control=picker.control,
    measure=picker.measure,
    count=picker.count,
)
```

The picker reserves the focus column and adds a checkbox column for multiple choice. Footer key labels come from the active bindings.

### Developer-side example

```python
from inputflow import Choice, PromptCancelled, Session

session = Session()

try:
    name = session.text("Project name")
    template = session.choose(
        "Choose a project template",
        [
            Choice("Minimal", "minimal"),
            Choice("Standard", "standard"),
            Choice("Full", "full"),
        ],
    )
    features = session.choose_many(
        "Enable project features",
        [
            Choice("Usage metrics", "metrics"),
            Choice("Scheduled backups", "backups"),
            Choice("Email notifications", "email"),
            Choice("Audit log", "audit"),
        ],
    )
except PromptCancelled:
    print("Setup cancelled.")
else:
    print(f"Project: {name} · Template: {template}")
    print(f"Features: {', '.join(features) or 'None'}")
```

The same prompt calls work with either of these session initializers.

```python
from inputflow import Session

session = Session(theme="rose-pine")
```

Or load a custom file.

```python
from inputflow import Session, Theme

session = Session(theme=Theme.from_json("team-theme.json"))
```

For example, `team-theme.json` can extend Nord and change just the pointer color, key emphasis, and checked marker.

```json
{
  "version": 1,
  "extends": "nord",
  "styles": {
    "focus": {"fg": "#007A8A", "bold": true},
    "key": {"bold": true}
  },
  "markers": {"checked": "[+]"}
}
```

## Alternatives Considered

### Expose the original palette names

Publishing each upstream palette in full would make every original shade available and give users familiar names. It would also make a custom theme depend on one palette's naming scheme, even when the caller only wants to change the focus pointer. The selected design uses the same InputFlow roles for all presets so a single override works with any base.

### Paint the canvas or choose colors by background

Painting the canvas would give each palette its intended background and make contrast easier to predict. It would also override the terminal appearance the user chose. Switching between light and dark accent sets automatically could retain that appearance, but it would depend on a reliable background signal. The selected design uses an adaptive default and opt-in foreground accents. The light preview already showed that original pastel shades can be hard to see, so the candidate marker colors are adjusted and checked against both reference backgrounds.

### Resolve custom theme chains and color variables

Letting one custom file extend another or define named color variables would help teams share larger theme collections. It would also add file lookup rules, cycle detection, and another layer of indirection when diagnosing a color. The selected design lets a file extend one built-in preset and override roles directly. A developer can still supply a full theme through the same JSON format.

### Let themes control geometry

Theme fields for indentation, spacing, and footer placement would give authors more room to tailor the interface. Each combination would also need to handle narrow terminals, wrapped labels, and remapped shortcuts. The selected design puts those rules in the shared frame so the three prompts and all five themes can use the same layout fixtures.

### Put focus and selection in one visual treatment

A single highlighted row would make a focused option stand out and save gutter space. In multiple choice, a row can be focused and unchecked, checked and unfocused, or both. A shared treatment would make those states harder to read in monochrome. The selected design reserves a focus pointer column and a separate checkbox column so moving and toggling can be read independently without shifting labels.

## Detailed Implementation Plan

1. **Private theme model and resolver.** Create `src/inputflow/_themes/__init__.py`, `model.py`, `load.py`, and `resolve.py`, and create `tests/test_themes.py`. Test schema, resource lookup using fixture data, snapshotting, and field-level merge behavior. Leave `src/inputflow/_theme.py` in use until the next phase. Run the full unittest suite, Ruff lint and format checks, and type checks.
2. **Session and presentation integration.** Modify `src/inputflow/__init__.py`, `_session.py`, `_presentation/layout.py`, `_presentation/markers.py`, `_elements/pickers.py`, and `_elements/text.py`. Delete `src/inputflow/_theme.py` in the same phase as migrating its import. Update `tests/test_themes.py`, `tests/test_session.py`, `tests/test_pickers.py`, and `tests/test_terminal_colors.py` with the theme, legacy span, layout, resize, and output-depth fixtures. Apply the four-slot marker schema and its width fallbacks, reserve the active row before allocating picker decoration, and preserve the private suggestion and unprefixed validation text. Verify the existing runner and key definitions through these paths. Exercise preset resolution with fixture resources while the real resources are pending. Run the full unittest suite, Ruff lint and format checks, and type checks. Exercise the adaptive default and a custom mapping through the public API.
3. **Preset resources and demos.** Once redistribution is cleared, add `nord.json`, `dracula.json`, `rose-pine.json`, and `catppuccin-mocha.json` under `src/inputflow/_themes/presets/` and any required package-local notices. Record the exact notice filenames when the terms are known. Try the existing build configuration first. If wheel inspection shows the resources are missing, document the specific inclusion change in `pyproject.toml` and verify it with TOML lint and a rebuilt wheel. Update `tests/test_themes.py` with the bundled resource checks and update `examples/src/inputflow_examples/__init__.py`, `text_input.py`, `single_choice.py`, `multiple_choice.py`, and `examples/README.md` for the demo comparison. Use mutually exclusive `--theme PRESET` and `--theme-file PATH` options and pass one configured session to all three prompts. Run the repository, JSON lint, clean-wheel, and terminal walkthrough checks.
4. **Record verification in the repository.** Add tested versions, terminal settings, dimensions, themes, and results to `docs/designs/inputflow-themes.md`. Update `docs/designs/SITEMAP.md` only when the evidence changes a tracked status. Run Markdown lint and whitespace checks. Keep real-terminal legibility and preset redistribution open until the required evidence is recorded.

The first two checkpoints can run without bundled upstream resources. Treat the intermediate code as development work and verify the complete public preset roster in the installed wheel before release.

### Verification commands

Run the repository checks from the checkout root. Then open the editable demo for the adaptive default, each documented preset ID, and a custom JSON file.

```sh
uv run --locked python -m unittest discover -s tests
ruff check .
ruff format --check .
ty check
rumdl check AGENTS.md docs examples/README.md
biome check src/inputflow/_themes/presets
git diff --check

mise run demo
for preset in nord dracula rose-pine catppuccin-mocha; do
  mise run demo --theme "$preset"
done
mise run demo --theme-file "$theme_file"
```

Run `tombi lint pyproject.toml` if the build configuration changes. Set `theme_file` to an absolute path containing the custom JSON example above. Close each session after capturing the required states. Repeat the comparison at 80 and 32 columns on light and dark backgrounds and check monochrome separately.

For the clean-wheel check, use the [foundation walkthrough](inputflow-package-foundation.md#installed-wheel-and-terminal-walkthrough) to set `examples_src` to the absolute path of the checkout’s `examples/src`, build and install the wheel, and enter the scratch directory. Use the isolated interpreter there. Run the four named presets through the demo entry point using only the examples source on the extra import path. Repeat with the default and the custom theme file. The named runs verify resource loading through the same API customers use.

```sh
for preset in nord dracula rose-pine catppuccin-mocha; do
  ./venv/bin/python -I -c 'import sys; sys.path.insert(0, sys.argv.pop(1)); from inputflow_examples import main; raise SystemExit(main())' "$examples_src" --theme "$preset"
done
```

## Acceptance checks

### Visual acceptance

- Use the same replay for the adaptive default and each preset. In text input, start empty, type `My Project`, and press Enter. The demo validator rejects the value and shows `Use lowercase letters and hyphens`. Edit it to `my-project`, verify the error clears, and submit. In single choice, start with Minimal focused, press Down once, and capture Standard focused before submitting. In multiple choice, start on Usage metrics with an empty checked set. Press Down once to focus Scheduled backups, capture it before and after Space, and then move focus down to verify the check stays on Scheduled backups. Submit and verify the returned selection.
- At 80 and 32 columns, compare the exact question spacing, option columns, wrapped label alignment, count line, and footer grouping against the mockups. After Space, only the checkbox and count change. After moving focus, the selection stays with the same option. Use 24 rows for the default 80- and 32-column mockups.
- Repeat the same prompt states with all four presets against light and dark terminal backgrounds. Check that focus and selection remain distinct and the validation message is legible. For the reference previews, require at least 4:1 foreground-to-background contrast for the picker focus and checked markers on both canvases. Treat that as a design target for these preview colors and verify actual legibility separately in a terminal.
- In monochrome, identify focus by the pointer and checked state by the checkbox shape. The active row and the checked row can be different.

### Release conditions

- **Viewport pressure** — Verify the active row survives the resize sequence and that truncated help does not disable bindings. Use the text and picker screen fixtures for repeatable checks.
- **Custom marker safety** — Verify the Unicode and inherited collision fixtures before accepting theme input. Reject invalid loader inputs before terminal acquisition.
- **Terminal legibility remains open** — The reference contrast calculation covers the proposed RGB picker markers on two canvases. Before release, record real-terminal results for readable markers, footer hints and validation text on light and dark backgrounds. Check reduced color modes and use `NO_COLOR=1` for the monochrome walkthrough.
- **Preset redistribution remains open** — Confirm the terms for all four presets and record required notices and their paths before packaging the presets. Confirm the installed wheel contains the resolved resources and required notices.

### Integration acceptance

- Load all four JSON files from a wheel installed outside the checkout. Check that every preset resolves to the three accents in the mapping table.
- Load a custom file with no base and another extending Nord. Verify partial inheritance, explicit resets, and legacy session and prompt overrides. Assert loader exception types and diagnostic fragments for invalid argument types, missing and unreadable files, invalid UTF-8, malformed JSON, duplicate keys, invalid fields, boolean and float versions, unknown IDs, and missing bundled resources. Assert the runner has not been entered.
- At 80 and 32 columns, render both picker states from the mockups. Compare the exact lines, column positions, blank lines, and footer grouping. Press Space at both widths and verify that only the checkbox and count change. Move focus and verify that the selected marker stays on the original row.
- Extend the existing resize fixture to start at 80 × 24, focus a wrapped option, resize to 28 × 6, resize to 20 × 1, and return to 80 × 24. At 28 × 6, verify that both spacers yield, focus and its wrapped continuation remain visible, and count and help follow the stated priorities. At 20 × 1, verify that the active control occupies the sole row. After growing, verify that the normal frame returns with the same focus and checked set, then submit and assert the values. Add a remapped footer fixture for packing and oversized-pair omission. Keep the compact text validation and caret checks. Rebaseline picker snapshots only for the revised focus cues, spacing, and footer. Keep their assertions for resize, focus, return values, and selection.
- Verify wide custom markers, narrow fallback, wrapped option labels, and a remapped key shown in the footer. Render text input empty, with typed text, and with a validation error using the same role mapping.
- Use a public-session fixture with a two-cell CJK input marker. Check empty and typed states, caret placement, an unprefixed validation line after rejected submit, and clearing the error on edit. Verify narrow fallback preserves the buffer and caret position within it. Check the default single-choice pointer and blank gutter, and reject `suggestion` and `error` as unknown JSON marker keys.
- Cover inherited marker collisions, rejection of invisible separators and bidirectional controls, valid combining and emoji sequences, Unicode and private ASCII compact fallback, and unchanged Unicode markers in monochrome. Verify that each private ASCII frame uses ASCII markers, shortcut labels, and truncation cues.
- Verify both legacy override layers for focus and footer, including an empty override, and verify that legacy hint leaves other secondary text at its theme style. Reject `key` in a legacy mapping. Keep the existing occupied-input-background fixture and check that backgrounds stay off picker and footer padding. In a theme-only fixture, check that the focus accent stays on the pointer and that the focused label uses `option`.
- Exercise true color, 256-color, ANSI, and monochrome output. Check that no built-in theme paints the canvas or requires color to convey state. Use the visual acceptance walkthrough to assess actual terminal legibility.

## Implementation verification

On Linux with CPython 3.14.8, 31 unittest cases passed, including the exact 80 × 24 and 32 × 24 picker fixtures, short resize, legacy style coverage, and output-depth conversion. The clean wheel ran all three demos from outside the checkout in an `xterm-256color` pseudoterminal with the adaptive default at 80 × 24 and a standalone custom JSON theme at 32 × 24. The walkthrough verified returned values and terminal attribute restoration.

Preset lookup and inheritance were exercised with fixture resources. The four named palette files and any required notices remain pending redistribution clearance. Actual legibility on light and dark terminal backgrounds remains open. The pseudoterminal walkthrough verifies behavior and geometry without measuring how a real terminal and font render the output.

*Drafted with EGM*
