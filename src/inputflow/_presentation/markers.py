from dataclasses import dataclass
from unicodedata import category

from prompt_toolkit.utils import get_cwidth


@dataclass(frozen=True, slots=True)
class Markers:
    focus: str = "›"
    checked: str = "[x]"
    unchecked: str = "[ ]"
    current: str = "●"
    other: str = "○"
    input: str = "›"
    ascii: bool = False

    def __post_init__(self) -> None:
        for marker in (self.focus, self.checked, self.unchecked, self.current, self.other, self.input):
            if (
                not marker.strip()
                or any(category(char) in {"Cc", "Cs", "Zl", "Zp"} for char in marker)
                or get_cwidth(marker) < 1
            ):
                raise ValueError(f"Invalid prompt marker: {marker!r}")
        if self.checked.strip() == self.unchecked.strip() or self.current.strip() == self.other.strip():
            raise ValueError("Prompt state markers must be distinct")


UNICODE = Markers()
ASCII = Markers(">", "[x]", "[ ]", ">", "o", ">", ascii=True)

COMPACT = Markers(checked="x", unchecked="-")
COMPACT_ASCII = Markers(">", "x", "-", ">", "o", ">", ascii=True)
