"""Entry point for the match-3 game.

    python main.py                 # pygame if installed, otherwise tkinter
    python main.py --ui tk         # force the tkinter front end
    python main.py --ui pygame     # force pygame
    python main.py --reset         # forget the saved progress and start over

Both front ends share the same rules, the same levels and the same score, so
the game plays the same way whichever one your machine can run.
"""

from __future__ import annotations

import argparse
import sys

from progress import Progress
from shell import Shell


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="A small match-3 puzzle game.")
    parser.add_argument(
        "--ui",
        choices=("auto", "pygame", "tk"),
        default="auto",
        help="which front end to use (default: pygame if available)",
    )
    parser.add_argument("--seed", type=int, default=None, help="seed for repeatable boards")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="erase the saved progress (stars and unlocked levels)",
    )
    return parser.parse_args(argv)


def run(shell: Shell, ui: str) -> int:
    if ui in ("auto", "pygame"):
        try:
            from ui_pygame import PygameApp
        except ImportError as exc:
            if ui == "pygame":
                print("pygame is not installed. Install it with:  pip install pygame")
                print(f"({exc})")
                return 1
            print(f"[info] pygame not available ({exc}); falling back to tkinter", flush=True)
        else:
            PygameApp(shell).run()
            return 0

    try:
        from ui_tk import TkApp
    except ImportError as exc:
        print(f"No usable front end found: {exc}")
        return 1

    TkApp(shell).run()
    return 0


def main(argv=None) -> int:
    args = parse_args(argv)
    progress = Progress()
    if args.reset:
        progress.reset()
    shell = Shell(progress=progress, seed=args.seed)
    return run(shell, args.ui)


if __name__ == "__main__":
    sys.exit(main())
