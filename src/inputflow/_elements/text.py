import re
from collections.abc import Callable

from prompt_toolkit.buffer import Buffer
from prompt_toolkit.document import Document
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.key_binding.key_processor import KeyPressEvent
from prompt_toolkit.keys import Keys
from prompt_toolkit.layout import HSplit, Layout, Window
from prompt_toolkit.layout.controls import BufferControl, FormattedTextControl

from .._presentation.layout import plain
from .._prompt import Continue, Submit


class Text:
    def __init__(self, message: str, default: str, validate: Callable[[str], str | None] | None, hint: str) -> None:
        self.error = ""
        self.validate = validate
        self.buffer = Buffer(
            document=Document(default, cursor_position=len(default)),
            on_text_changed=self._edited,
        )
        control = BufferControl(buffer=self.buffer)
        self.layout = Layout(
            HSplit([
                Window(FormattedTextControl([("class:message", plain(message))]), height=1),
                Window(control, style="class:input", height=1, wrap_lines=False),
                Window(
                    FormattedTextControl(lambda: [("class:error", self.error)]), height=lambda: int(bool(self.error))
                ),
                Window(FormattedTextControl([("class:hint", hint)]), height=1),
            ]),
            focused_element=control,
        )

    def _edited(self, buffer: Buffer) -> None:
        self.error = ""
        clean = re.sub(r"\r\n|[\r\n]", " ", buffer.text)
        if clean != buffer.text:
            cursor = len(re.sub(r"\r\n|[\r\n]", " ", buffer.text[: buffer.cursor_position]))
            buffer.set_document(Document(clean, cursor_position=cursor))

    def add_editing_bindings(self, bindings: KeyBindings) -> None:
        @bindings.add(Keys.BracketedPaste, eager=True)
        def paste(event: KeyPressEvent) -> None:
            self.buffer.insert_text(re.sub(r"\r\n|[\r\n]", " ", event.data))

        # Displace the backend's Enter and Ctrl+J handlers. A resolved action
        # registered after these bindings can still explicitly use Enter.
        @bindings.add("enter", eager=True)
        @bindings.add("c-j", eager=True)
        def ignore_enter(event: KeyPressEvent) -> None:
            pass

    def handle(self, action: str) -> Continue | Submit[str]:
        value = self.buffer.text
        error = self.validate(value) if self.validate is not None else None
        if error is None:
            return Submit(value)
        self.error = plain(error)
        return Continue()
