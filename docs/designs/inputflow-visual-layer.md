# InputFlow visual layer

- **Author** — hyperoot
- **Date** — 2026-12-04
- **Review status** — Proposed
- **Implementation state** — Private frame and color depth implemented. Public theming pending.

## Overview

Give text input, single choice, and multiple choice a consistent inline appearance. A shared prompt frame sets the layout rules. Themes supply colors, text attributes, and marker overrides. This is follow-on work to the [package foundation](inputflow-package-foundation.md). Named accent presets are proposed for the visual layer.

The private frame and color-depth checkpoint is recorded below. For the proposed public theme release, see [InputFlow themes and picker presentation](inputflow-themes.md) for the public theme API and JSON schema, preset roster, marker behavior, picker geometry, and footer. Its text suggestions remain private. The proposals and fixtures below describe the earlier visual-layer design and its private checkpoint.

## The Problem

Each prompt currently assembles its own view. As components grow, contributors need consistent rules for where to put labels and hints, how to distinguish states, and what to keep visible when space runs out. Developers also need a usable default and a way to style prompts for their host terminal.

## Goals

- Define shared component slots, cell spacing, marker alignment, and behavior when space is limited.
- Give all three prompts distinct, readable states in color and monochrome. Support validated custom styles and markers.
- Preserve existing results, validation, cancellation, and caller-controlled scrollback. Leave the terminal canvas under the user's control.
- Verify the presentation with exact state and viewport fixtures and check preset loading from an installed wheel.

## Non-Goals

Headers for composed flows, spinners, sliders, and form orchestration are future work. Terminal verification remains emulator-agnostic.

## What the user sees

| Element | Default presentation |
| --- | --- |
| Text | A question above an aligned input line. A muted example appears with an explicit `Example:` cue while the draft is empty. Typed text replaces it. Validation appears beneath the edit line. |
| Single choice | A compact list with a filled circle on the focused row and hollow circles on the others. |
| Multiple choice | A separate focus pointer and selection column. The focused row uses `›`, checked options use `[x]`, and unchecked options use `[ ]`. A small selected count and key hints sit below the list. |

Propose a keyword-only `suggestion: str | None = None` on `Session.text()`. It is a visual hint. The submit action, bound to Enter by default, submits the actual buffer, including an empty string if validation permits. The existing `default` stays an editable value. This keeps a theme or presentation change from silently changing an answer. Use fixed text styles and editable position cues so a terminal that renders faint text poorly still shows where to type.

## Visual grammar

The grammar uses terminal columns and rows. Presentation helpers own these rules and the three existing prompts are the first examples. A new component should be able to use the same structure, state cues, and space rules without joining a particular theme.

### Component anatomy

A prompt has a question, an optional description, the control, an optional inline error, and optional shortcut hints, in that order. A completed answer or progress result belongs to a caller-owned output block. A component can omit any optional part and the unused row collapses. A text input and a picker share the same question and hint treatment.

### Spacing and alignment

| Rule | Starting default |
| --- | --- |
| Horizontal unit | One terminal cell. Align question, description, and control to the same left edge. |
| Vertical unit | One terminal row. Stack a prompt’s parts directly. |
| Marker-to-label gap | One cell. Reserve the same marker column widths on every row, even when the focus slot is blank. |
| Picker columns | Focus slot, state slot where applicable, then label. Measure customized markers in cells. The first label column stays fixed as focus and selection change. |
| Narrow or short terminal | Preserve the active editor or focused option before descriptions and hints. Keep the active validation message near the control when space permits. Scroll the list to keep focus visible. |

Wrap long descriptions and validation messages within the available width. Preserve the start column of a wrapped label. If a preset or custom marker consumes too much width to leave room for a label, use the compact marker profile for that draw. Keep the active control on screen as terminal dimensions change.

For example, a caller can leave one blank row between separate output blocks.

### Visual roles

- **Primary.** Use the terminal foreground for the question, the editable value, and normal option labels. Use weight to distinguish the question.
- **Secondary.** Hints, descriptions, and suggestions have lower emphasis. A suggestion has a distinct role from an editable default. Use dim or a suitable palette role, while keeping information legible when the attribute is ignored.
- **Focus and selection.** Focus identifies where the next action applies. Selection identifies a checked or chosen value. The two cues must remain readable independently in monochrome and when they coincide on the same row.
- **Error and status.** Pair a color role with clear words or a marker. Show validation beside the relevant control.
- **Color ownership.** The theme supplies role values and optional markers. Presentation owns the layout, and the terminal owns the canvas. A custom style may color an individual span without changing either.

A future progress display could use readable text to distinguish ongoing, completed, and failed work.

### Pattern specification and evidence

Use this small record when adding or changing a component. Start with the three prompts as reference implementations.

| Field | Record |
| --- | --- |
| User task | What the caller or terminal user needs to achieve and why an existing prompt or composition cannot cover it. |
| Anatomy | Which shared slots it uses and what belongs inside its control. |
| State and action | What a person sees, what key or event changes it, and the resulting value or error. Include empty, focused, error, submit, and cancel where applicable. |
| Cell budget | Label start column, marker widths, and what wraps or yields when space runs out. |
| Evidence | Named snapshots for baseline, narrow, and monochrome views, plus a keyboard walkthrough with expected outcomes. Add Unicode cases if the change affects layout or markers. |

For multiple choice, a reference case has one checked row and focus on a different row. Record the label's starting column and snapshot the screen. Move focus, assert that both label columns and the checked set stay fixed, then toggle the focused row and assert that only its selection changes. Repeat without color. Shrink the viewport and verify that the focused row stays visible. This exercises one reusable behavior contract across key input, cell layout, and visible state.

Use screen-model assertions for exact coordinates and state changes. Use human walkthroughs in the demos for readability, during resize and while working through a real task. When a snapshot changes, document which rule or intended behavior changed. A snapshot alone cannot establish whether a pattern is understandable.

This method adapts Carbon's named spacing scale to terminal cells, uses W3C's keyboard focus guidance as interaction research, and borrows GOV.UK's reuse and evidence criteria. The InputFlow standard sets its own coordinates and terminal behavior.

## Theme inputs

The proposed public entry points are `Session(theme="catppuccin-mocha")`, `Session(theme=theme)`, `Theme.from_mapping(mapping)`, and `Theme.from_json(path)`. The session snapshots the resolved theme. Existing constructor and per-prompt `style` overrides remain available, and keys keep their current behavior. A developer can also supply a theme with just marker overrides.

Start with the terminal-adaptive default and opt-in Catppuccin Mocha and Latte accent presets. Verify licensing and attribution before bundling named palettes. A theme can choose a built-in base by name. Resolve built-in defaults, then the named base or selected preset, then custom fields, session style overrides, and per-call style overrides. Merge theme fields individually within a style role. Preserve the existing replacement behavior of the legacy style mappings.

```json
{
  "version": 1,
  "base": "catppuccin-mocha",
  "styles": {
    "focus": { "fg": "#76DDC6", "bold": true },
    "suggestion": { "dim": true }
  },
  "markers": {
    "focus": "❯",
    "checked": "選",
    "unchecked": "□"
  }
}
```

The version, built-in base name, style roles, and marker slots are validated before acquiring the terminal. Style fields cover foreground, optional local background, bold, and dim. Colors accept a six-digit hex RGB value or a documented terminal palette name. The ASCII profile is selectable independently of color depth and defaults to `>`, `[x]`, and `[ ]` for multiple choice. A developer can explicitly supply Nerd Font glyphs, emoji, or other Unicode text as marker strings. InputFlow leaves font selection to the terminal.

## Rendering boundaries

- **Own cells only.** Preserve the terminal's canvas color. Use the terminal foreground for ordinary text by default. If a custom style supplies a background, apply it only to the styled content, for structured and legacy styles alike. Padding, row breaks, and unused editor cells use the terminal background. Preserve the editor cursor and horizontal viewport. Presets supply accents suited to light or dark canvases. The developer picks a compatible preset or overrides its roles.
- **Choose depth before output.** A nonempty `NO_COLOR` selects monochrome. Otherwise honor a valid Prompt Toolkit depth override. When the VT backend default is at least 256 colors, treat `COLORTERM=truecolor` or `24bit` as an RGB capability hint. Otherwise retain the backend default. Prompt Toolkit handles output encoding at the selected depth.
- **Measure marker columns in terminal cells.** Match Prompt Toolkit's screen-cell accounting for measurement, padding, and clipping. Reject empty or nonprinting-width markers, terminal controls, line breaks, tabs, whitespace-only focus markers, and checked and unchecked markers that match after trimming. Preserve valid combining, joiner, and variation-selector sequences intact where they fit. Use the compact marker profile for a marker that cannot fit intact. Keep an explicit ASCII profile and record terminal-specific font or width discrepancies.
- **Render new text slots literally.** Escape terminal controls in descriptions and suggestions before measuring and wrapping. Validate markers through a separate path that preserves valid glyph sequences.
- **Use text glyphs by default.** The bundled markers use no emoji presentation selectors or font-specific private-use glyphs. An opted-in color emoji may carry its own colors. The surrounding style can still be applied, and InputFlow does not depend on recoloring the glyph itself.
- **Keep state separate.** Focus never changes whether an option is checked. Following a resize, the focused row or editable line remains visible. Submission, cancellation, and errors clean up the same transient region as today.

## Technical Plan

### Prompt preparation and rendering

```text
Caller -> Session -> resolve bindings and theme -> prepare element + frame
                         |                               |
                         v                               v
                   shortcut hints              terminal runner
                                                         |
                                         input -> element state -> redraw
                                                         |
                                              cleanup -> caller outcome
```

- **Session (`src/inputflow/_session.py`).** Keep the current synchronous prompt entry points. Resolve the session theme and per-call styles before terminal acquisition. Use the binding map from `_terminal/keys.py` both to dispatch actions and to prepare distinct key/action pairs for the footer. Pass prepared styles, markers, and hints to presentation. A text suggestion goes to the view; the existing editable default goes to the buffer.
- **Shared frame (`_presentation/layout.py`).** Factor the duplicated question and hint layout into one frame. Accept question, optional description, element control, optional live validation text, and footer content. Use Prompt Toolkit's available dimensions to choose the visible rows under the [shared frame contract](#shared-frame-contract). Reevaluate on resize and state changes. Preserve the control's buffer, cursor, focus, and checked set when the visible layout changes. Keep hint pairs together when wrapping, and use continuation indentation for wrapped option labels.
- **Markers (`_presentation/markers.py`).** Reserve stable column widths from the resolved profile, using the same display-width policy for measuring and rendering. Pad outside styled spans so marker backgrounds stop at the glyph. Keep focus and selection independent. When custom markers leave too little room for the label, use the compact marker profile for that render.
- **Elements (`_elements/text.py` and `_elements/pickers.py`).** Provide controls and view state to the frame. Text retains its editor and validator, showing the suggestion only while its buffer is empty. The existing picker keeps navigation, saved-value matching, and submission. Its single-choice view displays the focused marker and its multiple-choice view supplies the separate check column and count. Retain the private continue and submit outcomes.
- **Themes (`_themes/`).** Move the existing style resolution from `_theme.py` into the private theme package. Separate the validated data model, JSON and resource loading, and resolution. Resolve structured theme data before adapting it to Prompt Toolkit styles. Validate names, fields, and markers before a prompt acquires the terminal. Preserve the current replacement semantics for legacy style overrides.
- **Terminal (`_terminal/runner.py`).** Keep the existing inline application, ownership guard, and cleanup paths. Select the output depth separately from theme and marker profiles. Honor no-color settings and explicit depth selection; otherwise choose RGB when support is indicated and use the backend default when uncertain. Let Prompt Toolkit encode the resolved colors for that depth.

### Design checks before implementation

The exact fixtures below define observable frame rows and state transitions. Verify those against the screen model, including that geometry is stable when focus moves. Check the chosen style roles separately from RGB output so a palette change does not invalidate a geometry check. Use the terminal walkthrough for legibility, font coverage, and resize behavior that a fixed screen model cannot establish.

The fixtures need descriptions as frame inputs. That does not settle whether descriptions become public prompt arguments. The proposed theme and suggestion inputs remain subject to review, along with the precise supported vocabulary.

## Alternatives Considered

### Layout defined by each element

Letting each element place its own question, control, and hints makes unusual layouts easy to implement. It also makes every element decide what to hide or wrap in a short terminal. The shared frame gives common slots one layout and lets each element own the controls inside it.

### Theme as a complete layout description

A theme file could control spacing, wrapping, and placement as well as styles and markers. That would give callers more freedom, but each new prompt would need to support the resulting combinations and define how custom layouts fail at narrow sizes. Limit the first theme schema to appearance and markers. Keep layout rules in presentation code. The exact schema and public frame inputs remain open.

### Repaint the terminal canvas to match a preset

A preset-owned canvas would give its foreground colors a known background. Repainting the canvas would also override the terminal profile and alter the surrounding command-line experience. The author chose to preserve the terminal canvas and make named presets opt-in accents. A local background can style the cells occupied by content.

### Send RGB to every terminal or limit output to ANSI

Unconditional RGB preserves the intended palette on a capable output path, while unsupported paths may ignore the requested colors. ANSI-only output is simpler and follows the terminal palette, but gives up exact custom colors. Choose an output depth before drawing and use Prompt Toolkit to encode the resolved style at that depth. Keep important states readable when colors are unavailable or map to the same palette slot.

### Use brackets, dots, or emoji as the default marker set

Bracketed checkboxes are familiar and useful for ASCII output. A bare dot and checkmark use less space, but the dot can be easy to miss. Emoji give developers more visual options, with colors and widths that can depend on the terminal font. Use a plain-text pointer and separate outline and check markers for the proposed default. Keep the bracketed ASCII option and allow developers to opt into their own glyphs.

## Detailed Implementation Plan

Use Python 3.14 as the current development baseline. The shared frame and existing prompt paths can be developed and tested with private fixtures. Approve the public theme API, JSON schema, and exposed frame inputs before publishing or documenting those interfaces as supported. Treat provisional style, key, and color-depth checks as private development evidence. Release acceptance requires the eventual public key and style guarantees and Python and terminal support matrix.

1. **Extract the shared frame.** Modify `src/inputflow/_presentation/layout.py` to place the question, description, control, validation, and footer using the [shared frame contract](#shared-frame-contract). Split layout calculation from drawing so that tests can inspect the cell positions. Modify `src/inputflow/_terminal/keys.py` to expose resolved key/action pairs for hint layout while retaining the existing dispatch map and key precedence. Modify `src/inputflow/_session.py` to pass prepared hints to the elements. Modify `src/inputflow/_elements/text.py` and `src/inputflow/_elements/pickers.py` to compose their existing controls through the frame. Keep the text buffer and picker state alive across redraws and resize. Modify `tests/test_session.py` to set the output size before first render and capture an immutable copy of backend cells, roles, and caret after each relevant render. Send the next input only after the expected frame arrives. Queue resize and redraw on the application loop and wait for the frame at the new size. Retain the watchdog and the existing recorder for ASCII sentinel cleanup. Use live screen snapshots for Unicode geometry. Update the remap assertion from `s: toggle` to `s Toggle` and verify the replacement and displaced keys. Run the current regression suite before proceeding.
2. **Render the three sets of states.** Modify `src/inputflow/_elements/text.py` to display the suggestion only for an empty buffer and preserve the existing editable default and validation path. Modify `src/inputflow/_elements/pickers.py` to render single-choice focus circles, independent multiple-choice focus and check markers, and the count. Create `src/inputflow/_presentation/markers.py` to resolve Unicode and ASCII markers and pad columns to their measured widths. Keep padding outside styled spans. Start with private suggestion and description fixtures. Add text and picker state fixtures at 60 × 10 and 28 × 6. Extend `tests/test_pickers.py` with marker and wrapped-label cases that can run without acquiring a terminal. Verify resize, roles, focus, selection, and returns before adding named presets.
   The private frame checkpoint passes when all three existing prompt entry points run with their current signatures and legacy style precedence, the existing regression suite passes, and private fixtures verify the 60 × 10 and 28 × 6 frames. Use private description, suggestion, and marker inputs for these checks. Reuse the current style resolver and keep one adaptive default at this checkpoint.
3. **Resolve themes and package the presets.** After approval of the public theme API and JSON schema, replace `src/inputflow/_theme.py` with the private package `src/inputflow/_themes/`. Create `__init__.py` for internal entry points, `model.py` for validated style roles and markers, `resolve.py` for precedence and conversion to Prompt Toolkit styles, and `load.py` for explicit file and resource loading. Carry the single adaptive default into the theme package. Add `presets/catppuccin-mocha.json` and `presets/catppuccin-latte.json` only after the schema, redistribution terms, and attribution are confirmed. Modify `src/inputflow/_session.py` to snapshot the resolved theme, preserve legacy override precedence, and add public suggestion or description parameters only after approval of those frame inputs. Modify `src/inputflow/__init__.py` to expose the approved public theme entry points. Inspect the built wheel for the preset files and modify `pyproject.toml` only if the builder needs explicit inclusion. Create `tests/test_themes.py` for validation, inheritance, and override precedence.
4. **Select and verify color depth.** This private slice can proceed independently of public theme approval. Modify `src/inputflow/_terminal/runner.py` to apply the rendering policy above at application creation. Let Prompt Toolkit handle color conversion and keep the current ownership and cleanup path. Create `tests/test_terminal_colors.py` to exercise the four output depths and verify that a colored span does not paint padding or subsequent cells. Test monochrome independently from the ASCII marker profile.
5. **Verify the private checkpoints.** Run `uv run --locked python -m unittest discover -s tests` at each checkpoint. Confirm the private fixtures cover geometry, remapping, Unicode, resize, legacy styles, color depth, and cleanup before accepting the corresponding slices.
6. **Verify the demos and installed wheel.** Modify `examples/src/inputflow_examples/__init__.py` to select the default, a named preset, or a custom theme for the demo session after the public API is approved. Modify `text_input.py`, `single_choice.py`, and `multiple_choice.py` in the same package to use that session and show the reference states. Use Space in the multiple-choice demo so it demonstrates the package default. Exercise `s` as a remap in automated tests. Verify preset resources in a clean installed wheel before documenting theme selection in `examples/README.md`. Reuse the [foundation wheel walkthrough](inputflow-package-foundation.md#installed-wheel-and-terminal-walkthrough) to run the examples with the wheel environment outside the checkout. In that environment, load every bundled preset through the approved API. Run the three demos with the default and both named presets, and repeat the narrow and monochrome checks. Record the terminal and Python versions actually tested.
7. **Record verification.** Update `docs/designs/inputflow-visual-layer.md` and `docs/designs/SITEMAP.md` when implementation evidence changes. Keep review status and implementation state separate. Run the repository Python and Markdown checks in addition to the [acceptance checks](#acceptance-checks).

## Shared frame contract

Count rows and columns from 1 at the live prompt's origin. The terminal host controls the surrounding canvas. The frame adds zero outer padding and zero blank rows between slots.

| Slot | Placement and budget |
| --- | --- |
| Question | Starts at row 1, column 1 under ordinary conditions. Use one row. Clip with an ellipsis when the question exceeds the available cells. |
| Description | Starts at column 1 after the question. Wrap at the available width. Omit it when absent and in the compact reference viewport. |
| Control | Starts on the next row. The text editor uses one row and scrolls horizontally to keep the cursor visible. Pickers reserve marker columns and scroll vertically to keep focus visible. Wrapped option labels indent to the label column. |
| Validation | Starts at column 1 immediately below the control. Wrap it to width. Omit it when there is no error. |
| Footer | Starts at column 1. Multiple choice places its selected count before the shortcut hints. Hints are generated from the resolved bindings. Keep each key and action together when wrapping hints. |

Use **60 columns × 10 rows** as the regular reference and **28 columns × 6 rows** as the compact reference. These are test fixtures. Apply the allocation rules below when the output size changes.

### Tight viewports and hint allocation

Base allocation on current output columns and rows. Treat width at most 28 or height at most 6 as compact for optional content. Retain the one- and two-row rules. At larger heights reserve the question and first active control line, then allocate wrapped validation, remaining lines of the focused option, enough neighboring lines to reach up to three visible picker lines, the count, and hints, in that order. Fill remaining rows with other options before admitting a description in regular mode. Render the allocated slots in the shared frame's existing order. Prefer the nearest preceding neighbor, then the nearest following neighbor at equal distance, and draw all allocated rows in list order. A focused option that cannot fit keeps its first lines and receives an ellipsis on the last line when room permits. For a prefix that leaves no label cells, use the active profile's compact markers, then omit the selection slot if it still does not fit. At one column show only the focus or input cue on the active row. Use `>` in ASCII mode.

Display movement as `↑↓ Move` only for the default arrow pair. With either direction remapped, show two separate key/action pairs in up/down order, such as `k Up  ↓ Down`. On a regular frame, order movement, toggle where applicable, submit, and cancel. Text orders submit then cancel. In a compact single-choice frame, pack movement, submit, and cancel into at most two rows, with submit and cancel taking priority over movement if everything cannot fit. In a compact multiple-choice frame, reserve at most one hint row and prioritize toggle then submit, omitting movement and cancel. Pack with two separating cells, wrap between whole pairs, and drop the lowest-priority pair until the remainder fits. The table below gives the exact compact defaults.

| Prompt | Hint row or rows in order |
| --- | --- |
| Text | `Enter Submit  Esc Cancel` |
| Single choice | `↑↓ Move  Enter Choose`, then `Esc Cancel` |
| Multiple choice | `Space Toggle  Enter Confirm` |

### Text input states

| State or action | Visible result and outcome |
| --- | --- |
| Empty, with suggestion | Show the input marker in column 1 and a muted example prefixed by `Example:` at column 3. The buffer is empty. The cue is visible in monochrome. |
| Editable default | Show the default in the normal input style at column 3 with the cursor at its end. |
| Type or edit | Show the actual buffer at column 3 in the normal style. Hide the suggestion whenever the buffer contains text. If the buffer becomes empty, the suggestion returns. |
| Invalid submit | Keep the draft and cursor. Show the validator message directly below the editor. Any subsequent edit clears the message. |
| Valid submit | Return the exact buffer string. With an empty buffer and no rejecting validator, return an empty string. |
| Cancel or interrupt | Clear the frame and propagate the existing exception for the action. |

### Single-choice states

| State or action | Visible result and outcome |
| --- | --- |
| Open | Focus the first row. Show the filled circle there and hollow circles elsewhere. The marker starts at column 1, the gap is column 2, and labels start at column 3. |
| Navigate | Move the filled marker and focus emphasis together. Labels stay aligned. Navigation stops at either end of the list. |
| Submit | Return the focused option's original value and clear the frame. |
| Cancel or interrupt | Clear the frame and propagate the existing exception for the action. |

The filled circle marks the option returned by the submit action. Enter is the default submit key. It does not commit the answer before submission.

### Multiple-choice states

| State or action | Visible result and outcome |
| --- | --- |
| Open | Focus the first option and apply saved-value preselection. With default glyphs, the pointer slot is column 1, a gap is column 2, the checkbox occupies columns 3–5, a gap is column 6, and labels start at column 7. |
| Navigate | Move the pointer while preserving the checked set and the label column. |
| Toggle | Change only the focused row's marker and update the total. Use `[x]` for checked and `[ ]` for unchecked. |
| Submit | Return checked values in current option order, including an empty list when nothing is checked. Clear the frame. |
| Cancel or interrupt | Clear the frame and propagate the existing exception for the action. |

## Acceptance checks

### Frame and state fixtures

Use a fixed-size terminal screen model. Compare the specified positions and row contents after each action, excluding any test ruler. Check style roles separately from literal terminal colors.

| Fixture | Inputs and expected output |
| --- | --- |
| Text, regular | Open “Project name” with description “Used as the project directory.” and suggestion `my-project`. Expect question on row 1, description on row 2, marker and `Example: my-project` on row 3, and hints on row 4. Type `field-notes` and verify it replaces the suggestion at column 3 in the input role. Clear it and verify the example returns, then submit with no validator and expect an empty string. Repeat the empty and typing states in monochrome. Repeat with editable default `draft`, delete the last character, and expect `draf` on submit. |
| Text, compact error | At 28 × 6, open “Project name” without an editable default and type `field notes`. Use a validator that rejects `field notes` with “Use hyphens instead of spaces.” and returns `None` for `field-notes`. Expect question on row 1, buffer on row 2 from column 3, and the error on rows 3–4 as “Use hyphens instead of” and “spaces.” Hints follow on row 5. Verify the buffer cursor offset is unchanged after submission. Replace the space with a hyphen, verify the error row collapses, and submit `field-notes`. |
| Single choice | Use “Deployment target” with Development, Preview environment, and Production mapped to `dev`, `preview`, and `prod`. Press Down once. Expect the marker rows `○ Development`, `● Preview environment`, and `○ Production`, with labels at column 3. At 28 × 6, expect the question, the three rows, and two rows of hints. Check that arrows at both boundaries stay in range. Restore focus to Preview environment after the boundary checks, then submit and expect `"preview"`. |
| Multiple choice | Use Metrics, Background backups, Alerts, Audit log, and Configuration snapshots in that order. Map the labels to `metrics`, `backups`, `alerts`, `audit`, and `snapshots`. Precheck Metrics and Alerts. Press Down once. Expect the first three visible rows to be checked Metrics, focused and unchecked Background backups, and checked Alerts, with labels at column 7 and count `2 selected`. At 28 × 6, expect the question, those three rows, the count, and one hint row. Toggle Background backups, expect `› [x] Background backups` and `3 selected`, then submit and expect `["metrics", "backups", "alerts"]`. |
| Resize with long content | Use integer values 1–20 and precheck 2 and 14. Name option 12 “Option 12 needs an extra line” Press Down eleven times at 60 × 10, then resize to 28 × 6. Expect option 11 on row 2, the focused unchecked option 12 on row 3 with “Option 12 needs an” beginning at column 7, “extra line” on row 4 at column 7, and `2 selected` on row 5. Submit and expect `[2, 14]`. |

### Marker width and fallback fixtures

With a one-cell focus pointer and `□` unchecked, test checked values `e\u0301`, `\uE0B0`, `🎯`, `👩‍💻`, and `✈️`. Assert backend widths of 1, 1, 2, 4, and 1 respectively on the current baseline. Expected label starts are columns 5, 5, 6, 8, and 5 for both rows in each pair. At five columns with only the four-cell marker too wide, use the compact `x` / `-` markers and keep the label’s first cell at column 5. Replace the sequence as a whole. At four columns in ASCII mode, use the focus pointer, a gap, then the clipped label from column 3. At one column use only `>`. These are backend cell-model expectations. Actual font and emulator discrepancies remain environment-specific.

### Integration checks

**Private style compatibility.** Keep the current seven style roles and merge rules at the private checkpoint. Use internal dim styles for suggestion, description, and selection count with terminal-default foreground and background. Keep the literal `Example:` cue. Apply existing `input` overrides to editable value cells, with terminal-default padding. In the frame slice test a legacy `input` background at width 28 with short text, then with 35 ASCII characters. Verify the occupied cells carry the background, short-text trailing padding does not, the caret stays visible as the editor scrolls, and submission returns all 35 characters. Do not commit the new private role names as public.

**Color-depth precedence.** Inspect the same `Output` that the runner passes to the application, including an injected output. Test nonempty `NO_COLOR` with an explicit RGB override and expect monochrome. With no `NO_COLOR`, test explicit 16-color output with a true-color hint and expect the override. Without an explicit override, a VT output defaulting to 256 colors plus `COLORTERM=truecolor` selects RGB; without that hint keep the output default. A 16-color backend keeps its default even with the hint. Capture the VT encoder separately and verify RGB, indexed, ANSI, and no-color branches plus the background reset after the colored span.

- Seed the screen with a sentinel before each prompt. After submit, Esc, Ctrl+C, and a validator exception, verify the live frame is gone, the sentinel remains, and another prompt can run. Run the existing regression suite.
- Remap toggle in one prompt and assert the replacement key appears in the hint, changes the checked state, and leaves the displaced key without that action. Repeat the focus and selection fixture in monochrome.
- Use a byte-capturing output to exercise depth precedence and assert exact RGB, 256-color index, ANSI slot, and no-color encodings independently of the screen model. Check that a custom span background colors only those cells and that following cells use the terminal background. Inspect light, dark, and tinted canvases using the same frame.
- Use a description and suggestion containing Escape and a newline. Verify visible escapes, stable placement, and no raw control output originating in either value.
- Build and install a wheel in isolation. Load each bundled preset and run the three demos. Test theme precedence across built-in, custom, session, and per-call settings. Reject unknown roles, invalid colors, and control characters in markers before acquiring the terminal.

The viewport sizes, line budgets, and fixture values are proposed acceptance targets. The exact public style and key support guarantees and advertised Python and terminal support remain open.

## Implementation verification

The private frame and color-depth checkpoint passed on Linux with Python 3.14.8. The regression suite covers the 60 × 10 and 28 × 6 frames, empty and edited suggestions, validation and cursor position, independent focus and selection, resize, Unicode and ASCII marker widths, legacy span backgrounds, and color encoding and precedence.

An isolated wheel install ran all three examples at both reference sizes in a Linux pseudoterminal. Validation, resize, Esc, and terminal attribute restoration passed. Visual legibility on different terminal profiles and fonts remains a manual check.

Public theme loading, preset resources, public frame inputs, and theme selection in the examples remain pending their approval gates. The existing prompt signatures and legacy style overrides remain in use.

## Open Questions

- Which public style and key settings should InputFlow guarantee?
- Which Python versions and terminal environments should InputFlow advertise as supported?
- What final public theme API and JSON schema should InputFlow commit to, and which frame inputs should be public?

## References

- [Unicode guidance on terminal width](https://www.unicode.org/reports/tr11/)
- [Unicode emoji presentation and variation selectors](https://www.unicode.org/reports/tr51/)
- [Terminal cell width measurement](https://wcwidth.readthedocs.io/en/stable/intro.html)
- [IBM Carbon spacing guidance](https://www.carbondesignsystem.com/building-blocks/foundations/spacing/overview)
- [W3C keyboard interaction guidance](https://www.w3.org/WAI/ARIA/apg/practices/keyboard-interface/)
- [GOV.UK Design System contribution criteria](https://design-system.service.gov.uk/community/contribution-criteria/)
