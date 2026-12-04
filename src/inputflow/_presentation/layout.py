from collections.abc import Callable, Mapping
from dataclasses import dataclass

from prompt_toolkit.application.current import get_app
from prompt_toolkit.formatted_text import StyleAndTextTuples
from prompt_toolkit.layout import HSplit, Window
from prompt_toolkit.layout.containers import Container
from prompt_toolkit.layout.controls import FormattedTextControl
from prompt_toolkit.utils import get_cwidth


def plain(text: str) -> str:
    return "".join(character if character.isprintable() else ascii(character)[1:-1] for character in text)


def clip(text: str, width: int) -> str:
    if get_cwidth(text) <= width:
        return text
    if width <= 0:
        return ""
    end = 0
    remaining = width - get_cwidth("…")
    for character in text:
        remaining -= get_cwidth(character)
        if remaining < 0:
            break
        end += 1
    return text[:end] + "…"


def wrap(text: str, width: int) -> list[str]:
    if not text or width < 1:
        return []
    lines: list[str] = []
    while get_cwidth(text) > width:
        end = 0
        remaining = width
        for character in text:
            remaining -= get_cwidth(character)
            if remaining < 0:
                break
            end += 1
        if not end:
            lines.append("…")
            text = text[1:]
            continue
        boundary = text.rfind(" ", 0, end + 1)
        if boundary > 0:
            end = boundary
        lines.append(text[:end])
        text = text[end:].lstrip(" ")
    if text:
        lines.append(text)
    return lines


def _hint_rows(bindings: Mapping[str, str], columns: int, compact: bool, budget: int) -> list[str]:
    names = {"enter": "Enter", "escape": "Esc", "space": "Space", "up": "↑", "down": "↓"}
    submit = "Submit"
    movement = []
    if "move_up" in bindings:
        submit = "Confirm" if "toggle_selection" in bindings else "Choose"
        up, down = bindings["move_up"], bindings["move_down"]
        movement = (
            ["↑↓ Move"]
            if (up, down) == ("up", "down")
            else [f"{names.get(up, up)} Up", f"{names.get(down, down)} Down"]
        )
    entries = [(pair, 0) for pair in movement]
    if "toggle_selection" in bindings:
        toggle = bindings["toggle_selection"]
        entries.append((f"{names.get(toggle, toggle)} Toggle", 3))
        if compact:
            entries = entries[-1:]
            budget = min(budget, 1)
    key = bindings["submit"]
    entries.append((f"{names.get(key, key)} {submit}", 2))
    if not compact or "toggle_selection" not in bindings:
        key = bindings["cancel"]
        entries.append((f"{names.get(key, key)} Cancel", 1))
    if compact:
        budget = min(budget, 2)
    entries = [(pair, priority) for pair, priority in entries if get_cwidth(pair) <= columns]
    while entries and budget > 0:
        rows = [entries[0][0]]
        for pair, _ in entries[1:]:
            if get_cwidth(rows[-1]) + 2 + get_cwidth(pair) <= columns:
                rows[-1] += "  " + pair
            else:
                rows.append(pair)
        if len(rows) <= budget:
            return rows
        entries.pop(min(range(len(entries)), key=lambda index: (entries[index][1], -index)))
    return []


@dataclass(frozen=True)
class FrameRows:
    question: str
    description: tuple[str, ...]
    control: int
    error: tuple[str, ...]
    count: str
    hints: tuple[str, ...]


def frame_rows(
    columns: int,
    rows: int,
    message: str,
    description: str,
    error: str,
    bindings: Mapping[str, str],
    focused_height: int,
    total_height: int,
    count: str,
) -> FrameRows:
    compact = columns <= 28 or rows <= 6
    question = clip(message, columns) if rows > 1 and not (rows == 2 and error) else ""
    available = max(0, rows - bool(question) - 1)
    errors = wrap(error, columns)[:available]
    available -= len(errors)
    control = min(max(3, focused_height), total_height, available + 1)
    available -= control - 1
    count = clip(count, columns) if available > 0 else ""
    available -= bool(count)
    hints = _hint_rows(bindings, columns, compact, available)
    available -= len(hints)
    extra = min(total_height - control, available)
    control += extra
    available -= extra
    description_rows = wrap(description, columns)[:available] if not compact else []
    return FrameRows(question, tuple(description_rows), control, tuple(errors), count, tuple(hints))


def _block(lines: tuple[str, ...], role: str) -> Window:
    fragments: StyleAndTextTuples = []
    for index, line in enumerate(lines):
        if index:
            fragments.append(("", "\n"))
        fragments.append((role, line))
    return Window(FormattedTextControl(fragments), height=len(lines), wrap_lines=False)


class Frame:
    def __init__(
        self,
        message: str,
        bindings: Mapping[str, str],
        control: Callable[[int, int], Container],
        measure: Callable[[int], tuple[int, int]],
        *,
        description: str = "",
        error: Callable[[], str] = lambda: "",
        count: Callable[[], str] = lambda: "",
    ) -> None:
        self.message = plain(message)
        self.description = plain(description)
        self.bindings = bindings
        self.control = control
        self.measure = measure
        self.error = error
        self.count = count

    def container(self) -> Container:
        size = get_app().output.get_size()
        columns, rows = max(1, size.columns), max(1, size.rows)
        focused, total = self.measure(columns)
        plan = frame_rows(
            columns, rows, self.message, self.description, self.error(), self.bindings, focused, total, self.count()
        )
        children: list[Container] = []
        if plan.question:
            children.append(_block((plan.question,), "class:message"))
        if plan.description:
            children.append(_block(plan.description, "class:description"))
        children.append(self.control(columns, plan.control))
        if plan.error:
            children.append(_block(plan.error, "class:error"))
        if plan.count:
            children.append(_block((plan.count,), "class:count"))
        if plan.hints:
            children.append(_block(plan.hints, "class:hint"))
        return HSplit(children)
