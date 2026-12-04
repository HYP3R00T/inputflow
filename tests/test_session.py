import unittest
from io import StringIO
from threading import Timer
from unittest.mock import patch

from prompt_toolkit.application import Application
from prompt_toolkit.data_structures import Size
from prompt_toolkit.input import create_pipe_input
from prompt_toolkit.output import DummyOutput

from inputflow import Choice, PromptCancelled, Session, Theme
from inputflow._elements.text import Text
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


class SizedOutput(DummyOutput):
    def __init__(self, size: Size) -> None:
        self.size = size

    def get_size(self) -> Size:
        return self.size


class SessionTests(unittest.TestCase):
    def drive(self, prompt, data, *, size=None, frames=None):
        sized = SizedOutput(size or Size(10, 60))
        output = RecordingOutput() if frames is None else sized
        chunks = iter(data if isinstance(data, tuple) else (data,))
        with create_pipe_input() as pipe:
            original = Application.run

            def start(app, **kwargs):
                def ready(_):
                    if frames is not None and (screen := app.renderer.last_rendered_screen) is not None:
                        cells = tuple(
                            tuple(
                                (screen.data_buffer[y][x].char, screen.data_buffer[y][x].style)
                                for x in range(sized.size.columns)
                            )
                            for y in range(sized.size.rows)
                        )
                        caret = screen.get_cursor_position(app.layout.current_window)
                        frames.append((cells, caret))
                    for chunk in chunks:
                        if chunk is None:
                            pipe.close()
                        elif isinstance(chunk, Size):

                            def resize(new_size=chunk):
                                sized.size = new_size
                                app.invalidate()

                            app.loop.call_soon(resize)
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
                    if isinstance(output, RecordingOutput):
                        self.assertEqual(
                            output.cells, {(0, column): char for column, char in enumerate("earlier output")}
                        )
        return result, "".join(output.writes) if isinstance(output, RecordingOutput) else ""

    @staticmethod
    def lines(frame):
        return ["".join(char for char, _ in row).rstrip() for row in frame[0]]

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
        self.assertIn("s Toggle", output)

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

    def test_shared_text_frame_and_monochrome_suggestion(self):
        frames = []
        with (
            patch.dict("os.environ", {"NO_COLOR": "1"}),
            patch(
                "inputflow._session.Text",
                side_effect=lambda *args, **kwargs: Text(
                    *args, suggestion="my-project", description="Used as the project directory.", **kwargs
                ),
            ),
        ):
            result, _ = self.drive(
                lambda: Session().text("Project name"),
                (b"field-notes", b"\x15", b"\r"),
                frames=frames,
            )
        self.assertEqual(result, "")
        self.assertEqual(
            self.lines(frames[0])[:4],
            ["Project name", "Used as the project directory.", "› Example: my-project", "Enter Submit   Esc Cancel"],
        )
        self.assertEqual(self.lines(frames[1])[2], "› field-notes")
        self.assertIn("class:input", frames[1][0][2][2][1])
        self.assertEqual(self.lines(frames[2])[2], "› Example: my-project")

    def test_compact_validation_positions_and_caret(self):
        frames = []

        def validate(value):
            return None if value == "field-notes" else "Use hyphens instead of spaces."

        # Replace the space from the end of the draft, then submit.
        correction = b"\x1b[D" * 5 + b"\x7f-"
        result, _ = self.drive(
            lambda: Session().text("Project name", validate=validate),
            (b"field notes", b"\r", correction, b"\r"),
            size=Size(6, 28),
            frames=frames,
        )
        self.assertEqual(result, "field-notes")
        self.assertEqual(
            self.lines(frames[2])[:5],
            ["Project name", "› field notes", "Use hyphens instead of", "spaces.", "Enter Submit   Esc Cancel"],
        )
        self.assertEqual(frames[1][1], frames[2][1])
        self.assertEqual(self.lines(frames[3])[2], "Enter Submit   Esc Cancel")

    def test_compact_single_choice_with_remapped_navigation(self):
        choices = [Choice("Development", "dev"), Choice("Preview environment", "preview"), Choice("Production", "prod")]
        frames = []
        result, _ = self.drive(
            lambda: Session().choose("Deployment target", choices, keys={"move_up": "k"}),
            (b"\x1b[B", b"\r"),
            size=Size(6, 28),
            frames=frames,
        )
        self.assertEqual(result, "preview")
        self.assertEqual(
            self.lines(frames[1]),
            [
                "Deployment target",
                "  Development",
                "› Preview environment",
                "  Production",
                "Enter Select",
                "k Up   ↓ Down   Esc Cancel",
            ],
        )

    def test_multiple_choice_resize_preserves_focus_and_values(self):
        choices = [Choice(f"Option {index}", index) for index in range(1, 21)]
        choices[11] = Choice("Option 12 needs an extra line", 12)
        frames = []
        result, _ = self.drive(
            lambda: Session().choose_many("Enable features", choices, selected=[2, 14]),
            (b"\x1b[B" * 11, Size(6, 28), Size(1, 20), Size(24, 80), b"\r"),
            frames=frames,
            size=Size(24, 80),
        )
        self.assertEqual(result, [2, 14])
        self.assertEqual(
            self.lines(frames[2]),
            [
                "Enable features",
                "  [ ] Option 11",
                "› [ ] Option 12 needs an",
                "      extra line",
                "2 selected",
                "Space Toggle   Enter Confirm",
            ],
        )

        self.assertEqual(self.lines(frames[3]), ["› [ ] Option 12…"])
        self.assertIn("  › [ ] Option 12 needs an extra line", self.lines(frames[4]))

    def test_picker_frames_match_design_at_both_widths(self):
        session = Session()
        choices = [Choice(name, name) for name in ("Minimal", "Standard", "Full")]
        features = [
            Choice(name, name) for name in ("Usage metrics", "Scheduled backups", "Email notifications", "Audit log")
        ]
        for width in (80, 32):
            with self.subTest(width=width):
                size = Size(24, width)
                navigation = "↑↓ Move   Esc Cancel"
                single_help = (
                    ["  Enter Select   " + navigation] if width == 80 else ["  Enter Select", "  " + navigation]
                )
                multi_help = (
                    ["  Space Toggle   Enter Confirm   " + navigation]
                    if width == 80
                    else ["  Space Toggle   Enter Confirm", "  " + navigation]
                )
                frames = []
                result, _ = self.drive(
                    lambda: session.choose("Choose a project template", choices),
                    (b"\x1b[B", b"\r"),
                    size=size,
                    frames=frames,
                )
                self.assertEqual(result, "Standard")
                self.assertEqual(
                    self.lines(frames[1])[: 6 + len(single_help)],
                    ["Choose a project template", "", "    Minimal", "  › Standard", "    Full", "", *single_help],
                )
                frames.clear()
                result, _ = self.drive(
                    lambda: session.choose_many("Enable project features", features),
                    (b"\x1b[B", b" ", b"\x1b[B", b"\r"),
                    size=size,
                    frames=frames,
                )
                expected = [
                    "Enable project features",
                    "",
                    "    [ ] Usage metrics",
                    "  › [ ] Scheduled backups",
                    "    [ ] Email notifications",
                    "    [ ] Audit log",
                    "",
                    "  0 selected",
                    *multi_help,
                ]
                self.assertEqual(self.lines(frames[1])[: len(expected)], expected)
                expected[3] = "  › [x] Scheduled backups"
                expected[7] = "  1 selected"
                self.assertEqual(self.lines(frames[2])[: len(expected)], expected)
                self.assertIn("    [x] Scheduled backups", self.lines(frames[3]))
                self.assertEqual(result, ["Scheduled backups"])

    def test_custom_input_marker_validation_and_resize(self):
        theme = Theme.from_mapping({"version": 1, "markers": {"input": "界"}})
        frames = []
        result, _ = self.drive(
            lambda: Session(theme=theme).text("Name", validate=lambda value: None if value == "ab" else "Try again"),
            (b"a", b"\r", Size(6, 3), b"b", b"\r"),
            size=Size(24, 80),
            frames=frames,
        )
        self.assertEqual(result, "ab")
        self.assertEqual(self.lines(frames[1])[1], "界 a")
        self.assertEqual(self.lines(frames[2])[2], "Try again")
        self.assertEqual(frames[1][1], frames[2][1])
        self.assertTrue(self.lines(frames[3])[1].startswith("›"))
        self.assertNotIn("Try again", self.lines(frames[4]))

    def test_legacy_background_stays_on_input_cells(self):
        frames = []
        result, _ = self.drive(
            lambda: Session().text("Project name", default="abc", style={"input": "bg:#123456"}),
            (b"x" * 32, b"\r"),
            size=Size(6, 28),
            frames=frames,
        )
        self.assertEqual(result, "abc" + "x" * 32)
        first_row = frames[0][0][1]
        self.assertTrue(all("class:input" in style for _, style in first_row[2:5]))
        self.assertTrue(all("class:input" not in style for _, style in first_row[5:]))
        self.assertLess(frames[1][1].x, 28)
        self.assertNotIn("abc", self.lines(frames[1])[1])

    def test_new_text_slots_escape_controls(self):
        frames = []
        with patch(
            "inputflow._session.Text",
            side_effect=lambda *args, **kwargs: Text(
                *args, suggestion="path\x1b\nend", description="description\x1b\nend", **kwargs
            ),
        ):
            self.drive(lambda: Session().text("Name"), b"\r", frames=frames)
        self.assertEqual(self.lines(frames[0])[1:3], [r"description\x1b\nend", r"› Example: path\x1b\nend"])

    def test_one_column_text_reserves_cell_for_editor(self):
        frames = []
        result, _ = self.drive(lambda: Session().text("Name"), b"a\r", size=Size(1, 1), frames=frames)
        self.assertEqual(self.lines(frames[0]), [""])
        self.assertEqual(result, "a")

    def test_compact_multiple_choice_keeps_focus_and_checkmarks_separate(self):
        choices = [
            Choice("Metrics", "metrics"),
            Choice("Background backups", "backups"),
            Choice("Alerts", "alerts"),
            Choice("Audit log", "audit"),
            Choice("Configuration snapshots", "snapshots"),
        ]
        frames = []
        with patch.dict("os.environ", {"NO_COLOR": "1"}):
            result, _ = self.drive(
                lambda: Session().choose_many("Enable features", choices, selected=["metrics", "alerts"]),
                (b"\x1b[B", b" ", b"\r"),
                size=Size(6, 28),
                frames=frames,
            )
        self.assertEqual(result, ["metrics", "backups", "alerts"])
        self.assertEqual(
            self.lines(frames[1]),
            [
                "Enable features",
                "  [x] Metrics",
                "› [ ] Background backups",
                "  [x] Alerts",
                "2 selected",
                "Space Toggle   Enter Confirm",
            ],
        )
        self.assertEqual(
            self.lines(frames[2])[1:5],
            [
                "  [x] Metrics",
                "› [x] Background backups",
                "  [x] Alerts",
                "3 selected",
            ],
        )
