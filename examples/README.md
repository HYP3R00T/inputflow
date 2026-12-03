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
