# InputFlow demos

Run the demo menu from the repository root:

```sh
mise run demo
```

To use uv directly:

```sh
uv run --project examples --locked inputflow-examples
```

Enter a number to run a demo, or enter `0` to exit. The menu has separate demos for text input, single choice, and multiple choice. Press Esc during a demo to return to the menu.

Each demo lives in its own module under `src/inputflow_examples/`:

- [Text input](src/inputflow_examples/text_input.py)
- [Single choice](src/inputflow_examples/single_choice.py)
- [Multiple choice](src/inputflow_examples/multiple_choice.py)

The [menu entry point](src/inputflow_examples/__init__.py) handles navigation and cancellation.

## Compare prompt themes

Start with the adaptive default. To try your own JSON theme, pass its path to the demo:

```sh
mise run demo --theme-file /absolute/path/to/theme.json
```

A minimal theme file looks like this:

```json
{
  "version": 1,
  "styles": {"focus": {"fg": "#4A8094"}},
  "markers": {"checked": "[+]"}
}
```

The comparison uses 80 × 24 and 32 × 24 terminals. In text input, enter `My Project` to trigger validation, then edit it to `my-project`. In single choice, move once to Standard. In multiple choice, move once to Scheduled backups, press Space, then move again to see the check stay on the selected row. Repeat on light and dark backgrounds. Use `NO_COLOR=1` to compare monochrome output.

The demo also accepts `--theme PRESET` for bundled presets. The four named palettes are pending redistribution clearance.
