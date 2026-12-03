from dataclasses import dataclass
from typing import Protocol

from prompt_toolkit.layout import Layout

# Keep the original pickle paths for these public types.
from ._types import Choice as Choice
from ._types import PromptCancelled as PromptCancelled


@dataclass(frozen=True, slots=True)
class Submit[T]:
    value: T


class Continue:
    pass


class Element[T](Protocol):
    layout: Layout

    def handle(self, action: str) -> Continue | Submit[T]: ...
