"""Demonstrate choosing multiple values."""

from inputflow import Choice, Session


def run() -> None:
    choices = [Choice(f"Feature {index}", index) for index in range(1, 101)]
    selected = Session().choose_many(
        "Enable features", choices, selected=[2], keys={"toggle_selection": "s"}, style={"focus": "bold ansiyellow"}
    )
    print(f"Selected features: {selected}")
