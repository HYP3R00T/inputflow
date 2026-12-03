import re
from collections.abc import Mapping

TEXT_KEYS = {"submit": "enter", "cancel": "escape"}
PICKER_KEYS = TEXT_KEYS | {"move_up": "up", "move_down": "down"}
MULTI_KEYS = PICKER_KEYS | {"toggle_selection": "space"}
_KEY_NAMES = {"enter", "escape", "up", "down", "left", "right", "space", "tab", "backtab"}
_TEXT_KEYS = {"enter", "escape", "tab", "backtab"}
_LABELS = {
    "submit": "submit",
    "cancel": "cancel",
    "move_up": "up",
    "move_down": "down",
    "toggle_selection": "toggle",
}
_ALIASES = {"esc": "escape", "return": "enter", " ": "space", "c-m": "enter", "c-i": "tab"}


def resolve_keys(
    defaults: dict[str, str],
    session_keys: Mapping[str, str],
    keys: Mapping[str, str] | None,
    *,
    text: bool = False,
) -> tuple[dict[str, str], str]:
    local_keys = dict(keys or {})
    for action in session_keys.keys() - MULTI_KEYS.keys() | (local_keys.keys() - defaults.keys()):
        raise ValueError(f"Unsupported prompt action: {action!r}")
    resolved = defaults | {name: key for name, key in session_keys.items() if name in defaults} | local_keys
    used: dict[str, str] = {}
    for action, key in resolved.items():
        key = _ALIASES.get(key, key)
        supported = key in (_TEXT_KEYS if text else _KEY_NAMES)
        if not supported and (text or re.fullmatch(r"[a-zA-Z0-9]", key) is None):
            raise ValueError(f"Unsupported key {key!r} for {action!r}")
        if key in used:
            raise ValueError(f"Key {key!r} conflicts between {used[key]!r} and {action!r}")
        used[key] = action
        resolved[action] = key
    hint = "  ".join(f"{key}: {_LABELS[action]}" for action, key in resolved.items())
    return resolved, hint
