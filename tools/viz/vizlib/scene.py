"""The whole screen for one terminal size: what is being solved, what just happened, the code, the pictures."""

from __future__ import annotations

import re
from functools import lru_cache

from pygments.lexers import PythonLexer
from pygments.token import Comment, Keyword, Name, Number, Operator, String

from .canvas import Canvas, clip, width
from .code import header
from .linked import SHAPES
from .loader import Problem, outcome
from .recorder import Run
from .stage import Stage
from .story import Story, Teller, show_plain
from .strips import Search, Vars
from .theme import Style, Theme, readable
from .values import Ref, Seq, is_scalar, show
from .widgets import PICTURES, Array, Bits, Sprite, center

PAGE = 182                                   # on very wide terminals the page stays this wide, in the middle
SMALLEST = (50, 16)
CHIP = 8                                     # width of the labels in front of sentences
DIFFICULTY = {"Easy": "good", "Medium": "warn", "Hard": "bad"}
SHRINKING = (("map", "rows"), ("set", "queue", "heap", "stack"), ("vars",), ("bars", "bits"), ("array",), ("grid",),
             ("linked",))                        # what gets smaller first when there isn't enough room


def wrap(parts: list, w: int, limit: int = 99) -> list:
    """[(text, role)] -> lines of the same, broken at spaces."""
    words = []
    for text, role in parts:
        for n, piece in enumerate(text.split(" ")):
            if n:
                words.append((" ", role))
            if piece:
                words.append((piece, role))
    lines, line, used, start = [], [], 0, 0
    while start < len(words):
        end = start + 1                                  # pieces without a space between them stay together
        while end < len(words) and words[end][0] != " " and words[end - 1][0] != " ":
            end += 1
        group = words[start:end]
        size = sum(width(t) for t, _ in group)
        if used + size > w and line:
            lines.append(line)
            line, used = [], 0
            if group[0][0] == " ":
                start = end
                continue
        if size > w:
            group = [(clip("".join(t for t, _ in group), w), group[0][1])]
            size = width(group[0][0])
        line += group
        used += size
        start = end
    if line:
        lines.append(line)
    if len(lines) > limit:
        lines = lines[:limit]
        last = lines[-1]
        full = sum(width(t) for t, _ in last) >= w
        lines[-1] = (last[:-1] + [(last[-1][0][:-1] + "…", last[-1][1])]) if full else last + [("…", last[-1][1])]
    return lines


def wrap_code(parts: list, w: int, hang: int) -> list:
    """A line of code that is too long, broken at spaces; later rows are indented."""
    words: list = [[]]                                   # pieces without a space between them stay together
    for text, role in parts:
        for piece in re.findall(r"\s+|\S+", text):
            if piece.isspace():
                words += [[(piece, role)], []]
            else:
                words[-1].append((piece, role))
    rows, row, used = [], [], 0
    for word in [x for x in words if x]:
        size = sum(width(t) for t, _ in word)
        if size > w - hang:                              # too long even for a row of its own
            for text, role in word:
                for piece in re.findall(r"\w+[,.)\]:]*|\W", text):
                    if used + width(piece) > w:
                        rows.append(row)
                        row, used = [(" " * hang, "plain")], hang
                    row.append((piece, role))
                    used += width(piece)
            continue
        if used + size > w and row:
            rows.append(row)
            row, used = [(" " * hang, "plain")], hang
            if word[0][0].isspace():
                continue
        row = row + word
        used += size
    return rows + [row] if row else rows


class Show:
    """A recorded run with everything that doesn't depend on the size of the terminal."""

    def __init__(self, problem: Problem, run: Run, theme: Theme):
        self.problem, self.run, self.theme = problem, run, theme
        self.stage = stage = Stage(problem, run)
        self.outcome = outcome(problem, run.result, run.arguments)
        self.stories: list = [Teller(problem, run, m, self.outcome).tell() for m in stage.moments]
        self.marks = [stage.marks(i) for i in range(len(run.steps))]
        self.changed = [self._changed(i) for i in range(len(run.steps))]
        self.linked = [cls(stage, theme) for cls in SHAPES if cls.found(stage)]
        scopes = problem.program.scopes.values()
        searches = [Search(stage, theme, scope, names) for scope in scopes for names in scope.searches
                    if not any(p.var == names[0] for p in scope.pointers)]
        searches = [s for s in searches if s.seen]
        shown = {(s.scope.key, n) for s in searches for n in s.names}
        given, rest, answers, values = [], [], [], []
        for s in stage.slots:
            if s.kind == "hidden" or s in stage.overlays and s.kind == "set":
                continue                                  # already visible as colours on the grid
            if s.kind in PICTURES:
                widget = PICTURES[s.kind](stage, s, theme, self.marks)
                (given if s.given else answers if s.answer else rest).append(widget)
            elif s.kind == "value" and not self._is_pointer(s) and not set(s.keys) & shown \
                    or s.kind == "node" and any(v is None for v in s.history):
                values.append(s)
        shown_none = [w.missing for w in self.linked if hasattr(w, "missing")]
        pictures = given + rest + answers
        self._align([w for w in pictures if isinstance(w, Array)])
        rows = [w for w in pictures if isinstance(w, Bits)]
        for w in rows:
            w.share = max(other.own for other in rows if other.own <= w.own * 2)
        strip = [Vars(stage, theme, values, self.changed, shown_none)] if values else []
        rest = sorted(rest, key=lambda w: w.slot.first)
        boards = [w for w in rest if w.slot.kind == "grid"]
        order = self.linked + given + boards + searches + strip + [w for w in rest if w not in boards] + answers
        brief = [w for w in order if hasattr(w, "slot") and self._brief(w)]        # helpers that soon go away again
        self.widgets = [w for w in order if w not in brief] + brief
        self.code = self._highlight()

    def _brief(self, widget) -> bool:
        steps = len(self.run.steps) - widget.slot.first
        return (widget.seen >> widget.slot.first).bit_count() * 2 < steps

    @staticmethod
    def _align(arrays: list):
        """Lists of the same length usually belong together, position by position: give them equal boxes."""
        for a in arrays:
            together = [b for b in arrays if b.length == a.length]
            widths = [b.own_w for b in together]
            a.share = max(widths) if max(widths) <= min(widths) + 4 else 0
            a.before, a.after = max(b.before for b in together), max(b.after for b in together)

    def _changed(self, i: int) -> set:
        """Plain variables this step gave a different value."""
        step, out = self.run.steps[i], set()
        if i == 0 or step.kind == "call" or not step.layers:
            return out
        for layer in step.layers:
            was = next((b for b in step.before.layers if b.scope == layer.scope and b.call == layer.call), None)
            if was is None and layer is not step.layers[-1]:
                continue
            for name, value in layer.vars.items():
                if was is None or name not in was.vars or was.vars[name] != value:
                    slot = self.stage.by_key.get((layer.scope, ("self." if layer.scope[0] == "self" else "") + name))
                    if slot:
                        out.add(slot)
        return out

    def _is_pointer(self, slot) -> bool:
        """Is this variable always visible as a name under a box, so that it needn't be listed again?"""
        scope, name = self.problem.program.scopes.get(slot.keys[0][0]), slot.title
        for p in scope.pointers if scope else ():
            target = self.stage.slot(scope, p.container)
            if not target or target.kind != "array":
                continue
            if p.var is None:
                if p.label == name:
                    return True
            elif p.var == name:
                lengths = [v.total if isinstance(v, Seq) else len(v) for v in target.history if isinstance(v, (Seq, str))]
                if lengths and all(isinstance(v, int) and -1 <= v + p.offset <= max(lengths) for v in slot.history if v is not None):
                    return True
        return False

    def _highlight(self) -> dict:
        """{line number: [(text, role)]}"""
        lines: dict = {}
        n = 1
        for kind, text in PythonLexer(stripnl=False).get_tokens(self.problem.program.source):
            role = ("comment" if kind in Comment else "keyword" if kind in Keyword or kind in Operator.Word
                    else "string" if kind in String else "number" if kind in Number
                    else "name" if kind in Name.Function or kind in Name.Class or kind in Name.Decorator
                    else "builtin" if kind in Name.Builtin else "plain")
            for k, piece in enumerate(text.split("\n")):
                n += k > 0
                if piece:
                    lines.setdefault(n, []).append((piece, role))
        return lines

    def lines_of(self, i: int) -> tuple:
        """The lines of code a step is about."""
        step = self.run.steps[i]
        if step.vid is None:
            return (step.line, step.line) if step.line else (0, 0)
        return header(self.problem.program.nodes[step.vid])


class Scene:
    """A Show laid out for one terminal size."""

    def __init__(self, show_: Show, w: int, h: int):
        self.show, self.theme, self.w, self.h = show_, show_.theme, w, h
        self.problem, self.run, self.stage = show_.problem, show_.run, show_.stage
        self.too_small = w < SMALLEST[0] or h < SMALLEST[1]
        self.look = None
        if not self.too_small:
            self._layout()
        self._static = lru_cache(maxsize=64)(self._draw)

    # ── sizes ────────────────────────────────────────────────────────────────

    def _layout(self):
        w, h = self.w, self.h
        roomy = h >= 40
        longest = max([sum(width(t) for t, _ in parts) for n, parts in self.show.code.items()
                       if any(a <= n <= b for a, b in self.problem.shown)] + [20])
        self.stacked = w < 96
        page = min(w - 2, PAGE)
        self.code_w = page if self.stacked else min(longest + 9, int(page * 0.46))
        self.pic_w = page if self.stacked else min(page - self.code_w - 3, 112)
        self.page = page if self.stacked else self.code_w + 3 + self.pic_w
        self.x = max(1, (w - self.page) // 2)
        self.footer = 4 if roomy else 3 if h >= 26 else 2

        goal = self.problem.goal if h >= 24 else ""
        self.goal = wrap([(goal, "")], self.page, 2 if h >= 34 else 1) if goal else []
        self.io = 1 + len(self.goal) + int(roomy)
        self.header = self.io + 3
        self.body = self.header + int(roomy)
        body_h = h - self.body - self.footer

        text_w = self.pic_w - CHIP - 2
        most = (3, 3, 2) if h >= 34 else (2, 1, 1)
        self.limits = most
        self.story_h = max(len(self._sentences(s, text_w)) for s in self.show.stories)
        deep = any(len(s.calls) > 1 for s in self.run.steps)
        self.calls_h = 2 if deep else 0
        self.legend = self._legend_rows(2 if roomy else 1)
        self.legend_h = (len(self.legend) + int(roomy)) if self.legend else 0
        pic_h = body_h - self.story_h - 1 - self.calls_h - self.legend_h
        self.code = self._code_lines()
        if self.stacked:
            self.code_h = min(max(6, body_h // 3), len(self.code))
            pic_h -= self.code_h + 1
        else:
            self.code_h = min(body_h, len(self.code))
        self.past_h = 0 if self.stacked else max(0, body_h - self.code_h - 2)
        self.past_h = self.past_h if self.past_h >= 3 else 0
        self.pic_h = max(1, pic_h)
        self.places, self.used = self._arrange(self._sizes())
        self.scroll = self._scrolling([self._rows_of(i) for i in range(len(self.run.steps))], len(self.code), self.code_h)
        self.look = self._scrolling(self._focus(), self.used, self.pic_h) if self.used > self.pic_h else None

    def _sizes(self) -> dict:
        """How compact to draw each kind of picture: as roomy as the window allows."""
        levels = {kind: 0 for group in SHRINKING for kind in group}

        def fits(trial):
            return self._arrange(trial)[1] <= self.pic_h
        for level in (1, 2, 3):
            for group in SHRINKING:
                if fits(levels):
                    break
                levels.update(dict.fromkeys(group, level))
        for group in reversed(SHRINKING):                # some of that may not have been needed
            for lower in range(levels[group[0]]):
                trial = {**levels, **dict.fromkeys(group, lower)}
                if fits(trial):
                    levels = trial
                    break
        return levels

    def _arrange(self, levels: dict) -> tuple:
        """Put the pictures in rows; returns [(widget, x, y)] and the height they need."""
        widgets, level = self.show.widgets, min(levels.values())
        names = [w.slot.widest if hasattr(w, "slot") else width(w.title) for w in widgets if w.margin]
        names += [w.name_w() for w in widgets if isinstance(w, Vars)]
        gutter = min(16, max(names)) + 2 if names and max(names) else 0
        out, x, y, tallest, space = [], gutter, 0, 0, 0 if level >= 3 else 1
        groups: list = []                                # [(widget, x, y, w, h)] that others may share the place of
        for widget in widgets:
            margin = widget.margin or isinstance(widget, Vars)
            kind = getattr(getattr(widget, "slot", None), "kind", None)
            size = (self.pic_w if margin else self.pic_w - gutter, levels.get(kind or widget.kind, 0), gutter if margin else 0)
            if getattr(widget, "fitted", None) != size:
                widget.fit(*size)
                widget.fitted = size
            twin = next((g for g in groups if kind and g[0].slot.kind == kind and g[3] >= widget.w and g[4] >= widget.h
                         and not any(other.seen & widget.seen for other, ox, oy in out if (ox, oy) == (g[1], g[2]))), None)
            if twin:
                out.append((widget, twin[1], twin[2]))   # never on the screen at the same time
                continue
            if x > gutter and (widget.full or x + widget.w > self.pic_w):
                x, y, tallest = gutter, y + tallest + space, 0
            at = 0 if margin else x
            out.append((widget, at, y))
            if kind:
                groups.append((widget, at, y, widget.w, widget.h))
            tallest = max(tallest, widget.h)
            if widget.full:
                x, y, tallest = gutter, y + widget.h + space, 0
            else:
                x += widget.w + 4
        return out, y + tallest - (space if x == gutter else 0)

    def _focus(self) -> list:
        """For pictures that don't fit on the screen: the rows each step is about."""
        out, last = [], (0, 0)
        for i in range(len(self.run.steps)):
            rows = []
            for widget, _, y in self.places:
                slot = getattr(widget, "slot", None)
                marks = self.show.marks[i].get(slot) if slot else None
                if marks and (marks.reads or marks.writes):
                    rows.append((y, y + widget.h - 1))
            if rows:
                last = min(rows, key=lambda r: abs(r[0] - last[0]))
            out.append(last)
        return out

    def _legend(self) -> list:
        t, marks = self.theme, [m for step in self.show.marks for m in step.values()]
        out = []
        if any(m.reads for m in marks):
            out.append((t.read, "looked at"))
        if any(m.writes for m in marks) or any(self.show.changed):
            out.append((t.new, "just changed"))
        for text in dict.fromkeys(m.region[3] for m in marks if m.region):
            out.append((t.range, text))
        named = {text: number for m in marks for number, text in m.tints.values()}
        for text, number in named.items():
            out.append((t.tints[number % len(t.tints)], f"in {text}"))
        for widget in self.show.linked:
            out += widget.meanings()
        return out

    def _legend_rows(self, most: int) -> list:
        """The legend on at most this many lines. If that isn't enough, the meanings every problem has go first."""
        items = self._legend()
        while True:
            rows, used = [[]], 0
            for style, text in items:
                size = width(text) + (0 if self._bare(style, text) else 3)
                if rows[-1] and used + size > self.pic_w:
                    rows, used = rows + [[]], 0
                rows[-1].append((style, text))
                used += size + 3
            if len(rows) <= most or len(items) < 2:
                return [row for row in rows[:most] if row]
            items = items[1:]

    @staticmethod
    def _bare(style, text: str) -> bool:
        """A sign that explains itself, without a coloured box in front of it."""
        return text.startswith("↑") or style.bg is None

    # ── code ─────────────────────────────────────────────────────────────────

    def _code_lines(self) -> list:
        """[(line number, is it the first row of that line?, [(text, role)])] with long lines wrapped."""
        out, room = [], self.code_w - 7
        for k, (first, last) in enumerate(self.problem.shown):
            if k:
                out.append((0, False, []))
            for n in range(first, last + 1):
                parts = self.show.code.get(n, [])
                text = "".join(t for t, _ in parts)
                if width(text) <= room:
                    out.append((n, True, parts))
                    continue
                indent = len(text) - len(text.lstrip())
                hang = indent + 4 if room - indent >= 30 else indent + 2
                for m, row in enumerate(wrap_code(parts, room, min(hang, room // 2))):
                    out.append((n, m == 0, row))
        return out

    def _rows_of(self, i: int) -> tuple | None:
        """Which rows of the code panel a step is about."""
        first, last = self.show.lines_of(i)
        rows = [row for row, (n, _, _) in enumerate(self.code) if first <= n <= last and n]
        return (rows[0], rows[-1]) if rows else None

    @staticmethod
    def _scrolling(wanted: list, total: int, seen: int) -> list:
        """The first row to show in each step. It only moves when what matters would leave the view."""
        out, top = [], 0
        margin = min(3, seen // 4)
        for rows in wanted:
            if rows and total > seen and (rows[0] - margin < top or rows[1] + margin >= top + seen):
                top = max(0, min(rows[0] - seen // 3, total - seen))
            out.append(top)
        return out

    # ── drawing ──────────────────────────────────────────────────────────────

    def canvas(self, i: int, t: float = 1.0, status: tuple | None = None) -> Canvas:
        """Step i. With t below 1, pointers and nodes are still on their way from where they were in step i - 1."""
        if self.too_small:
            c = Canvas(self.w, self.h)
            for y, text in enumerate(("Please make the window larger:", f"at least {SMALLEST[0]} × {SMALLEST[1]},", f"it is {self.w} × {self.h} now")):
                c.put(0, y, clip(text, self.w), Style(self.theme.title, None, True))
            return c
        base, sprites = self._static(i)
        c = Canvas(0, 0)
        c.w, c.h, c.cells = base.w, base.h, [row[:] for row in base.cells]
        before = {s.key: s for s in self._static(i - 1)[1]} if t < 1 and i else {}
        for s in sprites:
            x, y, old = s.x, s.y, before.get(s.key)
            if old and (old.x, old.y) != (s.x, s.y):
                x, y = round(old.x + (s.x - old.x) * t), round(old.y + (s.y - old.y) * t)
            c.put(x, y, s.text, s.style)
        self._footer(c, i, status)
        return c

    def moves(self, i: int) -> bool:
        """Does anything glide between step i - 1 and step i?"""
        if i == 0 or self.too_small:
            return False
        before = {s.key: (s.x, s.y) for s in self._static(i - 1)[1]}
        return any(before.get(s.key, (s.x, s.y)) != (s.x, s.y) for s in self._static(i)[1])

    def _draw(self, i: int) -> tuple:
        c, sprites = Canvas(self.w, self.h), []
        self._header(c, i)
        x, y = self.x, self.body
        if self.stacked:
            y = self._narration(c, x, y, i)
            self._pictures(c, x, y, i, sprites)
            self._code(c, x, self.h - self.footer - self.code_h, i)
        else:
            self._code(c, x, y, i)
            if self.past_h:
                self._past(c, x, y + self.code_h + 1, i)
            x += self.code_w + 3
            y = self._narration(c, x, y, i)
            self._pictures(c, x, y, i, sprites)
        return c, sprites

    def _chip(self, c, x, y, text, style):
        c.put(x, y, center(text, CHIP), style)

    def _role(self, role: str) -> Style:
        t = self.theme
        return {"name": Style(t.name, None, True), "code": Style(t.name, None, True), "value": Style(t.value, None, True),
                "good": Style(t.good, None, True), "bad": Style(t.bad, None, True), "muted": Style(t.muted),
                "why": Style(t.muted, None, False, True)}.get(role, Style(t.text))

    def _header(self, c, i):
        t, p, x = self.theme, self.problem, self.x
        at = c.put(x, 0, p.title, Style(t.title, None, True))
        if p.difficulty:
            c.put(at + 2, 0, p.difficulty, Style(getattr(t, DIFFICULTY[p.difficulty]), None, True))
        notes = []
        if p.solution_count > 1:
            notes.append(f"solution {p.solution_no} of {p.solution_count}" + (f": {p.solution_name}" if p.solution_name else ""))
        notes.append(f"example {p.example_no} of {p.example_count}" if p.example_no else "your own input")
        note = clip("   ".join(notes), max(10, self.page - width(p.title) - 14))
        c.put(x + self.page - width(note), 0, note, Style(t.muted))
        for n, line in enumerate(self.goal):
            c.put(x, 1 + n, "".join(s for s, _ in line), Style(t.muted))
        if p.design:
            self._turns(c, x, self.io, i)
        else:
            self._chip(c, x, self.io, "INPUT", t.tags["start"])
            names = [f"{k} = " if not k.startswith("#") else "" for k in p.values]
            texts = [show_plain(v) for v in p.values.values()]
            room = self.page - CHIP - 1 - sum(width(n) for n in names) - 3 * (len(names) - 1)
            while sum(map(width, texts)) > room and max(map(width, texts)) > 8:     # shorten the longest
                n = max(range(len(texts)), key=lambda n: width(texts[n]))
                texts[n] = texts[n].removesuffix("…")[:-1] + "…"
            at = x + CHIP + 1
            for name, text in zip(names, texts):
                at = c.spans(at, self.io, [(name, self._role("name")), (text, self._role("value"))], x + self.page - at) + 3
            self._output(c, x, self.io + 1, i)
        c.put(x, self.header - 1, "─" * self.page, Style(t.faint))

    def _finished(self, i) -> bool:
        steps = self.run.steps
        return steps[i].kind == "done" or i == len(steps) - 2 and steps[-1].kind == "done"

    def _output(self, c, x, y, i):
        t, p, got = self.theme, self.problem, self.show.outcome
        known = self._finished(i)
        right = got.verdict in ("match", "reordered", "another")
        self._chip(c, x, y, "OUTPUT", (t.yes if right else t.here if got.verdict == "unknown" else t.no) if known else t.tile)
        x += CHIP + 1
        if known:
            value = show(self.run.value, self.run.steps[-1].nodes, 60) if not got.where and is_scalar(self.run.value) else show_plain(got.value)
            at = c.put(x, y, clip(value, self.page - 40), Style(t.value, None, True))
            words = {"match": "✓ matches the example", "reordered": "✓ matches the example, in another order",
                     "another": "✓ a different valid answer", "differs": f"✗ the example says {p.expected_text}"}.get(got.verdict)
            if words:
                c.put(at + 3, y, clip(words, self.x + self.page - at - 3), Style(t.good if right else t.bad, None, True))
            elif got.start:
                c.put(at + 3, y, clip(f"{got.start[0]} starts with {show_plain(got.start[1])}", self.x + self.page - at - 3),
                      Style(t.muted))
            return
        at = c.put(x, y, "?", Style(t.text, None, True))
        if p.expected_text:
            c.put(at + 3, y, clip(f"expected {p.expected_text}", self.x + self.page - at - 3), Style(t.muted))

    def _turns(self, c, x, y, i):
        """A class-design example: its calls in a row, with the answers under them."""
        t, p, step = self.theme, self.problem, self.run.steps[i]
        self._chip(c, x, y, "CALLS", t.tags["start"])
        self._chip(c, x, y + 1, "OUTPUT", t.tile)
        calls = [f"{name}({', '.join(show_plain(a) for a in args)})" for name, args in p.calls]
        last = step.kind == "return" and len(step.calls) == 1 or step.kind == "done"
        answers, good = [], []
        for n, answer in enumerate(self.run.answers):
            expected = p.expected[n] if p.has_expected and n < len(p.expected) else answer
            fine = answer == expected
            answers.append(("–" if answer is None and expected is None else show_plain(answer)) + ("" if fine else " ✗"))
            good.append(None if answers[-1] == "–" else fine or self.show.outcome.verdict == "another")
        sizes = [max(width(a), width(b)) + 2 for a, b in zip(calls, answers + [""] * len(calls))]
        room, left = self.page - CHIP - 1, x + CHIP + 1
        first = 0
        while first < step.turn and sum(sizes[first:step.turn + 2]) > room - 4:
            first += 1
        at = left
        if first:
            at = c.put(at, y, "… ", Style(t.muted))
        for n in range(first, len(calls)):
            if at + sizes[n] > left + room:
                c.put(at, y, "…", Style(t.muted))
                break
            now = n == step.turn and step.kind != "done"
            c.put(at, y, f" {calls[n]} " if now else f" {calls[n]}", t.tags["call"] if now else Style(t.text if n <= step.turn else t.muted))
            if n < len(answers) and (n < step.turn or n == step.turn and last):
                c.put(at + 1, y + 1, answers[n], Style(t.muted if good[n] is None else t.good if good[n] else t.bad, None, True))
            at += sizes[n]

    def _sentences(self, story: Story, room: int) -> list:
        """[(what kind of line, [(text, role)])] of a step's narration."""
        title, detail, why = self.limits
        parts = list(story.detail)
        if story.then:
            parts += [("   ", "")] if parts else []
            parts += [(story.then, "good")] if story.mood == "return" else [("→ ", ""), (story.then, "")]
        return [("title", line) for line in wrap(story.title, room, title)] \
            + [("detail", line) for line in wrap(parts, room, detail)] \
            + [("why", line) for line in (wrap([(story.why, "why")], room, why) if story.why else [])]

    def _narration(self, c, x, y, i) -> int:
        t, story = self.theme, self.show.stories[i]
        self._chip(c, x, y, story.tag, t.tags[story.mood])
        answered = story.answer is None
        for n, (kind, line) in enumerate(self._sentences(story, self.pic_w - CHIP - 2)):
            if kind == "detail" and not answered:
                self._chip(c, x, y + n, "YES" if story.answer else "NO", t.yes if story.answer else t.no)
                answered = True
            at = x + CHIP + 2
            for text, role in line:
                style = self._role(role)
                at = c.put(at, y + n, text, style._replace(bold=True) if kind == "title" else style)
        y += self.story_h
        c.put(x, y, "─" * self.pic_w, Style(t.faint))
        return y + 1

    def _past(self, c, x, y, i):
        """The sentences of earlier steps, so nothing is lost by looking away for a moment."""
        t, rows = self.theme, self.past_h
        c.put(x, y, "SO FAR" if i else "", Style(t.muted, None, True))
        half = max(1, rows // 2)                          # fill the rows, then move up by half: calmer than every step
        first = 0 if i <= rows else (i - rows + half - 1) // half * half
        depths = [max(0, len(self.run.steps[n].calls) - 1) for n in range(first, i)]
        base = min(depths, default=0)
        for row, n in enumerate(range(first, i)):
            story, indent = self.show.stories[n], min(8, (depths[row] - base) * 2)
            at = c.put(x, y + 1 + row, f"{n + 1:>5}", Style(t.code["gutter"])) + 1
            c.put(at, y + 1 + row, story.tag, Style(readable(t.tags[story.mood].bg, t.bg, 4.5), None, True))
            end = x + self.code_w
            if story.answer is not None:
                word = "YES" if story.answer else "NO"
                end -= 4
                c.put(end + 1 + (3 - len(word)), y + 1 + row, word, Style(t.good if story.answer else t.bad, None, True))
            text = "".join(s for s, _ in story.title)
            c.put(at + 7 + indent, y + 1 + row, clip(text, end - at - 7 - indent), Style(t.muted))

    def _pictures(self, c, x, y, i, sprites):
        t = self.theme
        if self.calls_h:
            self._calls(c, x, y, i)
            y += self.calls_h
        bottom, top = y + self.pic_h, self.look[i] if self.look else 0
        area, mine = Canvas(self.pic_w, max(self.used, self.pic_h)), []
        for widget, wx, wy in self.places:
            if widget.seen >> i & 1:
                widget.draw(area, wx, wy, i, mine)
        area.cells = area.cells[top:top + self.pic_h]
        c.blit(area, x, y)
        sprites += [Sprite(s.key, x + s.x, y + s.y - top, s.text, s.style) for s in mine
                    if 0 <= s.y - top < self.pic_h and s.x < self.pic_w]
        if top:
            c.put(x + self.pic_w - 8, y, " ↑ more ", Style(t.muted, None, True))
        if self.used > top + self.pic_h:
            c.put(x + self.pic_w - 8, bottom - 1, " ↓ more ", Style(t.muted, None, True))
        for row, items in enumerate(self.legend):
            at, line = x, bottom + self.legend_h - len(self.legend) + row
            for style, text in items:
                if self._bare(style, text):
                    at, text = c.put(at, line, text[0], style), text[1:]
                else:
                    at = c.put(at, line, "a " if text.startswith("a word") or style == t.tile_off else "  ", style) + 1
                at = c.put(at, line, text, Style(t.muted)) + 3

    def _calls(self, c, x, y, i):
        """The calls that are still running, outermost first."""
        t, step = self.theme, self.run.steps[i]
        if not step.calls:
            return
        texts = []
        for call in step.calls:
            args = [show(v, step.nodes, 14) for v in call.args.values()
                    if is_scalar(v) and not (isinstance(v, str) and len(v) > 12) or isinstance(v, Ref)]
            texts.append(f"{call.scope[0]}({', '.join(args)})")
        room = self.pic_w - 7
        first = len(texts) - 1
        used = width(texts[-1]) + 2
        while first and used + width(texts[first - 1]) + 3 <= room - 3:
            first -= 1
            used += width(texts[first]) + 3
        at = c.put(x, y, "calls ", Style(t.muted, None, False, True))
        if first:
            at = c.put(at, y, "… ", Style(t.muted))
        for n in range(first, len(texts)):
            if n > first or first:
                at = c.put(at, y, " › " if n > first else "› ", Style(t.muted))
            at = c.put(at, y, f" {clip(texts[n], room)} " if n == len(texts) - 1 else texts[n],
                       t.tags["call"] if n == len(texts) - 1 else Style(t.text))

    def _code(self, c, x, y, i):
        t = self.theme
        first, last = self.show.lines_of(i)
        story, crashed = self.show.stories[i], self.run.steps[i].kind == "error"
        c.fill(x, y, self.code_w, self.code_h, Style(None, t.surface))
        room = None
        for row in range(self.code_h):
            k = row + self.scroll[i]
            n, start, parts = self.code[k]
            active = first <= n <= last and n > 0
            if active:
                c.put(x, y + row, " " * self.code_w, Style(None, t.line_bg))
            if start:
                c.put(x + 2, y + row, f"{n:>3}", Style(t.line_spot if active else t.code["gutter"], None, active))
            if active and n == first and start:
                c.put(x, y + row, "❯", Style(t.line_bad if crashed else t.line_spot, None, True))
            at = x + 6
            for text, role in parts:
                colour = t.code[role]
                at = c.put(at, y + row, text, Style(readable(colour, t.line_bg, 4.5) if active else colour, None,
                                                    role == "keyword" or active, role == "comment"))
            if active and at + 5 <= x + self.code_w:
                room = row
        if story.answer is not None and room is not None:     # on the last of its rows that has space
            answer = " YES " if story.answer else " NO "
            c.put(x + self.code_w - len(answer), y + room, answer, t.yes if story.answer else t.no)
        if self.scroll[i]:
            c.put(x + self.code_w - 2, y, "↑", Style(t.muted, t.surface))
        if self.scroll[i] + self.code_h < len(self.code):
            c.put(x + self.code_w - 2, y + self.code_h - 1, "↓", Style(t.muted, t.surface))

    def _footer(self, c, i, status):
        """status: (is it playing?, how fast, a message to show in place of the keys)"""
        t, x, p, total = self.theme, self.x, self.problem, len(self.run.steps)
        y = self.h - self.footer + (1 if self.footer >= 3 else 0)
        playing, speed, note = status or (None, "", "")
        last, at = i == total - 1, x
        if playing is not None:
            word, style = ("PLAYING", t.yes) if playing else ("FINISHED", t.yes) if last else ("PAUSED", t.here)
            at = c.put(at, y, center(word, 10), style) + 1
        at = c.put(at, y, f" step {i + 1} of {total} ", Style(t.title, None, True)) + 1
        end = x + self.page - width(speed) - (1 if speed else 0)
        bar = max(4, end - at - 1)
        done = round(bar * (i + 1) / total)
        c.put(at, y, "━" * done, Style(t.spot, None, True))
        c.put(at + done, y, "━" * (bar - done), Style(t.faint))
        if speed:
            c.put(end, y, speed, Style(t.title, None, True))
        if status is None:
            return
        at, y = x, self.h - 1
        if note:
            c.put(at, y, clip(note, self.page), Style(t.warn, None, True))
            return
        keys = [(0, "space", "pause " if playing else "replay" if last else "play  "), (0, "← →", "step"),
                (4, "↑ ↓", "same line"), (3, "+ -", "speed"), (1, "x", "next example"), (2, "s", "next solution"),
                (5, "r", "restart"), (6, "e", "end"), (0, "q", "quit")]
        keys = [k for k in keys if (k[1] != "x" or p.example_count > (p.example_no > 0)) and (k[1] != "s" or p.solution_count > 1)]
        while sum(width(key) + width(text) + 6 for _, key, text in keys) - 3 > self.page and max(keys)[0]:
            keys.remove(max(keys))                       # the least important ones go first
        for _, key, text in keys:
            at = c.put(at, y, f" {key} ", t.key)
            at = c.put(at + 1, y, text, Style(t.text)) + 3
