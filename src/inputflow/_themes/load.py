import json
from importlib.resources import files
from os import PathLike
from pathlib import Path

from .model import Theme, parse

_PRESETS = {"nord", "dracula", "rose-pine", "catppuccin-mocha"}


def _decode(data: bytes, source: str, *, bundled: bool = False) -> Theme:
    def object_fields(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"{source}: duplicate key {key!r}")
            result[key] = value
        return result

    try:
        mapping = json.loads(data.decode("utf-8"), object_pairs_hook=object_fields)
    except UnicodeDecodeError as error:
        raise ValueError(f"{source}: expected UTF-8") from error
    except json.JSONDecodeError as error:
        raise ValueError(f"{source}: line {error.lineno}, column {error.colno}: {error.msg}") from error
    if not isinstance(mapping, dict):
        raise ValueError(f"{source}: expected a JSON object")
    return parse(mapping, source, bundled=bundled)


def load_json(path: str | PathLike[str]) -> Theme:
    source = Path(path)
    return _decode(source.read_bytes(), str(source))


def load_preset(name: str, *, source: str = "theme") -> Theme:
    if name not in _PRESETS:
        raise ValueError(f"{source}: unknown preset {name!r}")
    try:
        contents = files(__package__).joinpath("presets", f"{name}.json").read_bytes()
    except FileNotFoundError as error:
        raise RuntimeError(f"Missing bundled theme preset {name!r}") from error
    return _decode(contents, name, bundled=True)
