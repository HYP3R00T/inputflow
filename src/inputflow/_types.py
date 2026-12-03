from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Choice[T]:
    """A displayed label and the value returned when it is chosen."""

    label: str
    value: T


class PromptCancelled(Exception):  # noqa: N818 - public cancellation API
    """The user cancelled the active prompt."""
