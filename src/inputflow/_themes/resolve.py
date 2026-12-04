from collections.abc import Mapping

from prompt_toolkit.styles import Style

from .load import load_preset
from .model import DEFAULT, Theme

_LEGACY_SPANS = {
    "message": ("message",),
    "input": ("input",),
    "option": ("option",),
    "focus": ("focus", "focused-label"),
    "selected": ("checked-marker",),
    "hint": ("hint", "key"),
    "error": ("error",),
}


def session_theme(theme: str | Theme | None) -> Theme:
    if theme is None:
        return DEFAULT
    if isinstance(theme, str):
        return load_preset(theme)
    if isinstance(theme, Theme):
        return theme
    raise TypeError("Session theme must be a preset ID, Theme, or None")


def resolve_style(theme: Theme, session: Mapping[str, str], local: Mapping[str, str] | None) -> Style:
    styles = {}
    for role, fields in theme._styles.items():
        parts = []
        fg = fields.get("fg", "default")
        if fg != "default":
            parts.append(str(fg))
        parts.extend(key for key in ("bold", "dim") if fields.get(key))
        styles[role] = " ".join(parts)
    # Prompt Toolkit reserves "selected" for reverse-video styling.
    styles["checked-marker"] = styles.pop("selected")
    styles["focused-label"] = styles["option"]
    for role in ("suggestion", "description", "count", "unchecked"):
        styles[role] = styles["hint"]
    for role, value in (dict(session) | dict(local or {})).items():
        if role not in _LEGACY_SPANS:
            raise ValueError(f"Unsupported style role: {role!r}")
        for span in _LEGACY_SPANS[role]:
            styles[span] = value
    return Style.from_dict(styles)
