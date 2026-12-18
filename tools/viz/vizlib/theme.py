"""Colours.

Terminal themes are free to redefine names like "bright cyan" (some make it dark green), so nothing here
uses them. Greys are mixed from the terminal's own background, accents are fixed, and every colour that
carries text is adjusted until it is readable on what it sits on.
"""

from __future__ import annotations

import math
import os
import re
import select
import time
from functools import lru_cache
from typing import NamedTuple, Optional

DEFAULT_DARK = "#1b1b1b"


class Style(NamedTuple):
    fg: Optional[str] = None
    bg: Optional[str] = None
    bold: bool = False
    italic: bool = False


def _rgb(colour: str) -> tuple:
    return tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))


def mix(a: str, b: str, t: float) -> str:
    """a when t = 0, b when t = 1."""
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(_rgb(a), _rgb(b)))


def luminance(colour: str) -> float:
    def linear(c):
        c /= 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (linear(c) for c in _rgb(colour))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    """WCAG contrast ratio: 4.5 is comfortable text, 3 is fine for lines and shapes."""
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


@lru_cache(maxsize=4096)
def _oklab(colour: str) -> tuple:
    """Coordinates in which equal distances look equally different; hue counts a bit more, because it has a meaning."""
    r, g, b = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in (x / 255 for x in _rgb(colour)))
    long = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    medium = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    short = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    return (0.2104542553 * long + 0.7936177850 * medium - 0.0040720468 * short,
            1.5 * (1.9779984951 * long - 2.4285922050 * medium + 0.4505937099 * short),
            1.5 * (0.0259040371 * long + 0.7827717662 * medium - 0.8086757660 * short))


def alike(a: str, b: str) -> float:
    """How different two colours look; 0 is the same."""
    return math.dist(_oklab(a), _oklab(b))


def readable(colour: str, on: str, ratio: float = 4.5) -> str:
    """colour, nudged towards white or black until it stands out from its background."""
    target = "#ffffff" if luminance(on) < 0.18 else "#000000"
    for step in range(21):
        candidate = mix(colour, target, step / 20)
        if contrast(candidate, on) >= ratio:
            return candidate
    return target


class Theme:
    """Every colour the display uses, for one terminal background."""

    def __init__(self, background: str = DEFAULT_DARK):
        bg = self.bg = background
        self.dark = luminance(bg) < 0.18
        ink = "#ffffff" if self.dark else "#000000"

        def text(colour, ratio=4.5, on=bg):
            return readable(colour, on, ratio)

        def grey(amount):
            return mix(bg, ink, amount)

        if self.dark:
            yellow, green, blue, purple, orange, red = "#ffd35c", "#74e08c", "#79c3ff", "#d0a9ff", "#ffb26b", "#ff8f8f"
        else:
            yellow, green, blue, purple, orange, red = "#ffcf33", "#5fd07a", "#6db4ff", "#b78cff", "#ff9d47", "#ff7b7b"
        on_accent = "#141414"

        # text
        self.text = text(grey(0.95), 11)
        self.muted = text(grey(0.72), 6.5)
        self.faint = text(grey(0.40), 2.6)            # lines and shapes only, never words
        self.title = text(ink, 12)
        self.name = text(mix(blue, ink, 0.25), 7)     # variable names
        self.value = text(mix(yellow, ink, 0.15), 7)  # the actual numbers
        self.good, self.bad = text(green, 6), text(red, 6)
        self.warn = text(orange, 6)
        self.spot, self.steady = text(yellow, 5.5), text(purple, 5.5)   # names of pointers that move / that don't

        # surfaces
        self.surface = grey(0.055)                    # the code panel
        self.line_bg = mix(bg, blue, 0.30)            # the line that just ran
        self.line_text = text(ink, 7, self.line_bg)
        self.line_spot, self.line_bad = text(yellow, 5, self.line_bg), text(red, 5, self.line_bg)

        # tiles: (fill, text on it)
        def tile(fill):
            return Style(text(on_accent if luminance(fill) > 0.25 else "#ffffff", 4.5, fill), fill, True)

        self.tile = Style(text(ink, 7, grey(0.19)), grey(0.19), True)
        self.tile_off = Style(text(grey(0.60), 4.5, grey(0.07)), grey(0.07))     # ruled out / finished
        self.here = tile(yellow)                      # where we are
        self.read = tile(blue)                        # looked at by this line
        self.new = tile(green)                        # just changed
        self.gone = tile(red)
        self.range = Style(text(ink, 6, mix(bg, blue, 0.42)), mix(bg, blue, 0.42), True)   # inside the window
        self.near = Style(text(ink, 5, mix(bg, yellow, 0.36)), mix(bg, yellow, 0.36), True)  # a pointer is under it
        self.fixed = tile(purple)                     # a marked item that never moves
        self.tints = [Style(text(ink, 5, mix(bg, c, 0.45)), mix(bg, c, 0.45), True)
                      for c in ("#2fb5a8", "#a66bff", "#ff8a3d")]
        self.shades = [Style(text(ink, 4.6, grey(a)), grey(a), True) for a in (0.09, 0.26, 0.40, 0.17)]

        # tags in front of each sentence
        self.tags = {"start": tile(blue), "loop": tile(yellow), "check": tile(blue), "set": tile(green),
                     "add": tile(green), "take": tile(orange), "move": tile(yellow), "link": tile(green),
                     "call": tile(purple), "return": tile(orange), "done": tile(green), "error": tile(red)}
        self.yes, self.no = tile(green), tile(red)
        self.key = Style(text("#101010", 9, grey(0.85)), grey(0.85), True)

        # code
        on = self.surface
        self.code = {
            "plain": text(grey(0.93), 9, on), "keyword": text(purple, 6, on), "name": text(yellow, 6, on),
            "builtin": text(blue, 6, on), "string": text(green, 6, on), "number": text(orange, 6, on),
            "comment": text(grey(0.62), 4.6, on), "gutter": text(grey(0.50), 3.6, on),
        }

    def pairs(self):
        """(name, text colour, background) for everything that carries words; used by the tests."""
        for name in ("text", "muted", "title", "name", "value", "good", "bad", "warn", "spot", "steady"):
            yield name, getattr(self, name), self.bg
        for name in ("tile", "tile_off", "here", "read", "new", "gone", "near", "range", "fixed", "yes", "no", "key"):
            style = getattr(self, name)
            yield name, style.fg, style.bg
        for group in (self.tints, self.shades, self.tags.values()):
            for style in group:
                yield "tile", style.fg, style.bg
        for name, colour in self.code.items():
            if name != "gutter":
                yield f"code {name}", colour, self.surface
        for name in ("line_text", "line_spot", "line_bad"):
            yield name, getattr(self, name), self.line_bg


def ask_background(fd_in: int, fd_out: int, wait: float = 0.15) -> str | None:
    """Ask the terminal for its background colour (OSC 11). None if it doesn't say."""
    try:
        os.write(fd_out, b"\x1b]11;?\x1b\\")
        reply, deadline = b"", time.monotonic() + wait
        while time.monotonic() < deadline:
            if select.select([fd_in], [], [], max(0.0, deadline - time.monotonic()))[0]:
                reply += os.read(fd_in, 64)
                m = re.search(rb"rgb:([0-9a-fA-F]+)/([0-9a-fA-F]+)/([0-9a-fA-F]+)(?:\x07|\x1b\\)", reply)
                if m:
                    return "#" + "".join(f"{int(part[:2].ljust(2, b'0'), 16):02x}" for part in m.groups())
    except (OSError, ValueError):
        pass
    return None


def pick(background: str | None, choice: str = "auto") -> Theme:
    if choice == "light":
        return Theme("#ffffff")
    if choice == "dark":
        return Theme(background if background and luminance(background) < 0.18 else DEFAULT_DARK)
    if background is None:                             # COLORFGBG ends in the background's number, 7/15 = light
        last = os.environ.get("COLORFGBG", "").split(";")[-1]
        return Theme("#ffffff" if last in ("7", "15") else DEFAULT_DARK)
    return Theme(background)
