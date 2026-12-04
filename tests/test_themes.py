import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from inputflow import Session, Theme
from inputflow._themes.resolve import resolve_style


class ThemeTests(unittest.TestCase):
    def test_resource_inheritance_and_snapshot(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            presets = root / "presets"
            presets.mkdir()
            (presets / "nord.json").write_text(
                json.dumps({"version": 1, "styles": {"focus": {"fg": "#4A8094"}}}), encoding="utf-8"
            )
            data = {"version": 1, "extends": "nord", "styles": {"focus": {"bold": False}}}
            with patch("inputflow._themes.load.files", return_value=root):
                theme = Theme.from_mapping(data)
                self.assertIsInstance(Session(theme="nord"), Session)
            data["styles"]["focus"]["bold"] = True
            self.assertEqual(theme._styles["focus"], {"fg": "#4A8094", "bold": False})

    def test_legacy_spans_and_explicit_reset(self):
        theme = Theme.from_mapping({
            "version": 1,
            "styles": {"focus": {"fg": "default", "bold": False}, "key": {"bold": True}, "option": {"fg": "#123456"}},
        })
        theme_only = resolve_style(theme, {}, None)
        attrs = theme_only.get_attrs_for_style_str
        self.assertEqual(attrs("class:focus").color, "")
        self.assertEqual(attrs("class:focused-label").color, "123456")
        self.assertTrue(attrs("class:key").bold)
        legacy = resolve_style(theme, {"focus": "ansired", "hint": "underline"}, {"focus": ""})
        attrs = legacy.get_attrs_for_style_str
        self.assertEqual(attrs("class:focused-label").color, "")
        self.assertEqual(attrs("class:option").color, "123456")
        self.assertTrue(attrs("class:key").underline)
        self.assertTrue(attrs("class:count").dim)
        with self.assertRaisesRegex(ValueError, "Unsupported style role"):
            resolve_style(theme, {"key": "bold"}, None)

    def test_file_errors(self):
        cases = [
            (b"\xff", "UTF-8"),
            (b'{"version":', "line 1, column"),
            (b'{"version":1,"version":1}', "duplicate key 'version'"),
            (b'{"version":true}', "version"),
            (b'{"version":1.0}', "version"),
            (b'{"version":1,"styles":{"focus":{"fg":"red"}}}', r"styles\.focus\.fg"),
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test-theme.json"
            with self.assertRaises(FileNotFoundError):
                Theme.from_json(path)
            for data, message in cases:
                with self.subTest(data=data), self.assertRaisesRegex(ValueError, f"test-theme.json: .*{message}"):
                    path.write_bytes(data)
                    Theme.from_json(path)
            with patch("pathlib.Path.read_bytes", side_effect=PermissionError), self.assertRaises(PermissionError):
                Theme.from_json(path)

    def test_invalid_theme_fails_before_terminal(self):
        with patch("inputflow._session.run") as run:
            with self.assertRaises(TypeError):
                Session(theme=42)  # ty: ignore[invalid-argument-type]
            with self.assertRaises(TypeError):
                Theme.from_mapping(None)  # ty: ignore[invalid-argument-type]
            with self.assertRaisesRegex(ValueError, "unknown preset"):
                Session(theme="/tmp/theme.json")
            run.assert_not_called()
        with (
            tempfile.TemporaryDirectory() as directory,
            patch("inputflow._themes.load.files", return_value=Path(directory)),
            self.assertRaisesRegex(RuntimeError, "nord"),
        ):
            Session(theme="nord")

    def test_unicode_slots_and_collisions(self):
        for value in ("x\u200b", "x\u202e", "\u034f", "x\u200d", " [x] ", "[ ]", "›"):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "theme mapping: markers"):
                Theme.from_mapping({"version": 1, "markers": {"checked": value}})
        for slot in ("error", "suggestion"):
            with self.subTest(slot=slot), self.assertRaisesRegex(ValueError, "unknown field"):
                Theme.from_mapping({"version": 1, "markers": {slot: "!"}})
        for glyph in ("e\u0301", "👩‍💻", "⚙️", "\ue0b0"):
            with self.subTest(glyph=glyph):
                self.assertEqual(Theme.from_mapping({"version": 1, "markers": {"focus": glyph}})._markers.focus, glyph)
