from collections.abc import Callable, Mapping
from dataclasses import dataclass

from prompt_toolkit.application.current import get_app
from prompt_toolkit.formatted_text import StyleAndTextTuples
from prompt_toolkit.layout import HSplit, VSplit, Window
from prompt_toolkit.layout.containers import Container
from prompt_toolkit.layout.controls import FormattedTextControl
from prompt_toolkit.utils import get_cwidth


def plain(text: str) -> str:
    return "".join(character if character.isprintable() else ascii(character)[1:-1] for character in text)


def clip(text: str, width: int, truncation: str = "…") -> str:
    if get_cwidth(text) <= width:
        return text
    if width <= 0:
        return ""
    end = 0
    remaining = width - get_cwidth(truncation)
    for character in text:
        remaining -= get_cwidth(character)
        if remaining < 0:
            break
        end += 1
    return text[:end] + truncation


def wrap(text: str, width: int, truncation: str = "…") -> list[str]:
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
            lines.append(truncation)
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


def _hint_rows(
    bindings: Mapping[str, str], columns: int, budget: int, ascii_only: bool
) -> tuple[StyleAndTextTuples, ...]:
    names = {"enter": "Enter", "escape": "Esc", "space": "Space"}
    names |= {"up": "Up", "down": "Down"} if ascii_only else {"up": "↑", "down": "↓"}
    primary = []
    if "toggle_selection" in bindings:
        primary.append((names.get(bindings["toggle_selection"], bindings["toggle_selection"]), "Toggle"))
    submit = "Confirm" if primary else "Select" if "move_up" in bindings else "Submit"
    primary.append((names.get(bindings["submit"], bindings["submit"]), submit))
    secondary = []
    if "move_up" in bindings:
        up, down = bindings["move_up"], bindings["move_down"]
        if (up, down) == ("up", "down"):
            secondary.append(("Up/Down" if ascii_only else "↑↓", "Move"))
        else:
            secondary.extend(((names.get(up, up), "Up"), (names.get(down, down), "Down")))
    secondary.append((names.get(bindings["cancel"], bindings["cancel"]), "Cancel"))

    def width(pair: tuple[str, str]) -> int:
        return get_cwidth(pair[0]) + 1 + get_cwidth(pair[1])

    primary = [pair for pair in primary if width(pair) <= columns]
    secondary = [pair for pair in secondary if width(pair) <= columns]

    def pack() -> list[list[tuple[str, str]]]:
        pairs = primary + secondary
        if pairs and sum(map(width, pairs)) + 3 * (len(pairs) - 1) <= columns:
            return [pairs]
        packed = []
        for group in (primary, secondary):
            used = 0
            for pair in group:
                size = width(pair)
                if not used or used + 3 + size > columns:
                    packed.append([pair])
                    used = size
                else:
                    packed[-1].append(pair)
                    used += 3 + size
        return packed

    packed = pack()
    while len(packed) > budget:
        (secondary if secondary else primary).pop()
        packed = pack()
    result = []
    for line in packed:
        fragments: StyleAndTextTuples = []
        for key, action in line:
            if fragments:
                fragments.append(("", "   "))
            fragments.extend([("class:key", key), ("", " "), ("class:hint", action)])
        result.append(fragments)
    return tuple(result)


@dataclass(frozen=True)
class FrameRows:
    question: str
    description: tuple[str, ...]
    control: int
    error: tuple[str, ...]
    count: str
    hints: tuple[StyleAndTextTuples, ...]
    spacers: bool = False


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
    *,
    picker: bool = False,
    inset: int = 0,
    ascii_only: bool = False,
) -> FrameRows:
    truncation = ">" if ascii_only else "…"
    question = clip(message, columns, truncation) if rows > 1 and not (rows == 2 and error) else ""
    available = max(0, rows - bool(question) - 1)
    errors = wrap(error, columns, truncation)[:available]
    available -= len(errors)
    control = min(max(3, focused_height), total_height, available + 1)
    available -= control - 1
    count = clip(count, columns - inset, truncation) if available > 0 else ""
    available -= bool(count)
    full_footer = _hint_rows(bindings, columns - inset, len(bindings), ascii_only)
    spacers = picker and bool(inset) and available >= len(full_footer) + 2
    available -= 2 * spacers
    hints = _hint_rows(bindings, columns - inset, available, ascii_only)
    available -= len(hints)
    extra = min(total_height - control, available)
    control += extra
    available -= extra
    description_rows = wrap(description, columns, truncation)[:available] if columns > 28 and rows > 6 else []
    return FrameRows(question, tuple(description_rows), control, tuple(errors), count, hints, spacers)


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
        picker: bool = False,
        ascii_only: bool = False,
    ) -> None:
        self.message = plain(message)
        self.description = plain(description)
        self.bindings = bindings
        self.control = control
        self.measure = measure
        self.error = error
        self.count = count
        self.picker = picker
        self.ascii_only = ascii_only

    def container(self) -> Container:
        size = get_app().output.get_size()
        columns, rows = max(1, size.columns), max(1, size.rows)

        def allocate(inset: int) -> FrameRows:
            focused, total = self.measure(columns - inset)
            return frame_rows(
                columns,
                rows,
                self.message,
                self.description,
                self.error(),
                self.bindings,
                focused,
                total,
                self.count(),
                picker=self.picker,
                inset=inset,
                ascii_only=self.ascii_only,
            )

        inset = 2 if self.picker and columns > 28 else 0
        plan = allocate(inset)
        if inset and not plan.spacers:
            inset = 0
            plan = allocate(inset)

        def indent(container: Container, height: int = 1) -> Container:
            return VSplit([Window(width=inset, height=height), container], height=height) if inset else container

        children: list[Container] = []
        if plan.question:
            children.append(_block((plan.question,), "class:message"))
        if plan.description:
            children.append(_block(plan.description, "class:description"))
        if plan.spacers:
            children.append(Window(height=1))
        children.append(indent(self.control(columns - inset, plan.control), plan.control))
        if plan.spacers:
            children.append(Window(height=1))
        if plan.error:
            children.append(_block(plan.error, "class:error"))
        if plan.count:
            children.append(indent(_block((plan.count,), "class:count")))
        children.extend(
            indent(Window(FormattedTextControl(fragments), height=1, wrap_lines=False)) for fragments in plan.hints
        )
        return HSplit(children)
