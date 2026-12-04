from collections.abc import Mapping

from prompt_toolkit.styles import Style

_ROLES = {"message", "input", "option", "focus", "selected", "hint", "error"}
_BASE_STYLE = {"focus": "bold ansicyan", "selected": "ansigreen", "error": "ansired"}


def resolve_style(session_style: Mapping[str, str], style: Mapping[str, str] | None) -> Style:
    styles = _BASE_STYLE | dict(session_style) | dict(style or {})
    for role in styles.keys() - _ROLES:
        raise ValueError(f"Unsupported style role: {role!r}")
    return Style.from_dict(
        {
            "message": "bold",
            "suggestion": "dim",
            "description": "dim",
            "count": "dim",
            "hint": "dim",
            "unchecked": "dim",
        }
        | styles
    )
