"""Pictures of plain numbers and words: a strip of variables, and the range that a search still has to look at."""

from __future__ import annotations

from .canvas import Canvas, clip, width
from .moment import MISSING
from .stage import Stage
from .theme import Style, Theme
from .values import Seq, is_int, show
from .widgets import Sprite, center, counts_as_letters


def plain(value) -> str:
    if value is MISSING:
        return ""
    return counts_as_letters(value) or show(value, limit=30) if isinstance(value, Seq) else show(value, limit=30)


class Vars:
    """Names with their values, each always in the same place. Functions that never run at the same time
    share a row."""
    full = True
    margin = False
    kind = "vars"

    def __init__(self, stage: Stage, theme: Theme, slots: list, changed: list, shown: list):
        self.stage, self.theme, self.changed, self.shown = stage, theme, changed, shown
        self.links = [s for s in slots if s.kind == "node"]      # only worth a mention while they are None
        slots = [s for s in slots if s.kind != "node"]
        running: dict = {}                       # function -> the steps it runs in, one bit each
        for i, step in enumerate(stage.run.steps):
            for layer in step.layers:
                running[layer.scope] = running.get(layer.scope, 0) | 1 << i
        self.lanes: list = []                    # [(steps, {function: [slots]})]
        for slot in slots:
            scopes = list(dict.fromkeys(k[0] for k in slot.keys))
            lane = next((lane for lane in self.lanes if any(s in lane[1] for s in scopes)), None) \
                or next((lane for lane in self.lanes if not any(lane[0] & running.get(s, 0) for s in scopes)
                         and (scopes[0][0] == "self") == (next(iter(lane[1]))[0] == "self")), None)
            if lane is None:
                lane = [0, {}]
                self.lanes.append(lane)
            for s in scopes:
                lane[0] |= running.get(s, 0)
            lane[1].setdefault(scopes[0], []).append(slot)
        self.lanes.sort(key=lambda lane: next(iter(lane[1]))[0] != "self")
        self.named = sum(1 for _, by_scope in self.lanes if next(iter(by_scope))[0] != "self") > 1 \
            or len({k[0] for s in slots for k in s.keys if k[0][0] != "self"}) > 1
        self.seen = -1
        self.w = self.h = 0

    def name_w(self) -> int:
        """Room that the names of functions need in front."""
        return max([width(s[0]) for _, by_scope in self.lanes for s in by_scope if s[0] != "self"] + [0]) if self.named else 0

    def fit(self, room: int, level: int, gutter: int = 0):
        self.gutter, self.cells, y, widest = gutter, {}, 0, 0
        space = 2 if level == 0 else 1
        self.label_y = []
        for _, by_scope in self.lanes:
            self.label_y.append(y)
            bottom = y
            for slots in by_scope.values():
                x, line = gutter, y
                for s in slots:
                    value_w = min(32, max([width(plain(v)) for v in s.history] + [1]) + 2)
                    size = s.widest + 1 + value_w
                    if x > gutter and x + size > room:
                        x, line = gutter, line + space
                    self.cells[s] = (x, line, value_w)
                    x += size + 3
                    widest = max(widest, x - 3)
                bottom = max(bottom, line)
            y = bottom + space
        self.links_y = y
        if self.links:
            widest, y = max(widest, gutter + 8 + sum(s.widest + 1 for s in self.links)), y + space
        self.w, self.h = min(widest, room), max(1, y - space + 1)

    def draw(self, c: Canvas, x: int, y: int, i: int, sprites: list):
        t, view = self.theme, self.stage.views[i]
        active = [layer.scope for layer in self.stage.run.steps[i].layers]
        for (_, by_scope), row in zip(self.lanes, self.label_y):
            scope = next((s for s in reversed(active) if s[0] != "self" and any(
                k in view for slots in by_scope.values() for slot in slots for k in slot.keys if k[0] == s)), None)
            if scope and self.named and self.gutter:
                c.put(x, y + row, clip(scope[0], self.gutter - 1), Style(t.muted, None, False, True))
        for s, (sx, sy, value_w) in self.cells.items():
            value = self.stage.value(s, i)
            if value is MISSING:
                continue
            at = c.put(x + sx, y + sy, self.stage.title(s, i), Style(t.name, None, True)) + 1
            c.put(at, y + sy, center(plain(value), value_w), t.new if s in self.changed[i] else t.tile)
        names = [self.stage.title(s, i) for s in self.links if self.stage.value(s, i) is None]
        names = [n for n in names if not any(n in missing(i) for missing in self.shown)]
        if names:
            fresh = any(s in self.changed[i] and self.stage.value(s, i) is None for s in self.links)
            at = c.put(x + self.gutter, y + self.links_y, " None ", t.new if fresh else t.tile)
            c.put(at + 1, y + self.links_y, "◄ " + ",".join(dict.fromkeys(names)), Style(t.spot, None, True))


class Search:
    """Searching a range of numbers that isn't a list: what is left of it, and where the middle is."""
    full = margin = True
    title = "possible"
    kind = "search"

    def __init__(self, stage: Stage, theme: Theme, scope, names: tuple):
        self.stage, self.theme, self.scope, self.names = stage, theme, scope, names
        self.found = [self._now(i) for i in range(len(stage.run.steps))]
        self.seen = sum(1 << i for i, now in enumerate(self.found) if now[0] is not None and now[2] is not None)
        self.first = (self.seen & -self.seen).bit_length() - 1
        numbers = [v for now in self.found for v in now if v is not None]
        self.lo, self.hi = (min(numbers), max(numbers)) if numbers else (0, 1)
        self.w = self.h = 0

    def _now(self, i):
        for layer in reversed(self.stage.run.steps[i].layers):
            if layer.scope == self.scope.key:
                return [v if is_int(v) else None for v in map(layer.vars.get, self.names)]
        return [None, None, None]

    def fit(self, room: int, level: int, gutter: int = 0):
        self.gutter = gutter
        span, space = max(1, self.hi - self.lo + 1), min(room - gutter - 12, 80)
        self.scale = min(6, max(1, space // span)) if span <= space else space / span
        self.w = min(room, gutter + int(span * self.scale) + 12)
        self.labels = [self._labels(i) for i in range(len(self.found))]
        self.h = 2 + max([row + 1 for labels in self.labels for *_, row in labels] + [1])

    def _at(self, n) -> int:
        return int((n - self.lo) * self.scale)

    def _labels(self, i) -> list:
        """[(x, name, text, row)] for the arrows under the range, stacked where they would overlap."""
        named: dict = {}
        for name, value in zip(self.names, self.found[i]):
            if value is not None:
                named.setdefault(value, []).append(name)
        out, ends = [], []
        for value in sorted(named):
            px, text = self._at(value) + (max(1, int(self.scale)) - 1) // 2, f"▲ {','.join(named[value])} = {value}"
            row = next((r for r, end in enumerate(ends) if px > end), len(ends))
            ends[row:row + 1] = [px + width(text)]
            out.append((px, named[value][0], text, row))
        return out

    def draw(self, c: Canvas, x: int, y: int, i: int, sprites: list):
        (lo, mid, hi), t = self.found[i], self.theme
        if lo is None or hi is None:
            return
        c.put(x, y + 1, self.title, Style(t.name, None, True))
        x, at = x + self.gutter, self._at
        one, end = max(1, int(self.scale)), at(self.hi) + max(1, int(self.scale))
        c.put(x, y, str(self.lo), Style(t.muted))
        c.put(x + end - width(str(self.hi)), y, str(self.hi), Style(t.muted))
        c.put(x, y + 1, " " * end, t.tile_off)
        if lo <= hi:
            c.put(x + at(lo), y + 1, " " * (at(hi) - at(lo) + one), t.range)
        if mid is not None:
            c.put(x + at(mid), y + 1, " " * one, t.here)
        for px, name, text, row in self.labels[i]:
            sprites.append(Sprite((id(self), name), x + px, y + 2 + row, text, Style(t.spot, None, True)))
