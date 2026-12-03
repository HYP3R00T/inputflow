import sys
from collections.abc import Callable, Mapping
from threading import Lock

from prompt_toolkit.application import Application
from prompt_toolkit.input import Input
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.key_binding.key_processor import KeyPressEvent
from prompt_toolkit.output import Output
from prompt_toolkit.styles import Style

from .._prompt import Element, Submit
from .._types import PromptCancelled

_TERMINAL = Lock()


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


def run[T](
    element: Element[T],
    keys: Mapping[str, str],
    style: Style,
    *,
    edit_bindings: Callable[[KeyBindings], None] | None = None,
    input: Input | None = None,
    output: Output | None = None,
) -> T:
    if (input is None or output is None) and not _interactive():
        raise RuntimeError("InputFlow requires interactive terminal input and output")
    if not _TERMINAL.acquire(blocking=False):
        raise RuntimeError("Another InputFlow prompt is already active")
    try:
        bindings = KeyBindings()
        if edit_bindings is not None:
            edit_bindings(bindings)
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
