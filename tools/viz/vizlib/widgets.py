"""Pictures of single variables. Each one works out the most room it will ever need and always takes exactly
that, so nothing on the screen moves while a solution runs."""

from __future__ import annotations

from dataclasses import dataclass

from .canvas import Canvas, clip, width
from .moment import MISSING
from .stage import Marks, Slot, Stage
from .theme import Style, Theme
from .values import Map, Ref, Seq, is_int, is_number, is_scalar, show

EMPTY = Marks()
EIGHTHS = " ▁▂▃▄▅▆▇█"


@dataclass
class Sprite:
    """Something that glides from one place to the next between two steps."""
    key: tuple
    x: int
    y: int
    text: str
    style: Style


def center(text: str, w: int) -> str:
    text = clip(text, w)
    left = (w - width(text)) // 2
    return " " * left + text + " " * (w - width(text) - left)


def middle(w: int) -> int:
    """The column that single characters land on when centred in a box."""
    return (w - 1) // 2


def tile(c: Canvas, x: int, y: int, w: int, text: str, style: Style, tall: bool):
    """A filled box with text in the middle; tall ones get half a line more above and below."""
    if tall:
        edge = Style(style.bg)
        c.put(x, y, "▄" * w, edge)
        c.put(x, y + 2, "▀" * w, edge)
        y += 1
    c.put(x, y, center(text, w), style)


def label(value, nodes: dict | None = None, limit: int = 24, gap: str = "  ") -> str:
    """A value as it looks inside a box. gap: what is between words, when it holds several."""
    if value is MISSING:
        return ""
    if isinstance(value, bool):
        return "T" if value else "F"
    if isinstance(value, str):
        return clip(value, limit) if value else '""'
    if isinstance(value, Ref):
        text = show(value, nodes).removeprefix("node ").strip('"')
        return clip("•" if text in ("", "the root") else text, limit)
    if isinstance(value, Seq) and value.kind != "set" and value.items:
        letters = counts_as_letters(value)
        if letters is not None:
            return clip(letters, limit)
        words = any(isinstance(x, (Seq, Map)) or isinstance(x, str) and len(x) > 1 for x in value.items)
        parts = [str(x) if isinstance(x, bool) else f"[{label(x, nodes)}]" if isinstance(x, Seq) else label(x, nodes)
                 for x in value.items]
        return clip((gap if words else ",").join(parts), limit)
    return show(value, nodes, limit)


def counts_as_letters(value) -> str | None:
    """(1, 0, 0, ..., 1, ...) with 26 counts -> 'a1 t1'"""
    if not isinstance(value, Seq) or value.total != 26 or not all(is_int(x) for x in value.items):
        return None
    return " ".join(f"{chr(97 + n)}{x}" for n, x in enumerate(value.items) if x) or "none"


def places(total: int, position: int) -> int:
    """-1 -> the last position, as Python counts"""
    return position + total if position < 0 else position


def matches(paths, path: tuple) -> bool:
    """Is one of paths this item, or something inside it? A path can contain a range of positions."""
    for p in paths:
        q = p[:len(path)]
        if len(q) == len(path) and all(a == b and type(a) is type(b) or isinstance(a, range) and is_int(b) and b in a
                                       for a, b in zip(q, path)):
            return True
    return False


class Widget:
    full = False                             # takes a row of its own
    margin = False                           # its name stands to the left of it

    def __init__(self, stage: Stage, slot: Slot, theme: Theme, all_marks: list):
        self.stage, self.slot, self.theme = stage, slot, theme
        self.seen = slot.seen
        self.marks = [m.get(slot, EMPTY) for m in all_marks]
        self.nodes = {}                      # the latest known nodes, for their names
        if any(isinstance(v, Ref) or isinstance(v, (Seq, Map)) for v in slot.history):
            for step in stage.run.steps:
                if step.nodes:
                    self.nodes.update(step.nodes)
        self.w = self.h = 0

    def fit(self, room: int, level: int, gutter: int = 0):
        """Choose a size for the given width. Higher levels are more compact."""
        raise NotImplementedError

    def draw(self, c: Canvas, x: int, y: int, i: int, sprites: list):
        raise NotImplementedError

    def heading(self, c: Canvas, x: int, y: int, i: int, note: str = ""):
        end = c.put(x, y, clip(self.stage.title(self.slot, i), self.w), Style(self.theme.name, None, True))
        if note:
            c.put(end + 1, y, clip(note, max(0, self.w - (end + 1 - x))), Style(self.theme.muted, None, False, True))

    def sequences(self) -> list:
        return [v for v in self.slot.history if isinstance(v, (Seq, str))]

    def longest(self) -> int:
        return max([v.total if isinstance(v, Seq) else len(v) for v in self.sequences()] + [1])

    def colour(self, marks: Marks, path: tuple, normal: Style) -> Style:
        t = self.theme
        if matches(marks.writes, path):
            return t.new
        if matches(marks.reads, path):
            return t.read
        if path in marks.tints:
            return t.tints[marks.tints[path][0] % len(t.tints)]
        return normal

    def from_end(self, marks: Marks, total: int) -> Marks:
        """The same marks with positions like -1 counted from the start."""
        def fix(paths):
            return {(places(total, p[0]),) + p[1:] if p and is_int(p[0]) else p for p in paths}
        return Marks(fix(marks.reads), fix(marks.writes), marks.pointers, marks.region, marks.tints, marks.labels)


# ── a row of boxes ───────────────────────────────────────────────────────────

class Array(Widget):
    """A list or string: numbered boxes with pointers underneath."""
    full = margin = True
    share = 0                                # width of the text in other arrays of the same length

    def __init__(self, stage, slot, theme, all_marks):
        super().__init__(stage, slot, theme, all_marks)
        self.items = [x for v in self.sequences() for x in (v.items if isinstance(v, Seq) else v)]
        self.own_w = max([width(label(x, self.nodes)) for x in self.items] + [1])
        self.length = self.longest()
        self.shown = min(self.length, 200)
        self.heights = stage.is_heights(slot)
        ends = {p for m in self.marks for axis, p, _ in m.pointers if axis == 0}
        self.before, self.after = int(-1 in ends), int(self.length in ends)
        self.letters = next((m.labels[0] for m in self.marks if 0 in m.labels), None)
        self.numbered = bool(ends) or bool(slot.names & stage.program.indexed) or bool(self.letters)

    def fit(self, room, level, gutter=0):
        count = self.shown + self.before + self.after
        self.gutter = gutter
        self.tall = level == 0
        space = room - gutter
        text_w = max(self.own_w, self.share)
        if (text_w + 2) * count > space:
            text_w = self.own_w
        small = 2 if text_w > 2 else 1
        for pad in (4, 3, 2, small) if level < 2 else (2, small):
            self.tile = max(3, text_w + pad)
            self.per_row = max(1, (space + 1) // (self.tile + 1))
            if count <= self.per_row:
                break
        self.lines = -(-count // self.per_row)
        self.label_rows = max([row + 1 for marks in self.marks for _, _, row in self._labels(marks)] + [0])
        rows = {0: 7, 1: 5, 2: 3}.get(level, 0) if self.heights and self.lines == 1 else 0
        biggest = max(self.items) if rows else 1
        self.bars = max(1, rows // biggest) * biggest if biggest <= rows else rows
        self.scale = self.bars / biggest if rows else 0
        self.line_h = int(self.numbered) + (3 if self.tall else 1) + (1 + self.label_rows if self.label_rows else 0) \
            + int(self.lines > 1 and level < 2)
        self.w = gutter + min(count, self.per_row) * (self.tile + 1) - 1
        self.h = self.bars + self.lines * self.line_h

    def _at(self, position):
        """(line, column) of a box"""
        return divmod(position + self.before, self.per_row)

    def _labels(self, marks: Marks) -> list:
        """[(position, text, row)] for the names under the arrows, stacked where they would overlap."""
        by_place: dict = {}
        for axis, position, text in marks.pointers:
            if axis == 0 and -self.before <= position < self.shown + self.after:
                names = by_place.setdefault(position, [])
                if text not in names:
                    names.append(text)
        out, taken = [], {}
        for position in sorted(by_place):
            line, column = self._at(position)
            centre = column * (self.tile + 1) + middle(self.tile)
            for text in by_place[position]:
                start = centre - middle(width(text))
                row = 0
                while taken.get((line, row), -99) >= start:
                    row += 1
                taken[line, row] = start + width(text)
                out.append((position, text, row))
        return out

    def draw(self, c, x, y, i, sprites):
        t, marks, value = self.theme, self.marks[i], self.stage.value(self.slot, i)
        if value is MISSING:
            return
        items = value.items if isinstance(value, Seq) else value if isinstance(value, str) else ()
        top = y + self.bars                                   # the row of numbers, or the boxes if those come first
        index_y = (3 if self.tall else 1) if self.bars else 0
        box_y = 0 if self.bars else int(self.numbered)
        c.put(x, top + box_y + int(self.tall), clip(self.stage.title(self.slot, i), self.gutter - 1),
              Style(t.name, None, True))
        x += self.gutter
        if not items:
            text = "None" if value is None else "empty"
            c.put(x, top + box_y + int(self.tall), text, Style(t.muted, None, False, True))
        pointed = {p for axis, p, _ in marks.pointers if axis == 0}
        marks = self.from_end(marks, len(items))
        for n in range(min(len(items), self.shown)):
            line, column = self._at(n)
            bx, by = x + column * (self.tile + 1), top + line * self.line_h
            style = self._box(marks, n, items[n], n in pointed)
            if self.numbered:
                number = self.letters[n] if self.letters else str(n)
                c.put(bx, by + index_y, center(number, self.tile),
                      Style(t.spot if n in pointed else t.muted, None, n in pointed))
            tile(c, bx, by + box_y, self.tile, label(items[n], self.nodes, self.tile), style, self.tall)
            if self.bars and is_number(items[n]):
                self._bar(c, bx, top, items[n], style)
        for position in (-1, self.length):
            if position in pointed and (position == -1 or len(items) == self.length):
                line, column = self._at(position)
                c.put(x + column * (self.tile + 1), top + line * self.line_h + box_y + int(self.tall),
                      center("end" if position > 0 else "–", self.tile), Style(t.muted))
        arrow_y = int(self.numbered) + (3 if self.tall else 1)
        for position, text, row in self._labels(marks):
            line, column = self._at(position)
            centre, ay = x + column * (self.tile + 1) + middle(self.tile), top + line * self.line_h + arrow_y
            bold = Style(t.spot, None, True)
            sprites.append(Sprite((id(self), text, "▲"), centre, ay, "▲", bold))
            sprites.append(Sprite((id(self), text, ""), max(0, centre - middle(width(text))), ay + 1 + row, text, bold))

    def _bar(self, c, x, bottom, value, style):
        """A column standing on the box, as tall as the number."""
        eighths = round(value * self.scale * 8)
        for row in range(self.bars):
            part = min(8, max(0, eighths - row * 8))
            if part:
                c.put(x, bottom - 1 - row, EIGHTHS[part] * self.tile, Style(style.bg))

    def _box(self, marks: Marks, n: int, item, pointed: bool) -> Style:
        t = self.theme
        normal = t.tile
        if isinstance(item, bool):
            normal = t.shades[2] if item else t.shades[0]
        if marks.region:
            lo, hi, closing, _ = marks.region
            normal = t.range if lo <= n <= hi else t.tile_off if closing or n < lo else normal
        return self.colour(marks, (n,), t.near if pointed else normal)


class Chips(Widget):
    """A set, queue, heap or plain collection: boxes one after another."""
    before = after = ""                      # words at the ends of the row

    def __init__(self, stage, slot, theme, all_marks):
        super().__init__(stage, slot, theme, all_marks)
        self.orders: dict = {}               # sets don't have an order; keep the one things were added in
        last: list = []
        for v in slot.history if slot.kind == "set" else ():
            if isinstance(v, Seq):
                last = [x for x in last if x in v.items] + [x for x in v.items if x not in last]
                self.orders[v] = last

    def items(self, value) -> list:
        if not isinstance(value, Seq):
            return []
        return self.orders.get(value) or list(value.items)

    def fit(self, room, level, gutter=0):
        values = [self.items(v) for v in self.sequences()]
        self.tile = min(26, max([width(label(x, self.nodes)) for v in values for x in v] + [1]) + 2)
        count = max([len(v) for v in values] + [1])
        self.lead = width(self.before) + 1 if self.before else 0
        self.trail = width(self.after) + 1 if self.after else 0
        space = room - self.lead - self.trail
        rows = {0: 4, 1: 3, 2: 2}.get(level, 1)
        self.per_row = max(1, min(count, (space + 1) // (self.tile + 1)))
        if count > 8 and level == 0 and not self.before:
            self.per_row = min(self.per_row, max(8, -(-count // 3)))
        self.lines = min(rows, -(-count // self.per_row))
        self.w = max(self.slot.widest + 7, self.lead + self.per_row * (self.tile + 1) - 1 + self.trail)
        self.h = 1 + self.lines

    def draw(self, c, x, y, i, sprites):
        value, marks, t = self.stage.value(self.slot, i), self.marks[i], self.theme
        if value is MISSING:
            return
        items = self.items(value)
        self.heading(c, x, y, i, "" if items else "empty")
        if not items:
            return
        room = self.per_row * self.lines
        hidden = len(items) - room
        for n, item in enumerate(items):
            if n >= room or hidden > 0 and n == room - 1:
                break
            line, column = divmod(n, self.per_row)
            style = self.colour(marks, self.path(value, n, item), self.theme.tile)
            c.put(x + self.lead + column * (self.tile + 1), y + 1 + line,
                  center(label(item, self.nodes, self.tile), self.tile), style)
        if hidden > 0:
            line, column = divmod(room - 1, self.per_row)
            c.put(x + self.lead + column * (self.tile + 1), y + 1 + line, center(f"+{hidden + 1}", self.tile), Style(t.muted))
        if self.before:
            c.put(x, y + 1, self.before, Style(t.muted))
        if self.after and len(items) <= self.per_row:
            c.put(x + self.lead + len(items) * (self.tile + 1), y + 1, self.after, Style(t.muted))

    def path(self, value, n, item) -> tuple:
        return (item,) if value.kind == "set" else (n,)


class Queue(Chips):
    before, after = "front ►", "◄ back"


class Heap(Chips):
    """Shown in the order items will come out, which is what matters about a heap."""
    before = "next out ►"

    def items(self, value):
        items = super().items(value)
        try:
            return sorted(items, key=order)
        except TypeError:
            return items

    def path(self, value, n, item):
        return (value.items.index(item),)


def order(value):
    """A sort key for frozen values that compares the way the live ones did."""
    return tuple(order(x) for x in value.items) if isinstance(value, Seq) else value


class Stack(Widget):
    """A pile: new items land on top, and leave from the top."""

    def __init__(self, stage, slot, theme, all_marks):
        super().__init__(stage, slot, theme, all_marks)
        target = stage.overlays.get(slot)
        self.target = target if target and target.kind == "array" else None

    def fit(self, room, level, gutter=0):
        values = [v.items for v in self.sequences() if isinstance(v, Seq)]
        self.tile = min(26, max([width(label(x, self.nodes)) for v in values for x in v] + [3]) + 4)
        self.cap = min(max([len(v) for v in values] + [1]), {0: 8, 1: 6, 2: 4}.get(level, 3))
        self.note = 0
        if self.target:                                       # a stack of positions: say what is there
            self.note = 4 + max([width(label(x)) for v in self.target.history if isinstance(v, (Seq, str))
                                 for x in (v.items if isinstance(v, Seq) else v)] + [1])
        self.w = max(self.slot.widest + 7, self.tile + 2 + self.note + 6)
        self.h = 2 + self.cap

    def draw(self, c, x, y, i, sprites):
        value, marks, t = self.stage.value(self.slot, i), self.marks[i], self.theme
        if not isinstance(value, Seq):
            return
        items, base = value.items, y + 1 + self.cap
        self.heading(c, x, y, i, "" if items else "empty")
        line = Style(t.muted)
        c.put(x, base, "╰" + "─" * self.tile + "╯", line)
        hidden = max(0, len(items) - self.cap)
        marks = self.from_end(marks, len(items))
        marks = Marks({p for p in marks.reads if p and is_int(p[0])}, marks.writes)
        held = self.stage.value(self.target, i) if self.target else None
        held = held.items if isinstance(held, Seq) else held if isinstance(held, str) else ()
        for row in range(self.cap):
            c.put(x, base - 1 - row, "│", line)
            c.put(x + 1 + self.tile, base - 1 - row, "│", line)
        for row, n in enumerate(range(hidden, len(items))):
            if hidden and row == 0:
                c.put(x + 1, base - 1, center(f"{hidden + 1} more below", self.tile), Style(t.muted))
                continue
            normal = t.tile if n % 2 else t.shades[3]
            c.put(x + 1, base - 1 - row, center(label(items[n], self.nodes, self.tile), self.tile), self.colour(marks, (n,), normal))
            if is_int(items[n]) and 0 <= items[n] < len(held):
                c.put(x + self.tile + 2, base - 1 - row, f" = {label(held[items[n]])}", Style(t.muted))
        if items:
            c.put(x + self.tile + 3 + self.note, base - min(len(items), self.cap), "◄ top", Style(t.spot, None, True))


class Table(Widget):
    """A hash map (or a list of lists): what each key leads to."""

    def entries(self, value) -> list:
        if isinstance(value, Map):
            return list(value.items)
        return list(enumerate(value.items)) if isinstance(value, Seq) else []

    def fit(self, room, level, gutter=0):
        histories = [self.entries(v) for v in self.slot.history]
        pairs = {(k, v) for e in histories for k, v in e}
        self.tight = level >= 2
        self.key_w = min(20, max([width(label(k, self.nodes, 18)) for k, _ in pairs] + [1]) + 2)
        widest = max([width(self.text(v)) for _, v in pairs] + [1]) + 2
        most = max([len(e) for e in histories] + [1])
        cap = {0: 9, 1: 9, 2: 5}.get(level, 3)
        self.value_w = min(widest, max(6, room - self.key_w - 3))
        cell = self.key_w + 3 + self.value_w
        fits = max(1, (room + 3) // (cell + 3))
        self.columns = min(fits, -(-most // cap))
        self.rows = min(cap, -(-most // self.columns))
        self.cell = cell
        self.w = max(self.slot.widest + 7, self.columns * (cell + 3) - 3)
        self.h = 1 + self.rows

    def parts(self, value: Seq) -> tuple:
        """([(its place, its text) of every item], what is between them)"""
        items = sorted(((x, x) for x in value.items), key=lambda p: (str(type(p[0])), str(p[0]))) if value.kind == "set" \
            else enumerate(value.items)
        out = [(at, label(x, self.nodes, gap=",")) for at, x in items]
        return out, " " if all(width(text) == 1 for _, text in out) else "  "

    def text(self, value) -> str:
        if isinstance(value, Seq) and value.kind != "tuple":
            parts, gap = self.parts(value)
            return gap.join(text for _, text in parts) or "empty"
        return label(value, self.nodes, 40)

    def inside(self, marks: Marks, key, held) -> list:
        """The items of an entry that are marked by themselves: [(column in its box, text, style)]."""
        deep = any(len(p) > 1 and matches({p}, (key,)) for p in marks.reads | marks.writes)
        if not deep or not isinstance(held, Seq) or held.kind == "tuple" or width(self.text(held)) > self.value_w - 2:
            return []
        (parts, gap), out, at = self.parts(held), [], 1
        for place, text in parts:
            style = self.colour(marks, (key, place), None)
            if style:
                out.append((at - 1, f" {text} ", style))
            at += width(text + gap)
        return out

    def draw(self, c, x, y, i, sprites):
        value, marks, t = self.stage.value(self.slot, i), self.marks[i], self.theme
        if value is MISSING:
            return
        entries = self.entries(value)
        self.heading(c, x, y, i, "" if entries else "empty")
        room, skip = self.rows * self.columns, 0
        if len(entries) > room:                               # keep the entry that matters in view
            wanted = [n for n, (k, _) in enumerate(entries) if matches(marks.writes | marks.reads, (k,))]
            skip = max(0, min((wanted[-1] if wanted else len(entries) - 1) - room + 2, len(entries) - room))
        at = {p for axis, p, _ in marks.pointers if axis == 0}
        whole = Marks({p for p in marks.reads if len(p) == 1}, {p for p in marks.writes if len(p) == 1}, tints=marks.tints)
        grown = Marks(writes=whole.writes, tints=marks.tints)
        for n, (key, held) in enumerate(entries[skip:skip + room]):
            column, row = divmod(n, self.rows)
            bx, by = x + column * (self.cell + 3), y + 1 + row
            if len(entries) - skip > room and n == room - 1:
                c.put(bx, by, f"+{len(entries) - skip - n} more", Style(t.muted))
                break
            inside = self.inside(marks, key, held)
            found = marks if not inside else grown if any(colour == t.new for *_, colour in inside) else whole
            style = self.colour(found, (key,), t.near if key in at and isinstance(value, Seq) else t.tile)
            empty = isinstance(held, (Seq, Map)) and not held.items
            c.put(bx, by, center(label(key, self.nodes, self.key_w), self.key_w), style)
            c.put(bx + self.key_w, by, " → ", Style(t.muted))
            text = self.text(held)
            if isinstance(held, Seq) and held.kind != "tuple" and not empty:     # from the left: what is there stays put
                text = f" {clip(text, self.value_w - 2)}".ljust(self.value_w)
            c.put(bx + self.key_w + 3, by, center(text, self.value_w), t.tile_off if empty and style == t.tile else style)
            for column, text, colour in inside:
                c.put(bx + self.key_w + 3 + column, by, text, colour)


class Grid(Widget):
    """A table or board, with the row and column it is at."""

    def __init__(self, stage, slot, theme, all_marks):
        super().__init__(stage, slot, theme, all_marks)
        values = [v for v in self.sequences() if isinstance(v, Seq)]
        rows = {r for v in values for r in v.items if isinstance(r, Seq)}
        self.rows = max([v.total for v in values] + [1])
        self.columns = max([r.total for r in rows] + [1])
        cells = {x for r in rows for x in r.items}
        self.text_w = max([width(label(x, self.nodes, 10)) for x in cells] + [1])
        kinds = {x for x in cells if x is not None}
        self.shade = {}
        if len(kinds) <= 4 and all(isinstance(x, (str, bool)) for x in kinds) or slot.given and len(kinds) <= 3:
            self.shade = {x: n for n, x in enumerate(sorted(kinds, key=lambda v: (str(type(v)), v)))}
        self.side = next((m.labels[0] for m in self.marks if 0 in m.labels), None)
        self.top = next((m.labels[1] for m in self.marks if 1 in m.labels), None)
        self.names = [self._names(m) for m in self.marks]
        self.row_w = max([width(text) for by_row, _ in self.names for text in by_row.values()] + [0])

    @staticmethod
    def _names(marks: Marks) -> tuple:
        """({row: names}, {column: names})"""
        out: tuple = ({}, {})
        for axis, position, text in marks.pointers:
            held = out[min(axis, 1)]
            if text not in held.get(position, "").split(","):
                held[position] = f"{held[position]},{text}" if position in held else text
        return out

    def fit(self, room, level, gutter=0):
        self.tall = level == 0 and self.rows <= 6 and self.columns * 6 <= room
        self.lead = width(str(self.rows - 1)) + 2 + (self.row_w + 1 if self.row_w else 0) + (2 if self.side else 0)
        for pad in (4, 2, 1) if level < 2 else (2, 1, 0):
            self.cell = max(3, self.text_w + pad)
            self.seen_columns = min(self.columns, (room - self.lead) // (self.cell + 1))
            if self.columns * (self.cell + 1) <= room - self.lead:
                break
        self.seen_rows = min(self.rows, {0: 16, 1: 12, 2: 9}.get(level, 6))
        self.pitch = 3 if self.tall else 1
        self.above = [self._above(i) for i in range(len(self.names))]
        self.name_rows = max([row + 1 for names in self.above for _, _, row in names] + [1])
        if any(row + 1 == self.name_rows and tx <= self.slot.widest for names in self.above for tx, _, row in names):
            self.name_rows += 1                               # the table's own name needs that spot
        self.w = max(self.slot.widest + 2, self.lead + self.seen_columns * (self.cell + 1) - 1)
        self.h = self.name_rows + 1 + int(bool(self.top)) + self.seen_rows * self.pitch

    def _corner(self, i) -> tuple:
        """The first row and column to show, for tables that are larger than their place."""
        here = self._here(i) or (0, 0)
        return (max(0, min(here[0] - self.seen_rows // 2, self.rows - self.seen_rows)),
                max(0, min(here[1] - self.seen_columns // 2, self.columns - self.seen_columns)))

    def _above(self, i) -> list:
        """[(x, names of a column, row above the numbers)], stacked where they would overlap."""
        out, ends, first = [], [], self._corner(i)[1]
        for n, text in sorted(self.names[i][1].items()):
            if first <= n < first + self.seen_columns:
                tx = max(0, self.lead + (n - first) * (self.cell + 1) + middle(self.cell) - middle(width(text)))
                row = next((r for r, end in enumerate(ends) if tx > end), len(ends))
                ends[row:row + 1] = [tx + width(text)]
                out.append((tx, text, row))
        return out

    def draw(self, c, x, y, i, sprites):
        value, marks, t = self.stage.value(self.slot, i), self.marks[i], self.theme
        if not isinstance(value, Seq):
            return
        self.heading(c, x, y, i)
        at_row, at_column = self.names[i]
        here, (row0, col0) = self._here(i), self._corner(i)
        left, top, strong = x + self.lead, y + self.name_rows, Style(t.spot, None, True)
        for tx, text, row in self.above[i]:
            c.put(x + tx, top - 1 - row, text, strong)
        for k in range(self.seen_columns):
            n, bx = k + col0, left + k * (self.cell + 1)
            c.put(bx, top, center(str(n), self.cell), strong if n in at_column else Style(t.muted))
            if self.top:
                c.put(bx, top + 1, center(self.top[n] if n < len(self.top) else "", self.cell), Style(t.name, None, True))
        body = top + 1 + int(bool(self.top))
        reads = {tuple(places((self.rows, self.columns)[a], q) if is_int(q) else q for a, q in enumerate(p[:2])) for p in marks.reads}
        for k in range(self.seen_rows):
            n = k + row0
            if n >= len(value.items):
                break
            by = body + k * self.pitch + int(self.tall)
            names = at_row.get(n, "")
            number = f"{names} {n}" if names else str(n)
            c.put(left - 1 - (2 if self.side else 0) - width(number), by, number, strong if names else Style(t.muted))
            if self.side and n < len(self.side):
                c.put(left - 2, by, self.side[n] or " ", Style(t.name, None, True))
            row = value.items[n]
            for m in range(self.seen_columns):
                col = m + col0
                if not isinstance(row, Seq) or col >= len(row.items):
                    continue
                item = row.items[col]
                normal = t.shades[self.shade[item]] if item in self.shade else t.tile if n % 2 or self.tall else t.shades[3]
                style = self._cell(marks, reads, (n, col), normal, here)
                tile(c, left + m * (self.cell + 1), by - int(self.tall), self.cell, label(item, self.nodes, self.cell), style, self.tall)

    def _cell(self, marks, reads, path, normal, here) -> Style:
        t = self.theme
        if any(len(p) >= 2 for p in marks.writes) and matches(marks.writes, path):
            return t.new
        if matches(reads, path):
            return t.read
        if here == path:
            return t.here
        if path in marks.tints:
            return t.tints[marks.tints[path][0] % len(t.tints)]
        return t.new if (path[0],) in marks.writes else normal

    def _here(self, i):
        """The cell the code is at: the first pair of variables it indexes this grid with."""
        step = self.stage.run.steps[i]
        for layer in reversed(step.layers) if step.kind != "done" else ():
            scope, outside = self.stage.program.scopes.get(layer.scope), False
            for name, row, column in scope.pairs if scope else ():
                if self.stage.slot(scope, name) is self.slot:
                    r, col = (layer.vars[v] if (layer.scope, v) in self.stage.views[i] else None for v in (row, column))
                    if is_int(r) and is_int(col):
                        if 0 <= r < self.rows and 0 <= col < self.columns:
                            return r, col
                        outside = True
            if outside:
                return None                                   # don't fall back to where an outer function is
        return None


class Bars(Widget):
    """Intervals on a number line."""
    full = margin = True

    def fit(self, room, level, gutter=0):
        values = [v for v in self.sequences() if isinstance(v, Seq)]
        numbers = [n for v in values for r in v.items if isinstance(r, Seq) for n in r.items if is_number(n)]
        self.lo, self.hi = min(numbers + [0]), max(numbers + [1])
        self.count = max([len(v.items) for v in values] + [1])
        self.gutter = gutter
        self.text_w = max([width(show(r, limit=20)) for v in values for r in v.items] + [3])
        self.name_w = max([width(text) + 3 for m in self.marks for axis, _, text in m.pointers if axis == 0] + [0])
        self.seen_rows = min(self.count, {0: 8, 1: 6, 2: 4}.get(level, 3))
        space = min(room - gutter - self.text_w - 3 - self.name_w, 90)
        span = max(1, self.hi - self.lo)
        self.scale = min(6, max(1, space // int(span + 1))) if span < space else max(1, space) / (span + 1)
        self.w = min(room, gutter + self.text_w + 2 + int((span + 1) * self.scale) + self.name_w)
        self.h = 1 + self.seen_rows

    def draw(self, c, x, y, i, sprites):
        value, marks, t = self.stage.value(self.slot, i), self.marks[i], self.theme
        if not isinstance(value, Seq):
            return
        c.put(x, y + 1, clip(self.stage.title(self.slot, i), self.gutter - 1), Style(t.name, None, True))
        left = x + self.gutter + self.text_w + 2
        step = next((s for s in (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000) if s * self.scale >= 5), 10 ** 9)
        for n in range(int(self.lo), int(self.hi) + 1):
            if (n - int(self.lo)) % step == 0:
                c.put(left + int((n - self.lo) * self.scale), y, str(n), Style(t.muted))
        if not value.items:
            c.put(x + self.gutter, y + 1, "empty", Style(t.muted, None, False, True))
        here: dict = {}
        for axis, p, text in marks.pointers:
            if axis == 0:
                here.setdefault(p, []).append(text)
        marks = self.from_end(marks, len(value.items))
        focus = max(list(here) + [p[0] for p in marks.writes if is_int(p[0])] + [0])
        first = max(0, min(focus - self.seen_rows // 2, len(value.items) - self.seen_rows))
        for row, n in enumerate(range(first, min(first + self.seen_rows, len(value.items)))):
            a, b = value.items[n].items[:2]
            style = self.colour(marks, (n,), t.here if n in here else t.tints[0])
            strong = style.bg if style != t.tints[0] else t.text
            c.put(x + self.gutter, y + 1 + row, show(value.items[n], limit=20).rjust(self.text_w), Style(strong, None, True))
            start, end = int((a - self.lo) * self.scale), int((b - self.lo + 1) * self.scale)
            end = c.put(left + start, y + 1 + row, " " * max(1, end - start), style)
            if n in here:
                c.put(end + 1, y + 1 + row, f"◄ {','.join(here[n])}", Style(t.spot, None, True))


class Bits(Widget):
    """A number as a row of bits."""
    full = margin = True
    share = 0                                # how many bits the numbers next to it have

    def __init__(self, stage, slot, theme, all_marks):
        super().__init__(stage, slot, theme, all_marks)
        self.numbers = [v for v in slot.history if is_int(v)]
        need = max([abs(v).bit_length() for v in self.numbers] + [1])
        self.own = min(64, next(s for s in (4, 8, 16, 32, 64, 10 ** 6) if need <= s))

    def fit(self, room, level, gutter=0):
        self.gutter, self.size = gutter, max(self.own, self.share)
        tail = 3 + max([width(str(v)) for v in self.numbers] + [1])
        self.cell, self.gap, self.group = next(
            (layout for layout in ((3, 1, 0), (1, 1, 1), (1, 0, 1)) if gutter + self._wide(*layout) + tail <= room), (1, 0, 1))
        bits = self._wide(self.cell, self.gap, self.group)
        self.below = gutter + bits + tail > room              # the number itself goes on a second row
        self.w, self.h = min(room, gutter + bits + (0 if self.below else tail)), 2 if self.below else 1

    def _wide(self, cell, gap, group) -> int:
        return self.size * (cell + gap) + (self.size // 4 - 1) * group

    def draw(self, c, x, y, i, sprites):
        value, t = self.stage.value(self.slot, i), self.theme
        if not is_int(value):
            return
        c.put(x, y, clip(self.stage.title(self.slot, i), self.gutter - 1), Style(t.name, None, True))
        old = self.stage.value(self.slot, i - 1) if i else value
        mask = (1 << self.size) - 1
        now, then = value & mask, (old if is_int(old) else value) & mask
        bx = x + self.gutter
        for n in range(self.size - 1, -1, -1):
            bit, changed = now >> n & 1, (now ^ then) >> n & 1
            style = t.new if changed else t.range if bit else t.tile_off
            c.put(bx, y, center(str(bit), self.cell), style)
            bx += self.cell + self.gap + (self.group if n % 4 == 0 else 0)
        if self.below:
            c.put(x + self.gutter, y + 1, f"= {value}", Style(t.value, None, True))
        else:
            c.put(bx + (self.gap == 0), y, f"= {value}", Style(t.value, None, True))


PICTURES = {"array": Array, "set": Chips, "queue": Queue, "heap": Heap, "stack": Stack, "map": Table, "rows": Table,
            "grid": Grid, "bars": Bars, "bits": Bits}
