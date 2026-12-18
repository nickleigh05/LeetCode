"""Plays a Show in the terminal, or prints its steps one after another."""

from __future__ import annotations

import os
import re
import select
import shutil
import sys
import time

from rich.console import Console

from .loader import VizError
from .scene import Scene, Show

SPEEDS = (0.25, 0.5, 0.75, 1, 1.5, 2, 3, 5, 10)
GLIDE = 5                                    # pictures per move of a pointer
KEYS = {"\x1b[C": "right", "\x1b[D": "left", "\x1b[A": "up", "\x1b[B": "down", "\x1bOC": "right", "\x1bOD": "left",
        "\x1bOA": "up", "\x1bOB": "down", "\n": "right", "\r": "right", "\x1b": "q", "\x03": "q", "Q": "q",
        "=": "+", "_": "-", "\t": "x", "l": "right", "h": "left", "k": "up", "j": "down", "n": "right", "p": "left"}
WINDOWS_KEYS = {"M": "right", "K": "left", "H": "up", "P": "down"}
_KEY = re.compile(r"\x1b\[[0-9;]*[A-Za-z~]|\x1bO[A-Z]|.", re.S)


def colour_system() -> str | None:
    """truecolor, 256, standard (16 colours) or None when the output isn't a terminal."""
    if os.name == "nt":
        os.system("")                            # makes older Windows consoles understand escape codes
    found = Console(legacy_windows=False).color_system
    if found == "standard" and os.environ.get("TERM") != "linux":
        return "256"                             # every terminal window has them, even when TERM doesn't say so
    return found


def pace(show: Show) -> list:
    """Seconds each step stays on the screen at normal speed: more when there is more to read, less when the same
    line has been seen before."""
    out, visits = [], {}
    for i, story in enumerate(show.stories):
        line = show.lines_of(i)[0]
        visits[line] = visits.get(line, -1) + 1
        length = sum(len(text) for text, _ in story.title + story.detail) + len(story.then)
        base = 0.7 if story.mood in ("call", "return", "loop") else 0.9
        out.append(min(3.0, base + length / 50) * max(0.6, 1 - 0.08 * visits[line]))
    out[0] = 3.0
    return out


class Terminal:
    """The screen and the keyboard, put back as they were afterwards."""

    def __enter__(self):
        self.fd, self.saved, self.rows, self.size, self.waiting = None, None, [], None, []
        try:
            import termios
            import tty
            self.fd = sys.stdin.fileno()
            self.saved = termios.tcgetattr(self.fd)
            tty.setcbreak(self.fd)
        except (ImportError, OSError, ValueError):
            self.fd = None
        self.system = colour_system()
        self.write("\x1b[?1049h\x1b[?25l\x1b[?7l")                # other screen, no cursor, no wrapping
        return self

    def __exit__(self, *exc):
        self.write("\x1b[0m\x1b[?7h\x1b[?25h\x1b[?1049l")
        if self.saved is not None:
            import termios
            termios.tcsetattr(self.fd, termios.TCSADRAIN, self.saved)

    @staticmethod
    def write(text: str):
        sys.stdout.write(text)
        sys.stdout.flush()

    def show(self, canvas):
        """Redraw the rows that changed, all at once."""
        rows = canvas.lines(self.system)
        size, out = (canvas.w, canvas.h), []
        if size != self.size:
            self.rows, self.size = [], size
            out.append("\x1b[0m\x1b[2J")
        for y, row in enumerate(rows):
            if y >= len(self.rows) or self.rows[y] != row:
                out.append(f"\x1b[{y + 1};1H{row}\x1b[0m")
        self.rows = rows
        if out:
            self.write("\x1b[?2026h" + "".join(out) + "\x1b[?2026l")

    def key(self, timeout: float | None) -> str | None:
        """The next key, or None after timeout seconds (or as soon as the window changes size)."""
        deadline = None if timeout is None else time.monotonic() + timeout
        while True:
            if self.waiting:
                return self.waiting.pop(0)
            if shutil.get_terminal_size() != self.seen:
                return None
            left = 0.25 if deadline is None else min(0.25, deadline - time.monotonic())
            if left <= 0:
                return None
            self._read(left)

    def _read(self, timeout: float):
        if self.fd is not None:
            if select.select([self.fd], [], [], timeout)[0]:
                text = os.read(self.fd, 256).decode(errors="ignore")
                if not text:
                    self.waiting.append("q")                      # the terminal went away
                self.waiting += [KEYS.get(k, k) for k in _KEY.findall(text)]
            return
        try:
            import msvcrt
        except ImportError:
            time.sleep(timeout)
            return
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            if msvcrt.kbhit():
                key = msvcrt.getwch()
                self.waiting.append(WINDOWS_KEYS.get(msvcrt.getwch(), "") if key in "\x00\xe0" else KEYS.get(key, key))
                return
            time.sleep(0.01)

    @property
    def seen(self):
        return os.terminal_size(self.size) if self.size else shutil.get_terminal_size()


def play(open_show, example: int, solution: int = 1, speed: float = 1.0, paused: bool = False):
    """Animate until the user quits. open_show(example, solution) records a run; example 0 is the user's own input."""
    show = open_show(example, solution)
    with Terminal() as screen:
        while show is not None:
            show, speed, paused = _play(screen, show, open_show, speed, paused, first=min(example, 1))


def _play(screen: Terminal, show: Show, open_show, speed: float, paused: bool, first: int) -> tuple:
    """Play one run. Returns the run to play next (or None), the speed, and whether to start it paused.
    first: the example that follows the last one: 1, or 0 when there is an own input to come back to."""
    last, i, scene, note, p = len(show.run.steps) - 1, 0, None, "", show.problem
    same, seconds = _same_line(show), pace(show)
    while True:
        w, h = shutil.get_terminal_size()
        if scene is None or (scene.w, scene.h) != (w, h):
            scene = Scene(show, w, h)
            screen.size = None
        screen.show(scene.canvas(i, 1.0, (not paused, f"{speed:g}×", note)))
        screen.size = (w, h)
        key = screen.key(None if paused else seconds[i] / speed)
        target, note = i, "" if key else note
        if key is None:
            if paused or shutil.get_terminal_size() != (w, h):
                continue
            if i == last:
                paused = True
            else:
                target = i + 1
        elif key == " ":
            paused = not paused
            if not paused and i == last:
                target = 0
        elif key in ("right", "left"):
            target, paused = max(0, min(last, i + (1 if key == "right" else -1))), True
        elif key in ("up", "down"):
            target, paused = same[i][0 if key == "up" else 1], True
        elif key in ("+", "-"):
            nearest = min(range(len(SPEEDS)), key=lambda n: abs(SPEEDS[n] - speed))
            speed = SPEEDS[max(0, min(len(SPEEDS) - 1, nearest + (1 if key == "+" else -1)))]
        elif key == "r":
            target = 0
        elif key == "e":
            target, paused = last, True
        elif key == "q":
            return None, speed, paused
        elif key == "x" and p.example_count > (p.example_no > 0) or key == "s" and p.solution_count > 1:
            example = p.example_no if key == "s" else p.example_no + 1 if p.example_no < p.example_count else first
            solution = p.solution_no % p.solution_count + 1 if key == "s" else p.solution_no
            try:
                return open_show(example, solution), speed, paused and i < last
            except VizError as e:
                note, paused = f"can't show {'example ' + str(example) if key == 'x' else 'solution ' + str(solution)}: {e}", True
        if target == i + 1 and scene.moves(target):
            for n in range(1, GLIDE):
                screen.show(scene.canvas(target, n / GLIDE, (not paused, f"{speed:g}×", note)))
                pause = screen.key(0.16 / GLIDE / max(1, speed / 2))
                if pause is not None:
                    screen.waiting.insert(0, pause)
                    break
        i = target


def _same_line(show: Show) -> list:
    """For every step: the previous and the next one about the same line of code."""
    steps = show.run.steps
    out, latest = [[n, n] for n in range(len(steps))], {}
    for n in range(len(steps)):
        line = show.lines_of(n)[0]
        if line in latest:
            out[n][0] = latest[line]
            out[latest[line]][1] = n
        latest[line] = n
    return out


def dump(show: Show, only: int | None = None, w: int | None = None, h: int = 45):
    """Print steps one after another, for pipes, logs and checking the output."""
    system = colour_system()
    scene = Scene(show, w or min(shutil.get_terminal_size((113, 45))[0], 200), h)
    total = len(show.run.steps)
    if only is not None and not 1 <= only <= total:
        raise IndexError(f"step {only} doesn't exist; this run has {total}")
    for i in range(total) if only is None else [only - 1]:
        blank = False
        for row, plain in zip(scene.canvas(i).lines(system), scene.canvas(i).text().split("\n")):
            if plain.strip() or not blank:
                print(row.rstrip() if system is None else row)
            blank = not plain.strip()
