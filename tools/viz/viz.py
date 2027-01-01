#!/usr/bin/env python3
"""Watch a solution run, line by line, in the terminal.

    python tools/viz/viz.py 1                 # problem number, found under ./problems/
    python tools/viz/viz.py path/to/file.py   # or any file
    python tools/viz/viz.py 3 -e 2            # second example from the docstring
    python tools/viz/viz.py 206 -s 2          # second solution in the file
    python tools/viz/viz.py 1 -i "nums = [3,3], target = 6"
    python tools/viz/viz.py --check list.md   # try every solution a file links to
"""

from __future__ import annotations

import argparse
import os
import sys

sys.dont_write_bytecode = True       # keep the tool's folder free of __pycache__
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from vizlib import loader, player, recorder, theme  # noqa: E402
from vizlib.scene import Show  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Watch a solution run, line by line.")
    ap.add_argument("target", nargs="?", help="a problem number or a path to a .py file")
    ap.add_argument("-e", "--example", type=int, default=1, help="which docstring example (default 1)")
    ap.add_argument("-s", "--solution", type=int, default=1, help="which solution, if the file has several (default 1)")
    ap.add_argument("-i", "--input", help='inputs to use instead, e.g. "nums = [3,3], target = 6"')
    ap.add_argument("--speed", type=float, default=1.0, help="2 = twice as fast (default 1)")
    ap.add_argument("--step", action="store_true", help="start paused")
    ap.add_argument("--theme", choices=("auto", "dark", "light"), default="auto",
                    help="colours for a dark or light terminal (default: ask the terminal)")
    ap.add_argument("--dump", action="store_true", help="print every step instead of animating")
    ap.add_argument("--frame", type=int, help="with --dump: print only this step")
    ap.add_argument("--check", metavar="FILE", help="run every example of every .py file linked from a markdown file and list the results")
    ap.add_argument("--root", help="folder to look in for a problem number (default: cwd and parents)")
    ap.add_argument("--pattern", help=f"where numbers live under the root (default {loader.DEFAULT_PATTERN!r}, "
                                      "or $VIZ_PATTERN)")
    ap.add_argument("--method", help="which method to run, if the solution has several")
    args = ap.parse_args(argv)
    if args.speed <= 0:
        ap.error("--speed must be above 0")

    try:
        if args.check:
            from vizlib import check
            return check.report(args.check)
        if not args.target:
            ap.error("give a problem number or a .py file")
        live = sys.stdin.isatty() and sys.stdout.isatty() and not args.dump
        colours = theme.pick(_background() if live else None, args.theme)

        def open_show(example: int, solution: int) -> Show:
            own = None if example else args.input
            problem = loader.load(args.target, example or 1, own, args.root, args.pattern, args.method, solution)
            return Show(problem, recorder.run(problem), colours)
        example = 0 if args.input else args.example
        if live:
            player.play(open_show, example, args.solution, args.speed, args.step)
        else:
            player.dump(open_show(example, args.solution), args.frame)
    except (loader.VizError, IndexError) as e:
        print(f"viz: {e}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130
    except BrokenPipeError:
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return 0
    return 0


def _background() -> str | None:
    """The terminal's background colour, if it answers."""
    try:
        import termios
        import tty
        fd = sys.stdin.fileno()
        saved = termios.tcgetattr(fd)
    except (ImportError, OSError, ValueError):
        return None
    try:
        tty.setcbreak(fd)
        return theme.ask_background(fd, sys.stdout.fileno())
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, saved)


if __name__ == "__main__":
    sys.exit(main())
