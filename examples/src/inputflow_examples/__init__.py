"""Run demos that exercise InputFlow's public Python API."""

from argparse import ArgumentParser
from collections.abc import Callable

from inputflow import Choice, PromptCancelled, Session, hello


def _check_installation() -> None:
    print(hello())


def _feature_picker() -> None:
    ui = Session()
    choices = [Choice(f"Feature {index}", index) for index in range(1, 101)]
    try:
        selected = ui.choose_many(
            "Enable features", choices, selected=[2], keys={"toggle_selection": "s"}, style={"focus": "bold ansiyellow"}
        )
    except PromptCancelled:
        return
    print(f"Selected features: {selected}")


def _setup() -> None:
    ui = Session()
    try:
        name = ui.text("Project name", validate=lambda value: None if value.strip() else "Enter a project name.")
        target = ui.choose("Deployment target", [Choice("Development", "dev"), Choice("Production", "prod")])
        features = ui.choose_many("Enable features", [Choice("Metrics", "metrics"), Choice("Backups", "backup")])
    except PromptCancelled:
        return
    print(f"{name} → {target}. Features: {features}")


DEMOS: tuple[tuple[str, Callable[[], None]], ...] = (
    ("Check the InputFlow installation", _check_installation),
    ("Choose features", _feature_picker),
    ("Run setup", _setup),
)


def main() -> int:
    parser = ArgumentParser(description="Browse and run the InputFlow demos.")
    parser.parse_args()

    choices = {str(index): demo for index, demo in enumerate(DEMOS, start=1)}

    try:
        while True:
            print("\nInputFlow demos")
            for number, (label, _) in choices.items():
                print(f"  {number}. {label}")
            print("  0. Exit")

            choice = input("Choose a demo: ").strip()
            if choice == "0":
                return 0
            if choice not in choices:
                print("Enter one of the menu numbers.")
                continue

            _, run_demo = choices[choice]
            run_demo()
    except EOFError:
        print()
        return 0
    except KeyboardInterrupt:
        print()
        return 130
