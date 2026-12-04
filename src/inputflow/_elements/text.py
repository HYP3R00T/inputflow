import re
from collections.abc import Callable, Mapping

from prompt_toolkit.buffer import Buffer
from prompt_toolkit.document import Document
from prompt_toolkit.formatted_text import StyleAndTextTuples
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.key_binding.key_processor import KeyPressEvent
from prompt_toolkit.keys import Keys
from prompt_toolkit.layout import DynamicContainer, Layout, VSplit, Window
from prompt_toolkit.layout.controls import BufferControl, FormattedTextControl
from prompt_toolkit.layout.processors import Processor, Transformation, TransformationInput
from prompt_toolkit.utils import get_cwidth

from .._presentation.layout import Frame, clip, plain
from .._presentation.markers import UNICODE, Markers
from .._prompt import Continue, Submit


class _InputStyle(Processor):
    def __init__(self, suggestion: str) -> None:
        self.suggestion = plain(suggestion)

    def apply_transformation(self, transformation_input: TransformationInput) -> Transformation:
        ti = transformation_input
        if not ti.document.text and self.suggestion:
            return Transformation([("class:suggestion", clip(f"Example: {self.suggestion}", ti.width))])
        fragments: StyleAndTextTuples = []
        for fragment in ti.fragments:
            style = "class:input " + fragment[0]
            if len(fragment) == 3:
                fragments.append((style, fragment[1], fragment[2]))
            else:
                fragments.append((style, fragment[1]))
        return Transformation(fragments)


class Text:
    def __init__(
        self,
        message: str,
        default: str,
        validate: Callable[[str], str | None] | None,
        bindings: Mapping[str, str],
        *,
        suggestion: str = "",
        description: str = "",
        markers: Markers = UNICODE,
    ) -> None:
        self.error = ""
        self.validate = validate
        self.markers = markers
        self.buffer = Buffer(
            document=Document(default, cursor_position=len(default)),
            on_text_changed=self._edited,
        )
        control = BufferControl(buffer=self.buffer, input_processors=[_InputStyle(suggestion)])
        self.editor = Window(control, height=1, wrap_lines=False)
        frame = Frame(
            message,
            bindings,
            self._control,
            lambda _: (1, 1),
            description=description,
            error=lambda: self.error,
            ascii_only=markers.ascii,
        )
        self.layout = Layout(DynamicContainer(frame.container), focused_element=control)

    def _control(self, columns: int, rows: int) -> VSplit | Window:
        if columns == 1:
            return self.editor
        mark = self.markers.input
        if get_cwidth(mark) + 1 >= columns:
            mark = ">" if self.markers.ascii else "›"
        prefix = mark + " " if columns > 2 else mark
        return VSplit(
            [
                Window(
                    FormattedTextControl([("class:focus", mark), ("", prefix[len(mark) :])]), width=get_cwidth(prefix)
                ),
                self.editor,
            ],
            padding=0,
            height=1,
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
