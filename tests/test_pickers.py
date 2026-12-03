import unittest
from unittest.mock import patch

from inputflow import Choice, Session
from inputflow._elements.pickers import preselect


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
