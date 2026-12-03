import re
import sys
from collections.abc import Callable, Mapping, Sequence
from threading import Lock

from prompt_toolkit.application import Application
from prompt_toolkit.input import Input
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.key_binding.key_processor import KeyPressEvent
from prompt_toolkit.output import Output
from prompt_toolkit.styles import Style

from ._pickers import Picker, preselect
from ._prompt import Choice, Element, PromptCancelled, Submit
from ._text import Text

_TERMINAL = Lock()
_BASE_KEYS = {"submit": "enter", "cancel": "escape"}
_PICKER_KEYS = _BASE_KEYS | {"move_up": "up", "move_down": "down"}
_MULTI_KEYS = _PICKER_KEYS | {"toggle_selection": "space"}
_KEY_NAMES = {"enter", "escape", "up", "down", "left", "right", "space", "tab", "backtab"}
_TEXT_KEYS = {"enter", "escape", "tab", "backtab"}
_ROLES = {"message", "input", "option", "focus", "selected", "hint", "error"}
_BASE_STYLE = {"focus": "bold", "selected": "bold", "error": "ansired"}
_LABELS = {
    "submit": "submit",
    "cancel": "cancel",
    "move_up": "up",
    "move_down": "down",
    "toggle_selection": "toggle",
}
_ALIASES = {"esc": "escape", "return": "enter", " ": "space", "c-m": "enter", "c-i": "tab"}


def _interactive() -> bool:
    try:
        return all(stream is not None and not stream.closed and stream.isatty() for stream in (sys.stdin, sys.stdout))
    except OSError, ValueError:
        return False


def _bind[T](bindings: KeyBindings, key: str, action: str, element: Element[T]) -> None:
    @bindings.add(key, eager=True)
    def dispatch(event: KeyPressEvent) -> None:
        try:
            if action == "cancel":
                raise PromptCancelled()
            if action == "interrupt":
                raise KeyboardInterrupt()
            outcome = element.handle(action)
            if isinstance(outcome, Submit):
                event.app.exit(result=outcome.value)
        except BaseException as error:
            event.app.exit(exception=error)


def _run[T](
    element: Element[T],
    keys: Mapping[str, str],
    style: Style,
    *,
    input: Input | None = None,
    output: Output | None = None,
) -> T:
    if (input is None or output is None) and not _interactive():
        raise RuntimeError("InputFlow requires interactive terminal input and output")
    if not _TERMINAL.acquire(blocking=False):
        raise RuntimeError("Another InputFlow prompt is already active")
    try:
        bindings = KeyBindings()
        if isinstance(element, Text):
            element.add_editing_bindings(bindings)
        for action, key in keys.items():
            _bind(bindings, key, action, element)
        _bind(bindings, "c-c", "interrupt", element)
        _bind(bindings, "<sigint>", "interrupt", element)
        app: Application[T] = Application(
            layout=element.layout,
            key_bindings=bindings,
            style=style,
            full_screen=False,
            erase_when_done=True,
            input=input,
            output=output,
        )
        return app.run(set_exception_handler=False)
    finally:
        _TERMINAL.release()


class Session:
    """Shared settings for synchronous, inline terminal prompts."""

    def __init__(
        self,
        *,
        keys: Mapping[str, str] | None = None,
        style: Mapping[str, str] | None = None,
    ) -> None:
        self._keys = dict(keys or {})
        self._style = dict(style or {})

    def _settings(
        self,
        defaults: dict[str, str],
        keys: Mapping[str, str] | None,
        style: Mapping[str, str] | None,
        *,
        text: bool = False,
    ) -> tuple[dict[str, str], Style, str]:
        local_keys = dict(keys or {})
        for action in self._keys.keys() - _MULTI_KEYS.keys() | (local_keys.keys() - defaults.keys()):
            raise ValueError(f"Unsupported prompt action: {action!r}")
        resolved = defaults | {name: key for name, key in self._keys.items() if name in defaults} | local_keys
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
        styles = _BASE_STYLE | self._style | dict(style or {})
        for role in styles.keys() - _ROLES:
            raise ValueError(f"Unsupported style role: {role!r}")
        hint = "  ".join(f"{key}: {_LABELS[action]}" for action, key in resolved.items())
        return resolved, Style.from_dict(styles), hint

    def choose[T](
        self,
        message: str,
        choices: Sequence[Choice[T]],
        *,
        keys: Mapping[str, str] | None = None,
        style: Mapping[str, str] | None = None,
    ) -> T:
        options = tuple(choices)
        if not options:
            raise ValueError("A picker requires at least one choice")
        bindings, theme, hint = self._settings(_PICKER_KEYS, keys, style)
        return _run(Picker(message, options, None, lambda focus, _: options[focus].value, hint), bindings, theme)

    def choose_many[T](
        self,
        message: str,
        choices: Sequence[Choice[T]],
        *,
        selected: Sequence[T] = (),
        keys: Mapping[str, str] | None = None,
        style: Mapping[str, str] | None = None,
    ) -> list[T]:
        options = tuple(choices)
        if not options:
            raise ValueError("A picker requires at least one choice")
        checked = preselect(options, selected)
        bindings, theme, hint = self._settings(_MULTI_KEYS, keys, style)
        return _run(
            Picker(message, options, checked, lambda _, rows: [options[index].value for index in sorted(rows)], hint),
            bindings,
            theme,
        )

    def text(
        self,
        message: str,
        *,
        default: str = "",
        validate: Callable[[str], str | None] | None = None,
        keys: Mapping[str, str] | None = None,
        style: Mapping[str, str] | None = None,
    ) -> str:
        if "\n" in default or "\r" in default:
            raise ValueError("A single-line default cannot contain line breaks")
        bindings, theme, hint = self._settings(_BASE_KEYS, keys, style, text=True)
        return _run(Text(message, default, validate, hint), bindings, theme)
