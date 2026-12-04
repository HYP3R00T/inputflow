"""Demonstrate choosing one value."""

from inputflow import Choice, Session


def run(session: Session) -> None:
    choices = [Choice("Minimal", "minimal"), Choice("Standard", "standard"), Choice("Full", "full")]
    template = session.choose("Choose a project template", choices)
    print(f"Selected template: {template}")
