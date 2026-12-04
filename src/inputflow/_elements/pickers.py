from collections.abc import Callable, Mapping, Sequence

from prompt_toolkit.formatted_text import StyleAndTextTuples
from prompt_toolkit.layout import DynamicContainer, Layout, Window
from prompt_toolkit.layout.controls import FormattedTextControl
from prompt_toolkit.utils import get_cwidth

from .._presentation.layout import Frame, clip, plain, wrap
from .._presentation.markers import COMPACT, COMPACT_ASCII, UNICODE, Markers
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
        bindings: Mapping[str, str],
        *,
        description: str = "",
        markers: Markers = UNICODE,
    ) -> None:
        self.choices = choices
        self.checked = checked
        self.result = result
        self.focus = 0
        self.labels = tuple(plain(choice.label) for choice in choices)
        self.markers = markers
        self._columns = 0
        self._wrapped: list[list[str]] = []
        self._total_height = 0
        self._budget = 1
        self.rows = FormattedTextControl(self._rows, focusable=True, show_cursor=False)
        self.window = Window(self.rows, height=lambda: self._budget, wrap_lines=False)
        frame = Frame(message, bindings, self._control, self._measure, description=description, count=self._count)
        self.layout = Layout(DynamicContainer(frame.container), focused_element=self.rows)

    def _count(self) -> str:
        return "" if self.checked is None else f"{len(self.checked)} selected"

    def _marker_widths(self, markers: Markers) -> tuple[int, int]:
        if self.checked is None:
            return max(get_cwidth(markers.current), get_cwidth(markers.other)), 0
        return get_cwidth(markers.focus), max(get_cwidth(markers.checked), get_cwidth(markers.unchecked))

    def _measure(self, columns: int) -> tuple[int, int]:
        if columns != self._columns:
            self._columns = columns
            self._profile = self.markers
            focus, state = self._marker_widths(self._profile)
            if focus + 1 + (state + 1 if state else 0) >= columns:
                self._profile = COMPACT_ASCII if self.markers.ascii else COMPACT
                focus, state = self._marker_widths(self._profile)
            if focus + 1 + (state + 1 if state else 0) >= columns:
                state = 0
            self._focus_width = focus
            self._state_width = state
            self._prefix = focus + 1 + (state + 1 if state else 0)
            self._label_width = max(0, columns - self._prefix)
            self._wrapped = [wrap(label, self._label_width) or [""] for label in self.labels]
            self._total_height = sum(map(len, self._wrapped))
        return len(self._wrapped[self.focus]), self._total_height

    def _control(self, columns: int, budget: int) -> Window:
        self._budget = budget
        return self.window

    def _visible(self) -> list[tuple[int, int]]:
        focus_lines = len(self._wrapped[self.focus])
        visible = [(self.focus, line) for line in range(min(focus_lines, self._budget))]
        distance = 1
        while len(visible) < self._budget:
            for index in (self.focus - distance, self.focus + distance):
                if 0 <= index < len(self._wrapped):
                    remaining = self._budget - len(visible)
                    visible.extend((index, line) for line in range(min(remaining, len(self._wrapped[index]))))
            distance += 1
        return sorted(visible)

    def _rows(self) -> StyleAndTextTuples:
        fragments: StyleAndTextTuples = []
        for index, line in self._visible():
            if fragments:
                fragments.append(("", "\n"))
            focused = index == self.focus
            role = "class:focus" if focused else "class:option"
            if line:
                fragments.append(("", " " * self._prefix))
            else:
                if focused:
                    fragments.append(("[SetCursorPosition]", ""))
                if self.checked is None and self._columns > self._prefix:
                    marker = self._profile.current if focused else self._profile.other
                else:
                    marker = self._profile.focus if focused else ""
                if get_cwidth(marker) > self._columns:
                    marker = ">" if self.markers.ascii else "›"
                fragments.append((role, marker))
                if self._label_width:
                    fragments.append(("", " " * (self._focus_width - get_cwidth(marker) + 1)))
                    if self._state_width and self.checked is not None:
                        checked = index in self.checked
                        state = self._profile.checked if checked else self._profile.unchecked
                        fragments.extend([
                            ("class:selected" if checked else "class:unchecked", state),
                            ("", " " * (self._state_width - get_cwidth(state) + 1)),
                        ])
            label = self._wrapped[index][line]
            if focused and line + 1 == self._budget and line + 1 < len(self._wrapped[index]):
                label = clip(label + "…", self._label_width)
            fragments.append((role, label))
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
