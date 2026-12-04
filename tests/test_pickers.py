import unittest
from unittest.mock import patch

from prompt_toolkit.utils import get_cwidth

from inputflow import Choice, Session
from inputflow._elements.pickers import Picker, preselect
from inputflow._presentation.markers import ASCII, Markers
from inputflow._terminal.keys import MULTI_KEYS


class PickerTests(unittest.TestCase):
    def test_saved_values_follow_rows_and_allow_unhashable_values(self):
        choices = [Choice("B", [2]), Choice("A", [1])]
        self.assertEqual(preselect(choices, [[1], [9], [1]]), {1})

    def test_invalid_choices_fail_before_opening(self):
        session = Session()
        with patch("inputflow._session.run") as run:
            for prompt in (session.choose, session.choose_many):
                with self.assertRaisesRegex(ValueError, "at least one"):
                    prompt("Pick", [])
            with self.assertRaisesRegex(ValueError, r"1 \('A'\).*2 \('B'\)"):
                session.choose_many("Pick", [Choice("A", 1), Choice("B", 1)], selected=[1])
            run.assert_not_called()

    @staticmethod
    def rendered(markers, columns):
        choices = [Choice("A", 1), Choice("B", 2)]
        picker = Picker("Pick", choices, {0}, lambda _, checked: checked, MULTI_KEYS, markers=markers)
        picker._measure(columns)
        picker._control(columns, 2 if columns > 1 else 1)
        return "".join(fragment[1] for fragment in picker._rows()).split("\n")

    def test_custom_marker_width_and_fallback(self):
        for glyph, width in (("e\u0301", 1), ("\ue0b0", 1), ("🎯", 2), ("👩‍💻", 4), ("✈️", 1), ("選", 2)):
            with self.subTest(glyph=glyph):
                self.assertEqual(get_cwidth(glyph), width)
                checked, unchecked = self.rendered(Markers(checked=glyph, unchecked="□"), 28)
                self.assertEqual(get_cwidth(checked[:-1]), 3 + width)
                self.assertEqual(get_cwidth(unchecked[:-1]), 3 + width)
        self.assertEqual(self.rendered(Markers(checked="👩‍💻"), 5), ["› x A", "  - B"])
        self.assertEqual(self.rendered(ASCII, 4), ["> A", "  B"])
        self.assertEqual(self.rendered(ASCII, 1), [">"])

    def test_markers_reject_controls_and_indistinguishable_states(self):
        cases = (
            lambda: Markers(focus=" "),
            lambda: Markers(checked=" [ ] "),
            lambda: Markers(input="\x1b[31m"),
            lambda: Markers(checked="\u0301"),
        )
        for build in cases:
            with self.subTest(build=build), self.assertRaises(ValueError):
                build()
