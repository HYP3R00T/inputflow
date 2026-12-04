"""Demonstrate choosing multiple values with the default controls."""

from inputflow import Choice, Session


def run() -> None:
    choices = [
        Choice("Usage metrics", "metrics"),
        Choice("Scheduled backups", "backups"),
        Choice("Email notifications", "notifications"),
        Choice("Audit log", "audit"),
    ]
    selected = Session().choose_many("Enable project features", choices, selected=["backups"])
    print(f"Selected features: {selected}")
