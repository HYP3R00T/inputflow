import unittest
from io import StringIO
from unittest.mock import patch

from prompt_toolkit.data_structures import Size
from prompt_toolkit.output import ColorDepth
from prompt_toolkit.output.vt100 import Vt100_Output
from prompt_toolkit.styles import Style

from inputflow._terminal.runner import color_depth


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
