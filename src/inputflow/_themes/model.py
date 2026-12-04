import re
from collections.abc import Mapping
from dataclasses import dataclass, replace
from os import PathLike
from types import MappingProxyType

from .._presentation.markers import UNICODE, Markers, validate_marker

_DEFAULTS: dict[str, dict[str, str | bool]] = {
    "message": {"bold": True},
    "input": {},
    "option": {},
    "focus": {"fg": "ansicyan", "bold": True},
    "selected": {"fg": "ansigreen"},
    "hint": {"dim": True},
    "key": {},
    "error": {"fg": "ansired"},
}
_MARKER_KEYS = {"focus", "checked", "unchecked", "input"}


@dataclass(frozen=True, slots=True, init=False)
class Theme:
    """An immutable prompt theme. Load one with a class method."""

    _styles: Mapping[str, Mapping[str, str | bool]]
    _markers: Markers

    def __init__(self) -> None:
        raise TypeError("Use Theme.from_json() or Theme.from_mapping()")

    @classmethod
    def from_json(cls, path: str | PathLike[str]) -> Theme:
        """Load a UTF-8 JSON theme file."""
        from .load import load_json

        return load_json(path)

    @classmethod
    def from_mapping(cls, mapping: Mapping[str, object]) -> Theme:
        """Validate and snapshot a decoded theme mapping."""
        return parse(mapping, "theme mapping")


def _theme(styles: Mapping[str, Mapping[str, str | bool]], markers: Markers) -> Theme:
    theme = object.__new__(Theme)
    object.__setattr__(
        theme, "_styles", MappingProxyType({role: MappingProxyType(dict(fields)) for role, fields in styles.items()})
    )
    object.__setattr__(theme, "_markers", markers)
    return theme


DEFAULT = _theme(_DEFAULTS, UNICODE)


def _fields(value: object, allowed: set[str], path: str) -> Mapping[str, object]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{path} must be a mapping")
    for key in value:
        if not isinstance(key, str) or key not in allowed:
            raise ValueError(f"{path}: unknown field {key!r}")
    return value


def parse(mapping: Mapping[str, object], source: str, *, bundled: bool = False) -> Theme:
    from .load import load_preset

    if not isinstance(mapping, Mapping):
        raise TypeError(f"{source} must be a mapping")
    root = _fields(mapping, {"version", "styles", "markers"} | (set() if bundled else {"extends"}), source)
    version = root.get("version")
    if type(version) is not int or version != 1:
        raise ValueError(f"{source}: version must be the integer 1")
    base = DEFAULT
    if "extends" in root:
        parent = root["extends"]
        if not isinstance(parent, str):
            raise ValueError(f"{source}: extends must be a preset ID")
        base = load_preset(parent, source=f"{source}: extends")
    styles = {role: dict(fields) for role, fields in base._styles.items()}
    for role, fields in _fields(root.get("styles", {}), set(_DEFAULTS), f"{source}: styles").items():
        path = f"{source}: styles.{role}"
        for key, value in _fields(fields, {"fg", "bold", "dim"}, path).items():
            if key == "fg":
                if not isinstance(value, str) or (value != "default" and not re.fullmatch(r"#[0-9a-fA-F]{6}", value)):
                    raise ValueError(f"{path}.fg must be #RRGGBB or default")
            elif not isinstance(value, bool):
                raise ValueError(f"{path}.{key} must be a boolean")
            styles[role][key] = value
    markers: dict[str, str] = {}
    for key, value in _fields(root.get("markers", {}), _MARKER_KEYS, f"{source}: markers").items():
        if not isinstance(value, str):
            raise ValueError(f"{source}: markers.{key} must be a string")
        try:
            validate_marker(value)
        except ValueError as error:
            raise ValueError(f"{source}: markers.{key}: {error}") from error
        markers[key] = value
    try:
        resolved = replace(base._markers, **markers)
    except ValueError as error:
        raise ValueError(f"{source}: markers: {error}") from error
    return _theme(styles, resolved)
