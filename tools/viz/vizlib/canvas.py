"""A grid of styled characters that everything is drawn on, and its conversion to terminal output."""

from __future__ import annotations

from functools import lru_cache

from rich.cells import cell_len

from .theme import Style, alike, contrast

PLAIN = Style()
STEPS = (0, 95, 135, 175, 215, 255)
PALETTES = {                                     # {the number of a colour: the colour}, for terminals without all of them
    "256": {16 + n: f"#{r:02x}{g:02x}{b:02x}" for n, (r, g, b) in enumerate(
        [(r, g, b) for r in STEPS for g in STEPS for b in STEPS] + [(8 + 10 * k,) * 3 for k in range(24)])},
    "standard": dict(enumerate(("#000000", "#aa0000", "#00aa00", "#aa5500", "#0000aa", "#aa00aa", "#00aaaa", "#aaaaaa",
                                "#555555", "#ff5555", "#55ff55", "#ffff55", "#5555ff", "#ff55ff", "#55ffff", "#ffffff"))),
}


def width(text: str) -> int:
    return len(text) if text.isascii() else cell_len(text)


def clip(text: str, limit: int) -> str:
    """text, shortened with … if it doesn't fit."""
    if width(text) <= limit:
        return text
    out = ""
    for ch in text:
        if width(out + ch) > limit - 1:
            break
        out += ch
    return out + "…" if limit > 0 else ""


class Canvas:
    def __init__(self, w: int, h: int):
        self.w, self.h = max(0, w), max(0, h)
        self.cells = [[(" ", PLAIN)] * self.w for _ in range(self.h)]

    def put(self, x: int, y: int, text: str, style: Style = PLAIN) -> int:
        """Write text at (x, y); a style without a background keeps the one already there. Returns the next x."""
        row = self.cells[y] if 0 <= y < self.h else None
        for ch in text:
            size = 1 if ch.isascii() else cell_len(ch)
            if size == 0:
                continue
            if row is not None and 0 <= x and x + size <= self.w:
                under = row[x][1]
                row[x] = (ch, style if style.bg or not under.bg else style._replace(bg=under.bg))
                if size == 2:
                    row[x + 1] = ("", row[x][1])      # second half of a wide character
            x += size
        return x

    def spans(self, x: int, y: int, parts, limit: int | None = None) -> int:
        """Write [(text, style), ...] one after another, clipped to limit columns."""
        end = self.w if limit is None else min(self.w, x + limit)
        for n, (text, style) in enumerate(parts):
            room = end - x
            if room <= 0:
                break
            if width(text) > room:
                return self.put(x, y, clip(text, room), style)
            x = self.put(x, y, text, style)
        return x

    def fill(self, x: int, y: int, w: int, h: int, style: Style):
        for row in range(y, y + h):
            self.put(x, row, " " * w, style)

    def blit(self, other: "Canvas", x: int, y: int):
        for dy, row in enumerate(other.cells):
            if 0 <= y + dy < self.h:
                for dx, (ch, style) in enumerate(row):
                    if 0 <= x + dx < self.w and (ch != " " or style.bg):
                        under = self.cells[y + dy][x + dx][1]
                        self.cells[y + dy][x + dx] = (ch, style if style.bg or not under.bg
                                                      else style._replace(bg=under.bg))

    def text(self) -> str:
        return "\n".join("".join(ch for ch, _ in row).rstrip() for row in self.cells)

    def lines(self, system: str | None) -> list:
        """One string per row, with colour codes for the given colour system (None = no colour)."""
        out = []
        for row in self.cells:
            parts, run, current = [], "", None
            for ch, style in row:
                if style != current:
                    if run:
                        parts.append(_paint(run, current, system))
                    run, current = "", style
                run += ch
            if run:
                parts.append(_paint(run, current, system))
            out.append("".join(parts))
        return out


@lru_cache(maxsize=4096)
def nearest(colour: str, system: str, on: str | None = None, was_on: str | None = None) -> int:
    """The number of the palette colour that looks most like this one. Text on a coloured background (which was
    was_on and is now on) has to stay as readable as it was."""
    palette = PALETTES[system]
    allowed = [n for n in palette if on or system != "standard" or n < 16]
    ranked = sorted(allowed, key=lambda n: alike(colour, palette[n]))
    if on is None:
        return ranked[0]
    wanted = min(4.5, contrast(colour, was_on))
    return next((n for n in ranked if contrast(palette[n], on) >= wanted), max(allowed, key=lambda n: contrast(palette[n], on)))


@lru_cache(maxsize=4096)
def _codes(style: Style, system: str) -> str:
    """The escape code that switches a style on."""
    def code(colour, ground, number=None):
        if number is None:
            return f"{ground}8;2;" + ";".join(str(int(colour[k:k + 2], 16)) for k in (1, 3, 5))
        if system == "256":
            return f"{ground}8;5;{number}"
        return str({3: 30, 4: 40}[ground] + number if number < 8 else {3: 90, 4: 100}[ground] + number - 8)
    parts = ["1"] * style.bold + ["3"] * style.italic
    if system in PALETTES:
        back = nearest(style.bg, system) if style.bg else None
        if style.fg:
            parts.append(code(style.fg, 3, nearest(style.fg, system, back is not None and PALETTES[system][back] or None, style.bg)))
        if style.bg:
            parts.append(code(style.bg, 4, back))
    else:
        parts += [code(colour, ground) for colour, ground in ((style.fg, 3), (style.bg, 4)) if colour]
    return f"\x1b[{';'.join(parts)}m" if parts else ""


def _paint(text: str, style: Style, system: str | None) -> str:
    if system is None or style == PLAIN:
        return text
    return _codes(style, system) + text + "\x1b[0m"
