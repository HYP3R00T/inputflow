from collections.abc import Callable, Sequence

from prompt_toolkit.formatted_text import StyleAndTextTuples
from prompt_toolkit.layout import HSplit, Layout, Window
from prompt_toolkit.layout.controls import FormattedTextControl

from .._presentation.layout import plain
from .._prompt import Continue, Submit
from .._types import Choice


def preselect[T](choices: Sequence[Choice[T]], selected: Sequence[T]) -> set[int]:
    checked = set()
    for saved in selected:
        matches = [index for index, choice in enumerate(choices) if choice.value == saved]
        if len(matches) > 1:
            rows = ", ".join(f"{index + 1} ({choices[index].label!r})" for index in matches)
            raise ValueError(f"Ambiguous saved selection {saved!r} matches rows {rows}")
        checked.update(matches)
    return checked


class Picker[T, R]:
    def __init__(
        self,
        message: str,
        choices: Sequence[Choice[T]],
        checked: set[int] | None,
        result: Callable[[int, set[int]], R],
        hint: str,
    ) -> None:
        self.choices = choices
        self.checked = checked
        self.result = result
        self.focus = 0
        self.labels = tuple(plain(choice.label) for choice in choices)
        self.rows = FormattedTextControl(self._rows, focusable=True, show_cursor=False)
        self.layout = Layout(
            HSplit([
                Window(FormattedTextControl([("class:message", plain(message))]), height=1),
                Window(self.rows, wrap_lines=False, dont_extend_height=True),
                Window(FormattedTextControl([("class:hint", hint)]), height=1),
            ]),
            focused_element=self.rows,
        )

    def _rows(self) -> StyleAndTextTuples:
        fragments: StyleAndTextTuples = []
        for index, label in enumerate(self.labels):
            focused = index == self.focus
            if focused:
                fragments.append(("[SetCursorPosition]", ""))
            role = "class:focus" if focused else "class:option"
            fragments.append((role, "> " if focused else "  "))
            if self.checked is not None:
                checked = index in self.checked
                fragments.append(("class:selected" if checked else role, "[x] " if checked else "[ ] "))
            fragments.append((role, label + ("\n" if index + 1 < len(self.labels) else "")))
        return fragments

    def handle(self, action: str) -> Continue | Submit[R]:
        if action == "submit":
            return Submit(self.result(self.focus, self.checked or set()))
        if action == "move_up":
            self.focus = max(0, self.focus - 1)
        elif action == "move_down":
            self.focus = min(len(self.choices) - 1, self.focus + 1)
        elif action == "toggle_selection" and self.checked is not None:
            self.checked.symmetric_difference_update((self.focus,))
        return Continue()
