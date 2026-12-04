from collections.abc import Callable, Mapping, Sequence

from prompt_toolkit.styles import Style

from ._elements.pickers import Picker, preselect
from ._elements.text import Text
from ._terminal.keys import MULTI_KEYS, PICKER_KEYS, TEXT_KEYS, resolve_keys
from ._terminal.runner import run
from ._themes import Theme, resolve_style, session_theme
from ._types import Choice


class Session:
    """Shared settings for synchronous, inline terminal prompts."""

    def __init__(
        self,
        *,
        theme: str | Theme | None = None,
        keys: Mapping[str, str] | None = None,
        style: Mapping[str, str] | None = None,
    ) -> None:
        self._theme = session_theme(theme)
        self._keys = dict(keys or {})
        self._style = dict(style or {})

    def _settings(
        self,
        defaults: dict[str, str],
        keys: Mapping[str, str] | None,
        style: Mapping[str, str] | None,
        *,
        text: bool = False,
    ) -> tuple[dict[str, str], Style]:
        bindings = resolve_keys(defaults, self._keys, keys, text=text)
        return bindings, resolve_style(self._theme, self._style, style)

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
        bindings, theme = self._settings(PICKER_KEYS, keys, style)
        return run(
            Picker(
                message, options, None, lambda focus, _: options[focus].value, bindings, markers=self._theme._markers
            ),
            bindings,
            theme,
        )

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
        bindings, theme = self._settings(MULTI_KEYS, keys, style)
        return run(
            Picker(
                message,
                options,
                checked,
                lambda _, rows: [options[index].value for index in sorted(rows)],
                bindings,
                markers=self._theme._markers,
            ),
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
        bindings, theme = self._settings(TEXT_KEYS, keys, style, text=True)
        element = Text(message, default, validate, bindings, markers=self._theme._markers)
        return run(element, bindings, theme, edit_bindings=element.add_editing_bindings)
