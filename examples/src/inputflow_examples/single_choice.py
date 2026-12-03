"""Demonstrate choosing one value."""

from inputflow import Choice, Session


def run() -> None:
    choices = [Choice("Development", "dev"), Choice("Production", "prod")]
    target = Session().choose("Deployment target", choices)
    print(f"Selected target: {target}")
