"""Run demos that exercise InputFlow's public Python API."""

from argparse import ArgumentParser
from collections.abc import Callable

from inputflow import PromptCancelled, Session, Theme

from . import multiple_choice, single_choice, text_input

DEMOS: tuple[tuple[str, Callable[[Session], None]], ...] = (
    ("Text input", text_input.run),
    ("Single choice", single_choice.run),
    ("Multiple choice", multiple_choice.run),
)


def main() -> int:
    parser = ArgumentParser(description="Browse and run the InputFlow demos.")
    themes = parser.add_mutually_exclusive_group()
    themes.add_argument("--theme", metavar="PRESET")
    themes.add_argument("--theme-file", metavar="PATH")
    args = parser.parse_args()
    try:
        theme = Theme.from_json(args.theme_file) if args.theme_file is not None else args.theme
        session = Session(theme=theme)
    except (OSError, ValueError, RuntimeError) as error:
        parser.error(str(error))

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
            try:
                run_demo(session)
            except PromptCancelled:
                continue
    except EOFError:
        print()
        return 0
    except KeyboardInterrupt:
        print()
        return 130
