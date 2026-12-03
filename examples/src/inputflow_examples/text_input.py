"""Demonstrate validated text input."""

from inputflow import Session


def run() -> None:
    name = Session().text("Project name", validate=lambda value: None if value.strip() else "Enter a project name.")
    print(f"Project name: {name}")
