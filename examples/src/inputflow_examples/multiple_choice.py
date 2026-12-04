"""Demonstrate choosing multiple values with the default controls."""

from inputflow import Choice, Session


def run(session: Session) -> None:
    choices = [
        Choice("Usage metrics", "metrics"),
        Choice("Scheduled backups", "backups"),
        Choice("Email notifications", "notifications"),
        Choice("Audit log", "audit"),
    ]
    selected = session.choose_many("Enable project features", choices)
    print(f"Selected features: {selected}")
