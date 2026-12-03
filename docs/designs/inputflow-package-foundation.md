# InputFlow package foundation

- **Author** — hyperoot
- **Date** — 2026-12-03
- **Review status** — Proposed
- **Implementation state** — Implemented, pending native Windows Terminal acceptance

## Overview

InputFlow is an installable Python library for adding interactive terminal prompts to existing commands. The first release provides single-line text, single choice, and multiple choice. A command can use all three in sequence to collect a project name, choose a deployment target, and select optional features.

A session shares configuration across prompts. InputFlow defines the public Python API, element behavior, and appearance. Prompt Toolkit is the initial backend for terminal input, drawing, and cleanup.

## The Problem

A CLI developer needs familiar controls and consistent results across several questions in the same command. They need to customize the keys and appearance where the surrounding application calls for it. After each interaction, the command needs a usable terminal and enough information to decide whether to continue, return to a menu, or stop setup.

Saved selections also need to survive changes to option order. Prompts must distinguish valid empty answers from cancellation, and redraws and resizing must preserve the current focused row and checked selections without leaving stale rows.

## Goals

- Provide an installable package with typed results. Text returns a string, single choice returns one original Python value, and multiple choice returns checked values in current option order. Choices carry a display label and a value.
- Support editable single-line defaults and caller-supplied validation. An invalid submission shows a message and stays editable. An accepted string is returned as entered.
- Start both pickers on the first row. Up and Down stop at the list boundaries. Single choice submits the focused option. Multiple choice toggles the focused row with Space and accepts an empty selection. Both pickers reject an empty option list before taking terminal control.
- Restore checked rows from saved values regardless of option order. Skip missing values and report ambiguous matches before opening the prompt.
- Share key and style settings through a reusable session. Allow each call to override them. Keep visible shortcuts consistent with active bindings and distinguish focus from selection without color.
- Restore the terminal after submission, cancellation, interruption, or error. Esc cancels the current prompt and raises `PromptCancelled`. Ctrl+C propagates `KeyboardInterrupt`. Submission and cancellation clear the live prompt and preserve earlier command output. The caller controls any permanent transcript.
- Verify all three prompts through a clean installation of the built wheel. Include native Windows Terminal when checking key handling, terminal cleanup, and visual stability.

## Non-Goals

The first release scope excludes searchable lists, selection limits, multiline and sensitive text, boolean prompts, spinners, form orchestration, and named theme packs. Full-screen workspaces, shell wrappers, and alternate terminal backends are outside this design.

## Open Questions

- Which key names and style syntax should the public API guarantee in the first release?
- Which Python versions and terminal environments should the release advertise as supported?

## Technical Plan

### Public interface

Export `Session`, `Choice`, and `PromptCancelled` from `inputflow`. Each prompt method is synchronous. A `Choice[T]` pairs a display label with the Python value the caller receives. The signatures below describe the public interface.

```python
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Choice[T]:
    label: str
    value: T


class PromptCancelled(Exception):
    pass


class Session:
    def __init__(
        self,
        *,
        keys: Mapping[str, str] | None = None,
        style: Mapping[str, str] | None = None,
    ) -> None: ...

    def text(
        self,
        message: str,
        *,
        default: str = "",
        validate: Callable[[str], str | None] | None = None,
        keys: Mapping[str, str] | None = None,
        style: Mapping[str, str] | None = None,
    ) -> str: ...

    def choose[T](
        self,
        message: str,
        choices: Sequence[Choice[T]],
        *,
        keys: Mapping[str, str] | None = None,
        style: Mapping[str, str] | None = None,
    ) -> T: ...

    def choose_many[T](
        self,
        message: str,
        choices: Sequence[Choice[T]],
        *,
        selected: Sequence[T] = (),
        keys: Mapping[str, str] | None = None,
        style: Mapping[str, str] | None = None,
    ) -> list[T]: ...
```

### Prompt lifecycle

```text
Python command -> resolve settings and prepare fresh prompt state
                        |
                        v
                Prompt Toolkit inline application
                 key -> action -> state -> redraw
                        |
                        v
                clear live region and restore terminal
                        |
                        v
                return value or raise to the caller
```

1. **Prepare.** A session snapshots its constructor mappings and shares them across calls. Resolve fresh state and configuration before taking terminal control. Apply element defaults, then session overrides, then call overrides. Both picker methods raise `ValueError` for an empty choice sequence before acquiring the terminal. Reject ambiguous preselection and binding conflicts at this point. Reject unsuitable interactive streams, including redirected or closed terminal input or output, with `RuntimeError` before taking ownership. Allow only one active prompt on a terminal, including across sessions. An overlapping or nested call raises `RuntimeError` before taking ownership.
2. **Run.** The shared runner owns one inline Prompt Toolkit application per call. Prompt Toolkit decodes keys, including Escape and arrow sequences, and supplies the layout, text editing, and drawing facilities. InputFlow maps decoded keys to actions and passes them to the active element. Each element exposes its state for presentation and reports a result when its submit action succeeds. Keep the live display within the available terminal area. Scroll picker rows to keep focus visible and prioritize the focused row or current edit when hints and errors compete for space. Focus and checked indicators remain distinct without color.
3. **Finish.** On every exit after acquisition, clear the live region, preserve earlier command output, and restore the terminal before returning or raising. Esc invokes the cancel action by default and raises `PromptCancelled`. Ctrl+C propagates `KeyboardInterrupt`, and end of input reported by the backend during the prompt raises `EOFError`. Caller exceptions, including exceptions from validators, propagate after cleanup. The caller can catch any of these outcomes and reuse the session.

### Private runner contract

Each call provides resolved bindings and styles, a fresh element with a layout and action handler, and private input and output adapters. The action handler returns a private tagged outcome, either `Continue` after updating state or `Submit(value)`. The runner redraws on `Continue` and exits with the payload of `Submit`, including `None`. Exceptions retain the cleanup and propagation path below. Use a process-wide nonblocking guard for the first release's default console stream pair, acquired after preflight and released in a `finally` block after terminal cleanup. Reject nested or overlapping calls across sessions with `RuntimeError`. Run one inline application with `full_screen=False` and `erase_when_done=True`. Deliver an accepted result through `Application.exit(result=...)`. Route cancellation, interrupt, and exceptions from element callbacks through `Application.exit(exception=...)` so the runner unwinds before propagating them. Specify `EOFError` for end of input reported by the backend during the prompt. Keep the preflight rejection of unsuitable streams separate.

### Element state and results

- **Single choice.** Keep the focused row index, starting at zero. Up and Down are the default navigation keys and stop at the list boundaries. The submit action, bound to Enter by default, returns that row's original value.
- **Multiple choice.** Keep checked row indices separately from the focused index. Space toggles the focused row by default. Resolve saved values against current options using Python equality. In the worst case, matching compares each saved value with every available choice. This preserves support for unhashable values and is intended for interactive lists. Skip missing values, check a uniquely matched row once, and raise `ValueError` reporting each matching row's position and display label if a saved value matches more than one. The submit action returns one value per checked row in current option order, including an empty list when no rows are checked.
- **Single-line text.** Start from the editable default. On submission, call the synchronous validator with the current text if one is supplied. `None` accepts the string as entered. An error message appears inline and preserves the draft and editing position. Further editing clears the previous validation message. Reject line breaks in the configured default before starting the prompt. On paste, replace each CRLF, CR, or LF line break with a space before inserting it. Pass the resulting editable draft unchanged to the validator.

### Display text and input

Render caller-provided prompt messages, labels, and validation errors as plain text. Display control characters as visible escapes so they cannot change terminal state. Keep style application under the presentation layer's control.

### Configuration and package boundaries

InputFlow owns the public action names and style roles. The tentative action set is submit, cancel, move up, move down, and toggle selection. Navigation applies to the pickers, and toggling applies to multiple choice. The tentative style roles cover the prompt message, editable input, option rows, focus, checked markers, hints, and errors. Resolve applicable settings before opening a prompt. A remap replaces the old trigger for that action. Use the resolved map for dispatch and visible hints. Reject active collisions with a diagnostic naming the key and competing actions. Reject text remaps that take over ordinary typing or editing keys, and reserve Ctrl+C for `KeyboardInterrupt`. The exact accepted key and style syntax remains open.

Expose the agreed API from `src/inputflow/__init__.py` and keep the terminal integration internal to the package. Declare Prompt Toolkit as the direct runtime dependency in `pyproject.toml` and update `uv.lock` with the dependency change. Keep the demo in the separate examples project and exercise the same public API a downstream command imports.

## Alternatives Considered

### Terminal backend

A Rich-based design was considered for its styling and live output. It would still need a separate approach to key handling, text editing, and coordinating redraws with the active input. Prompt Toolkit gives InputFlow one backend for input, editing, and drawing, which fits the first release's dependency and terminal ownership goals.

A custom Python backend could remove the runtime dependency and give InputFlow direct control over terminal behavior. It would also make InputFlow responsible for key decoding, character widths, redraws, and terminal restoration across platforms. A Rust extension could preserve a Python interface, but would add native wheel builds and platform testing. The first release uses Prompt Toolkit and keeps it behind the package API so either backend can be evaluated later against a concrete limitation.

### Saved selection by row index

An index identifies a specific row even when two choices carry equal values. That works for a fixed list, but a saved index can select a different option after the list changes. The agreed API accepts saved values so preselection survives reordering. It rejects ambiguous matches because a saved value cannot identify which matching row was intended.

Failing on every missing saved value would make configuration drift visible immediately, at the cost of blocking a user from opening the picker after an option is removed. The agreed behavior skips missing values and lets the caller decide whether to update its stored settings after submission.

### Automatic completion lines

A prompt could replace its live display with a summary on submission. This would give multi-step setup commands a transcript with little caller code, but it would also commit answers to scrollback by default and make it harder to return cleanly to a menu. The agreed behavior clears the live region on submission and cancellation. The caller can print each answer, print a single summary at the end, or leave scrollback as it was.

## Detailed Implementation

Use the checkout's current Python 3.14 minimum as the development baseline. The first slice implements the settled picker behavior, terminal cleanup, and configuration precedence. Exercise key remapping, matching hints, and style overrides with controlled test inputs. The exact key names and style syntax in those checks are provisional until the public contract is agreed.

1. **Deliver inline multi-select first.** Modify `pyproject.toml`, `uv.lock`, and `examples/uv.lock` together to add Prompt Toolkit and keep the editable demo runnable with its locked environment. Modify `src/inputflow/__init__.py` to export `Session`, `Choice`, and `PromptCancelled` while preserving `hello()`. Create `src/inputflow/_prompt.py` for public types and the private action outcomes. Create `src/inputflow/_session.py` for terminal ownership, settings resolution, and the runner. Create `src/inputflow/_pickers.py` for picker state, preselection, and presentation. Modify `examples/src/inputflow_examples/__init__.py` to add the picker demo and catch `PromptCancelled` at its boundary. Create `tests/test_pickers.py` and `tests/test_session.py`. Run the unit suite and `mise run demo`, or invoke the demo directly with `uv run --project examples --locked inputflow-examples`. Give the picker demo enough choices to exceed the viewport after shrinking. On native Windows Terminal, verify the first slice's tall list, resize, arrow keys followed by Esc, prior output preservation, and return to the demo menu.
2. **Add single choice.** Modify `src/inputflow/_pickers.py` and `src/inputflow/_session.py` to reuse list navigation and presentation while returning the focused value. Modify `tests/test_pickers.py` and `tests/test_session.py` to cover the single-choice path and a sequence with both pickers. Run the unit suite before adding text.
3. **Add single-line text.** Create `src/inputflow/_text.py` for editing and validation. Modify `src/inputflow/_session.py` to run it through the shared lifecycle and `tests/test_session.py` to cover retries, paste, exceptions, and reuse. Modify `examples/src/inputflow_examples/__init__.py` to add a setup demo that runs all three prompts and prints its own summary. Run the unit suite and the setup demo.
4. **Verify the installed package.** Build a wheel, install it in a clean environment, and run the existing demo entry point from outside the checkout. Use the unit suite for controlled error and recovery cases. Record the commands and terminal walkthrough in `docs/development.md`.
5. **Update the design records.** Modify this draft and `docs/designs/SITEMAP.md` when review or implementation evidence changes, tracking those states independently.

### Automated verification

Run `uv run --locked python -m unittest discover -s tests` at each checkpoint. Inject pipe input and recorded output through a private runner seam and bound each interactive test with a timeout. In `tests/test_session.py`, wait for the first frame of a single-choice prompt containing `Choice("Skip", None)`, then submit and assert the call finishes and returns `None`. Verify first-row focus with a lower prechecked row, reordered and repeated saved values, unhashable values, missing values, and ambiguous matches. Assert that configuration errors occur before acquisition and that constructor settings are snapshotted, per-call overrides take precedence, and a later call has its own state. Exercise both the remapped key and the displaced key, and check the visible hint. Cover escaped display controls and multiline paste as well as cleanup after cancellation, interrupt, and validator failure.

Drive pipe input only after the first rendered frame signals readiness. Use a private recording output with a small screen model for the cursor, text, and erase operations the prompt uses. Seed it with a sentinel line and assert that the final screen preserves the sentinel and clears the prompt cells. Give interactive cases a two-second watchdog that schedules application exit on its own loop, waits for cleanup, and fails the test. Use a separate bounded process for a test capable of stalling that loop. Exercise rejected streams through preflight, nested calls from an action or validator, overlap across sessions while the first frame is active, and pipe closure followed by a successful second prompt. For the provisional text-submit remap, type distinct text before and after pressing Enter, then press the replacement key. Assert the prompt stays active after Enter, the hint names the replacement, and only the replacement submits the complete draft. Keep the existing picker remap check and assert the displaced toggle leaves selection unchanged. Verify both empty-choice entry points and ambiguous-match diagnostic contents with a runner probe that confirms no terminal acquisition.

Run the clean wheel walkthrough on the development baseline and include native Windows Terminal in verification. Record the versions and terminals actually tested. Release acceptance requires compatibility checks for the agreed public key and style vocabulary and verification against the agreed Python and terminal support matrix.

### Installed-wheel and terminal walkthrough

From the checkout root, build and install the wheel in a temporary environment. Use the isolated interpreter to run the existing demo entry point by absolute path. Isolated mode keeps the demo's source directory off Python's import path, so the demo imports InputFlow from the wheel environment.

```sh
demo="$PWD/examples/src/inputflow_examples/__init__.py"
scratch=$(mktemp -d)
uv build --wheel --out-dir "$scratch/wheels"
uv venv --python 3.14 "$scratch/venv"
uv pip install --python "$scratch/venv/bin/python" "$scratch"/wheels/inputflow-*.whl
cd "$scratch"
./venv/bin/python -I -c 'import runpy, sys; raise SystemExit(runpy.run_path(sys.argv.pop(1))["main"]())' "$demo"
```

On native Windows Terminal, run from the checkout root in PowerShell.

```powershell
$demo = (Resolve-Path examples/src/inputflow_examples/__init__.py).Path
$scratch = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
New-Item -ItemType Directory -Path $scratch | Out-Null
$wheelDir = Join-Path $scratch 'wheels'
$venv = Join-Path $scratch 'venv'
uv build --wheel --out-dir $wheelDir
uv venv --python 3.14 $venv
$python = Join-Path $venv 'Scripts/python.exe'
$wheel = Get-ChildItem $wheelDir -Filter 'inputflow-*.whl' | Select-Object -First 1
uv pip install --python $python $wheel.FullName
Push-Location $scratch
try {
    & $python -I -c "import runpy, sys; raise SystemExit(runpy.run_path(sys.argv.pop(1))['main']())" $demo
} finally {
    Pop-Location
}
```

- Choose **Run setup**. Submit a blank project name and verify that validation keeps the prompt open. Enter a name, select a deployment target, then submit with no features checked. Verify the caller's summary and return to the menu.
- Choose **Choose features**. Check that the toggle hint shows `s`, Space leaves selections unchanged, and focus and selection remain distinguishable. Navigate beyond the initial viewport, shrink the terminal, and verify that the focused option stays visible. Press Esc and verify the menu still accepts input and earlier output survives.
- Repeat a prompt with Ctrl+C and verify the demo exits with status 130 and returns terminal control. The unit suite covers validator exceptions and session reuse after interrupted prompts.

## Implementation verification

On Linux with Python 3.14.8, the standard-library tests and all eight clean-wheel scenarios passed. The former standalone wheel fixture ran from a temporary directory outside the checkout, with each scenario driven through a pseudoterminal. The runs checked returned values, exception recovery, and restored terminal attributes. This does not establish visual behavior in native Windows Terminal. Native Windows Terminal acceptance remains pending.
