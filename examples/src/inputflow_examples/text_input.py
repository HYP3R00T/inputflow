"""Demonstrate validated text input."""

import re

from inputflow import Session


def _validate(value: str) -> str | None:
    if re.fullmatch(r"[a-z]+(?:-[a-z]+)*", value):
        return None
    return "Use lowercase letters and hyphens"


def run(session: Session) -> None:
    name = session.text("Project name", validate=_validate)
    print(f"Project name: {name}")
