from dataclasses import dataclass
from unicodedata import category, normalize

from prompt_toolkit.utils import get_cwidth


def _variation(char: str) -> bool:
    return "\ufe00" <= char <= "\ufe0f" or "\U000e0100" <= char <= "\U000e01ef"


def _base(char: str) -> bool:
    return bool(
        char and not char.isspace() and get_cwidth(char) > 0 and (category(char)[0] != "C" or category(char) == "Co")
    )


def validate_marker(marker: str) -> None:
    if not marker or marker != marker.strip() or get_cwidth(marker) < 1:
        raise ValueError(f"Invalid prompt marker: {marker!r}")
    has_base = False
    for index, char in enumerate(marker):
        if char == "\u200d":
            if not has_base or not _base(marker[index + 1 : index + 2]):
                raise ValueError(f"Invalid joiner in prompt marker: {marker!r}")
        elif _variation(char):
            if not index or not _base(marker[index - 1]):
                raise ValueError(f"Invalid variation selector in prompt marker: {marker!r}")
        elif (
            (category(char)[0] == "C" and category(char) != "Co")
            or (char.isspace() and char != " ")
            or char in "\u034f\u115f\u1160\u17b4\u17b5\u3164\uffa0"
            or "\u180b" <= char <= "\u180f"
        ):
            raise ValueError(f"Invalid character in prompt marker: {marker!r}")
        else:
            has_base = _base(char) or (has_base and category(char)[0] == "M")
    if not any(_base(char) for char in marker):
        raise ValueError(f"Prompt marker has no visible base: {marker!r}")


def _comparison_key(marker: str) -> str:
    return "".join(
        char for char in normalize("NFC", marker) if not char.isspace() and char != "\u200d" and not _variation(char)
    )


@dataclass(frozen=True, slots=True)
class Markers:
    focus: str = "›"
    checked: str = "[x]"
    unchecked: str = "[ ]"
    input: str = "›"
    ascii: bool = False

    def __post_init__(self) -> None:
        for marker in (self.focus, self.checked, self.unchecked, self.input):
            validate_marker(marker)
        if len({_comparison_key(marker) for marker in (self.focus, self.checked, self.unchecked)}) != 3:
            raise ValueError("focus, checked, and unchecked markers must be distinct")


UNICODE = Markers()
ASCII = Markers(focus=">", input=">", ascii=True)

COMPACT = Markers(checked="x", unchecked="-")
COMPACT_ASCII = Markers(focus=">", checked="x", unchecked="-", input=">", ascii=True)
