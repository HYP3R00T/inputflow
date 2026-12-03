import unittest
from io import StringIO
from threading import Timer
from unittest.mock import patch

from prompt_toolkit.application import Application
from prompt_toolkit.input import create_pipe_input
from prompt_toolkit.output import DummyOutput

from inputflow import Choice, PromptCancelled, Session
from inputflow._terminal.runner import run


class RecordingOutput(DummyOutput):
    def __init__(self):
        self.writes = []
        self.row = 1
        self.column = 0
        self.cells = {(0, column): char for column, char in enumerate("earlier output")}

    def cursor_up(self, amount):
        self.row -= amount

    def cursor_down(self, amount):
        self.row += amount

    def cursor_forward(self, amount):
        self.column += amount

    def cursor_backward(self, amount):
        self.column -= amount

    def erase_end_of_line(self):
        self.cells = {
            position: char
            for position, char in self.cells.items()
            if position[0] != self.row or position[1] < self.column
        }

    def erase_down(self):
        self.cells = {position: char for position, char in self.cells.items() if position < (self.row, self.column)}

    def write(self, data):
        self.writes.append(data)
        for char in data:
            if char == "\r":
                self.column = 0
            elif char == "\n":
                self.row += 1
            else:
                self.cells[self.row, self.column] = char
                self.column += 1


class SessionTests(unittest.TestCase):
    def drive(self, prompt, data):
        output = RecordingOutput()
        chunks = iter(data if isinstance(data, tuple) else (data,))
        with create_pipe_input() as pipe:
            original = Application.run

            def start(app, **kwargs):
                def ready(_):
                    for chunk in chunks:
                        if chunk is None:
                            pipe.close()
                        else:
                            pipe.send_bytes(chunk)
                        return
                    app.after_render -= ready

                def watchdog():
                    app.loop.call_soon_threadsafe(lambda: app.exit(exception=TimeoutError("Prompt did not finish")))

                timer = Timer(2, watchdog)
                app.after_render += ready

                def begin():
                    timer.start()

                try:
                    return original(app, pre_run=begin, **kwargs)
                finally:
                    timer.cancel()

            with (
                patch.object(Application, "run", start),
                patch(
                    "inputflow._session.run",
                    side_effect=lambda *args, **kwargs: run(*args, **kwargs, input=pipe, output=output),
                ),
            ):
                try:
                    result = prompt()
                finally:
                    self.assertEqual(output.cells, {(0, column): char for column, char in enumerate("earlier output")})
        return result, "".join(output.writes)

    def test_none_is_a_submitted_value(self):
        result, _ = self.drive(lambda: Session().choose("Pick", [Choice("Skip", None)]), b"\r")
        self.assertIsNone(result)

    def test_multiple_choice_remap_and_result_order(self):
        choices = [Choice("A", 1), Choice("B", 2), Choice("C", 3)]
        result, output = self.drive(
            lambda: Session().choose_many("Pick", choices, selected=[2], keys={"toggle_selection": "s"}),
            b" \x1b[B\x1b[B s\x1b[A\x1b[As\r",
        )
        self.assertEqual(result, [1, 2, 3])
        self.assertIn("s: toggle", output)

    def test_remapped_text_submit_and_paste(self):
        result, _ = self.drive(
            lambda: Session().text("Name", keys={"submit": "tab"}),
            b"A\r\x1b[200~B\r\nC\x1b[201~\t",
        )
        self.assertEqual(result, "AB C")

    def test_validation_retry_and_control_escaping(self):
        result, output = self.drive(
            lambda: Session().text("Name\x1b", validate=lambda value: None if value else "Required"),
            (b"\r", b"demo\r"),
        )
        self.assertEqual(result, "demo")
        self.assertIn("Required", output)
        self.assertIn(r"Name\x1b", output)

    def test_exits_allow_reuse(self):
        session = Session()
        for data, exception in ((b"\x1b", PromptCancelled), (b"\x03", KeyboardInterrupt), (None, EOFError)):
            with self.subTest(exception=exception), self.assertRaises(exception):
                self.drive(lambda: session.text("Name"), data)
        result, _ = self.drive(lambda: session.text("Name"), b"ok\r")
        self.assertEqual(result, "ok")

    def test_nested_prompt_rejected_and_error_propagates(self):
        session = Session()

        def validate(_):
            Session().choose("Nested", [Choice("A", 1)])

        with self.assertRaisesRegex(RuntimeError, "already active"):
            self.drive(lambda: session.text("Name", validate=validate), b"\r")

    def test_settings_snapshot_precedence_and_conflict(self):
        settings = {"toggle_selection": "x"}
        session = Session(keys=settings)
        settings["toggle_selection"] = "z"
        choices = [Choice("A", 1)]
        result, _ = self.drive(lambda: session.choose_many("Pick", choices, keys={"toggle_selection": "s"}), b"s\r")
        self.assertEqual(result, [1])
        result, _ = self.drive(lambda: session.choose_many("Pick", choices), b"x\r")
        self.assertEqual(result, [1])
        with self.assertRaisesRegex(ValueError, "submit.*toggle_selection"):
            session.choose_many("Pick", choices, keys={"toggle_selection": "enter"})

    def test_redirected_streams_rejected(self):
        for stream in ("stdin", "stdout"):
            with (
                self.subTest(stream=stream),
                patch(f"sys.{stream}", StringIO()),
                self.assertRaisesRegex(RuntimeError, "interactive terminal"),
            ):
                Session().text("Name")

    def test_validator_exception_releases_terminal(self):
        session = Session()

        def fail(_):
            raise LookupError("validator failed")

        with self.assertRaisesRegex(LookupError, "validator failed"):
            self.drive(lambda: session.text("Name", validate=fail), b"\r")
        result, _ = self.drive(lambda: session.text("Name"), b"ok\r")
        self.assertEqual(result, "ok")
