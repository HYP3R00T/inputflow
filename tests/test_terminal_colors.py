import unittest
from io import StringIO
from unittest.mock import patch

from prompt_toolkit.data_structures import Size
from prompt_toolkit.output import ColorDepth
from prompt_toolkit.output.vt100 import Vt100_Output
from prompt_toolkit.styles import Style, default_ui_style, merge_styles

from inputflow import Theme
from inputflow._terminal.runner import color_depth
from inputflow._themes.resolve import resolve_style


def vt_output(sink: StringIO, depth: ColorDepth = ColorDepth.DEPTH_8_BIT) -> Vt100_Output:
    return Vt100_Output(sink, lambda: Size(6, 28), term="xterm", default_color_depth=depth)


class ColorDepthTests(unittest.TestCase):
    def test_precedence(self):
        for env, default, expected in (
            (
                {"NO_COLOR": "1", "PROMPT_TOOLKIT_COLOR_DEPTH": "DEPTH_24_BIT"},
                ColorDepth.DEPTH_8_BIT,
                ColorDepth.MONOCHROME,
            ),
            (
                {"COLORTERM": "truecolor", "PROMPT_TOOLKIT_COLOR_DEPTH": "DEPTH_4_BIT"},
                ColorDepth.DEPTH_8_BIT,
                ColorDepth.DEPTH_4_BIT,
            ),
            ({"COLORTERM": "truecolor"}, ColorDepth.DEPTH_8_BIT, ColorDepth.TRUE_COLOR),
            ({"COLORTERM": "24bit"}, ColorDepth.DEPTH_8_BIT, ColorDepth.TRUE_COLOR),
            ({}, ColorDepth.DEPTH_8_BIT, ColorDepth.DEPTH_8_BIT),
            ({"COLORTERM": "truecolor"}, ColorDepth.DEPTH_4_BIT, ColorDepth.DEPTH_4_BIT),
        ):
            with self.subTest(env=env, default=default), patch.dict("os.environ", env, clear=True):
                self.assertEqual(color_depth(vt_output(StringIO(), default)), expected)

    def test_encoder_and_background_reset(self):
        style = Style.from_dict({"badge": "#76ddc6 bg:#101820 bold"})
        attrs = style.get_attrs_for_style_str("class:badge")
        for depth, expected in (
            (ColorDepth.TRUE_COLOR, "\x1b[0;38;2;118;221;198;48;2;16;24;32;1m"),
            (ColorDepth.DEPTH_8_BIT, "\x1b[0;38;5;116;48;5;234;1m"),
            (ColorDepth.DEPTH_4_BIT, "\x1b[0;37;44;1m"),
            (ColorDepth.MONOCHROME, "\x1b[0;1m"),
        ):
            with self.subTest(depth=depth):
                sink = StringIO()
                output = vt_output(sink)
                output.set_attributes(attrs, depth)
                output.write("badge")
                output.reset_attributes()
                output.write("padding")
                output.flush()
                self.assertEqual(sink.getvalue(), expected + "badge\x1b[0mpadding")

    def test_theme_foreground_at_each_depth(self):
        theme = Theme.from_mapping({"version": 1, "styles": {"focus": {"fg": "#4A8094"}}})
        attrs = resolve_style(theme, {}, None).get_attrs_for_style_str("class:focus")
        for depth, prefix in (
            (ColorDepth.TRUE_COLOR, "\x1b[0;38;2;74;128;148;1m"),
            (ColorDepth.DEPTH_8_BIT, "\x1b[0;38;5;"),
            (ColorDepth.DEPTH_4_BIT, "\x1b[0;"),
            (ColorDepth.MONOCHROME, "\x1b[0;1m"),
        ):
            with self.subTest(depth=depth):
                sink = StringIO()
                output = vt_output(sink)
                output.set_attributes(attrs, depth)
                output.write("›")
                output.reset_attributes()
                output.write(" label")
                output.flush()
                self.assertTrue(sink.getvalue().startswith(prefix))
                self.assertNotIn(";48;", sink.getvalue())
                self.assertTrue(sink.getvalue().endswith("›\x1b[0m label"))

    def test_checked_marker_keeps_foreground_in_merged_terminal_style(self):
        for legacy, expected_foreground, expected_background in (
            ({}, "ansigreen", ""),
            ({"selected": "#4a8094 bg:#18181b"}, "4a8094", "18181b"),
        ):
            with self.subTest(legacy=legacy):
                style = resolve_style(Theme.from_mapping({"version": 1}), legacy, None)
                merged = merge_styles([default_ui_style(), style])
                attrs = merged.get_attrs_for_style_str("class:checked-marker")
                self.assertEqual(attrs.color, expected_foreground)
                self.assertEqual(attrs.bgcolor, expected_background)
                self.assertFalse(attrs.reverse)
