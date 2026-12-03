from dataclasses import dataclass
from typing import Protocol

from prompt_toolkit.layout import Layout


@dataclass(frozen=True, slots=True)
class Choice[T]:
    """A displayed label and the value returned when it is chosen."""

    label: str
    value: T


class PromptCancelled(Exception):  # noqa: N818 - public cancellation API
    """The user cancelled the active prompt."""


@dataclass(frozen=True, slots=True)
class Submit[T]:
    value: T


class Continue:
    pass


class Element[T](Protocol):
    layout: Layout

    def handle(self, action: str) -> Continue | Submit[T]: ...


def plain(text: str) -> str:
    return "".join(character if character.isprintable() else ascii(character)[1:-1] for character in text)
