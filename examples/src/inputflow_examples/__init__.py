"""Run demos that exercise InputFlow's public Python API."""

from argparse import ArgumentParser
from collections.abc import Callable

from inputflow import hello


def _check_installation() -> None:
    print(hello())


DEMOS: tuple[tuple[str, Callable[[], None]], ...] = (("Check the InputFlow installation", _check_installation),)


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
