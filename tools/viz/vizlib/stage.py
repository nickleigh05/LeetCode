"""Decides what to draw for a run: which variable becomes which picture, and what is marked in each step."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .code import Program
from .loader import Problem
from .moment import MISSING, Moment
from .recorder import Run, Step
from .values import Map, Obj, Other, Ref, Seq, is_int, is_number, is_scalar

HEIGHTS = re.compile(r"^(heights?|bars?|prices?|elevations?|buildings?|walls?|towers?|histogram)$", re.I)


@dataclass(eq=False)
class Slot:
    """One thing on the screen. Several variables can be the same thing: a list and a parameter it is passed as."""
    keys: list                               # [(scope, name), ...]
    kind: str = ""                           # which picture (see Stage._kind)
    history: list = field(default_factory=list)   # every different value it had, in order
    given: bool = False                      # part of the example's input
    constant: bool = False
    answer: bool = False                     # what the solution returns
    seen: int = 0                            # the steps it exists in, one bit each
    first: int = 0                           # the first of them

    @property
    def title(self) -> str:
        return self.keys[0][1]

    @property
    def names(self) -> set:
        return {k[1].removeprefix("self.") for k in self.keys}

    @property
    def widest(self) -> int:
        return max(len(k[1]) for k in self.keys)


@dataclass
class Marks:
    """What to point out in one slot."""
    reads: set = field(default_factory=set)      # paths this step looked at: (2,) or (row, column) or (key,)
    writes: set = field(default_factory=set)     # paths this step wrote or changed
    pointers: list = field(default_factory=list)   # [(axis, position, label)]
    region: tuple | None = None                  # (first, last, is everything outside ruled out?, what to call it)
    tints: dict = field(default_factory=dict)    # {path: (number, what it means)}
    labels: dict = field(default_factory=dict)   # {axis: [text per position]} to show instead of numbers


def is_pair(v) -> bool:
    return isinstance(v, Seq) and len(v.items) >= 2 and is_int(v.items[0]) and is_int(v.items[1])


def family(v) -> str:
    """Values that could be two states of one variable have the same family."""
    return "none" if v is None else "seq" if isinstance(v, (Seq, Map)) else "text" if isinstance(v, str) else "other"


class Stage:
    def __init__(self, problem: Problem, run: Run):
        self.problem, self.run, self.program = problem, run, problem.program
        self.moments = [Moment(self.program, run, i) for i in range(len(run.steps))]
        self.views = [self._view(s) for s in run.steps]
        self.slots = self._collect()
        self.by_key = {k: s for s in self.slots for k in s.keys}
        for slot in self.slots:
            slot.kind = self._kind(slot)
        self._overlays()
        self.behaviour: dict = {}                # (function, span) -> how its region moves

    # ── which variables there are ────────────────────────────────────────────

    def _view(self, step: Step) -> dict:
        """{(scope, name): value} of everything visible in a step. A loop's variables go when the loop does."""
        out = {}
        for layer in step.layers:
            scope = self.program.scopes.get(layer.scope)
            prefix = "self." if layer.scope[0] == "self" else ""
            for name, value in layer.vars.items():
                if scope and name in scope.temporary and not scope.temporary[name] & set(layer.loops):
                    continue
                if isinstance(value, Obj):
                    out.update({(layer.scope, f"{prefix}{name}.{k}"): v for k, v in value.fields})
                elif name == "self":
                    out[(layer.scope, "self")] = value
                else:
                    out[(layer.scope, prefix + name)] = value
        return out

    def _collect(self) -> list:
        order: dict = {}                         # key -> [first step, the steps it exists in, its first real value]
        same, different = set(), set()           # pairs of variables that are / aren't one object
        last = None
        for i, view in enumerate(self.views):
            for key, value in view.items():
                found = order.setdefault(key, [i, 0, None])
                found[1] |= 1 << i
                if found[2] is None:
                    found[2] = value
            items = [(k, v) for k, v in view.items() if v is not None and not isinstance(v, (Ref, Other))]
            if items == last:
                continue
            last = items
            for n, (a, x) in enumerate(items):
                for b, y in items[n + 1:]:
                    if a[0] == b[0] or (a, b) in different:
                        continue
                    if isinstance(x, (Seq, Map)) and isinstance(y, (Seq, Map)):
                        one = x.oid == y.oid and x.oid != 0
                    elif is_scalar(x) and is_scalar(y):
                        one = x == y and type(x) is type(y) and (a[1] == b[1] or isinstance(x, str) and len(x) > 1)
                    else:
                        continue
                    (same if one else different).add((a, b))
        keys = list(order)
        for n, a in enumerate(keys):             # the same name in functions that never run together
            for b in keys[n + 1:]:
                if a[1] == b[1] and a[0] != b[0] and not order[a][1] & order[b][1] \
                        and family(order[a][2]) == family(order[b][2]):
                    same.add((a, b))
        home = {k: k for k in order}

        def root(k):
            while home[k] != k:
                k = home[k]
            return k
        for a, b in sorted(same, key=lambda p: (keys.index(p[0]), keys.index(p[1]))):
            if (a, b) not in different and root(a) != root(b):
                members = [k for k in keys if root(k) in (root(a), root(b))]
                if not any((x, y) in different or (y, x) in different for x in members for y in members):
                    home[root(b)] = root(a)
        entry = self.problem.calls[0]
        params = set(entry[1]) if isinstance(entry[1], dict) else set()
        answers = set(self.program.returned(self.problem.entry))
        slots: dict = {}
        for key in order:
            slot = slots.setdefault(root(key), Slot([]))
            slot.keys.append(key)
            slot.seen |= order[key][1]
            own = key[0][0] == self.problem.entry
            slot.given |= own and key[1] in params
            slot.answer |= own and key[1] in answers
            slot.constant |= key[1].removeprefix("self.") in self.program.constants
        for slot in slots.values():
            slot.first = (slot.seen & -slot.seen).bit_length() - 1
            for view in self.views:
                value = self._find(slot, view)
                if value is not MISSING and (not slot.history or slot.history[-1] is not value
                                             and slot.history[-1] != value):
                    slot.history.append(value)
        return list(slots.values())

    @staticmethod
    def _find(slot: Slot, view: dict):
        for key in reversed(slot.keys):
            if key in view:
                return view[key]
        return MISSING

    def value(self, slot: Slot, i: int):
        return self._find(slot, self.views[i])

    def title(self, slot: Slot, i: int) -> str:
        """What the running function calls it."""
        return next((k[1] for k in reversed(slot.keys) if k in self.views[i]), slot.title)

    def slot(self, scope, name: str) -> Slot | None:
        """The slot of a variable as a function sees it."""
        owner = self.program.owner(scope, name)
        return self.by_key.get((owner, ("self." if owner[0] == "self" else "") + name))

    # ── which picture each one gets ──────────────────────────────────────────

    def _kind(self, slot: Slot) -> str:
        values = [v for v in slot.history if v is not None]
        names, p = slot.names, self.program
        seqs = [v for v in values if isinstance(v, Seq)]
        if any(isinstance(v, Map) for v in values):
            return "map"
        if seqs:
            return self._kind_of_list(slot, seqs, names, p)
        if any(isinstance(v, str) for v in values):
            longest = max(len(v) for v in values if isinstance(v, str))
            walked = names & p.indexed or any(q.container in names for s in p.scopes.values() for q in s.pointers)
            return "array" if walked and longest > 1 else "value"
        if any(isinstance(v, Ref) for v in values) or not values and self.run.steps[0].nodes:
            return "node"
        if names & p.bits and all(is_int(v) for v in values) and (len(values) > 1 or slot.given or values[0] < 1 << 30):
            return "bits"                        # but not a mask like 0xFFFFFFFF
        return "value"

    def _kind_of_list(self, slot, seqs, names, p) -> str:
        items = [x for v in seqs for x in v.items]
        if names & p.heaps:
            return "heap"
        if names & p.stacks:
            return "stack"
        if names & p.queues or any(v.kind == "deque" for v in seqs):
            return "queue"
        if any(v.kind == "set" for v in seqs):
            return "set"
        small = max(v.total for v in seqs) <= (3 if slot.given else 5) and all(is_scalar(x) for x in items)
        walked = any(q.container in names for s in p.scopes.values() for q in s.pointers)
        if small and names & p.fields and not (slot.given and walked) or not slot.given \
                and max(v.total for v in seqs) <= 5 and all(v.kind == "tuple" for v in seqs) and not names & p.indexed:
            return "value"                       # edge = [2, 1, 1], taken apart by position
        inner = [x for x in items if isinstance(x, (Seq, Map))]
        if inner and len(inner) == len(items):
            if self._intervals(inner):
                return "bars"
            if names & p.buckets or any(isinstance(x, Map) or x.kind == "set" for x in inner) \
                    or any(isinstance(y, str) and len(y) > 1 for x in inner if isinstance(x, Seq) for y in x.items):
                return "rows"
            even = all(len({r.total for r in v.items}) <= 1 for v in seqs)
            if even and all(x.kind == "list" for x in inner) and (
                    names & p.grids or slot.given and inner[0].total > 2 and not names & p.records):
                return "grid"
            if slot.constant:
                return "hidden"                  # a table of directions and the like
        return "array"

    def _intervals(self, rows: list) -> bool:
        return all(isinstance(r, Seq) and r.kind == "list" and r.total == 2 and is_number(r.items[0])
                   and is_number(r.items[1]) and r.items[0] <= r.items[1] for r in rows) \
            and "interval" in (self.problem.goal + " ".join(self.problem.values)).lower()

    def is_heights(self, slot: Slot) -> bool:
        """Numbers that are heights of something: worth drawing as bars."""
        numbers = [x for v in slot.history if isinstance(v, Seq) for x in v.items]
        return slot.given and bool(numbers) and any(HEIGHTS.match(n) for n in slot.names) \
            and all(is_int(x) and x >= 0 for x in numbers) and max(numbers) >= 2

    def _overlays(self):
        """Sets and queues of (row, column) are drawn on the grid they belong to."""
        self.overlays: dict = {}                 # slot of positions -> slot of the grid
        grids = [s for s in self.slots if s.kind == "grid"]
        if grids:
            shape = [v for v in grids[0].history if isinstance(v, Seq) and v.items][0]
            height, width = shape.total, shape.items[0].total
            for slot in self.slots:
                if slot.kind not in ("set", "queue", "stack", "map"):
                    continue
                cells = [x for v in slot.history if isinstance(v, (Seq, Map))
                         for x in ([k for k, _ in v.items] if isinstance(v, Map) else v.items)]
                if cells and all(is_pair(x) and 0 <= x.items[0] < height and 0 <= x.items[1] < width for x in cells):
                    self.overlays[slot] = grids[0]
        for name, other in self.program.positions.items():      # a stack of positions in an array
            for slot in self.slots:
                if name in slot.names and slot.kind in ("stack", "queue"):
                    target = next((s for s in self.slots if other in s.names and s.kind == "array"), None)
                    if target:
                        self.overlays[slot] = target

    # ── what is marked in a step ─────────────────────────────────────────────

    def marks(self, i: int) -> dict:
        """{slot: Marks}"""
        moment, step = self.moments[i], self.run.steps[i]
        out: dict = {}

        def at(slot) -> Marks:
            return out.setdefault(slot, Marks())

        if moment.scope:
            for found, where in ((moment.reads, "reads"), (moment.writes, "writes")):
                for name, path in found:
                    slot = self.slot(moment.scope, name)
                    if slot:
                        getattr(at(slot), where).add(path)
        if i:
            for slot in self.slots:
                at(slot).writes |= self.changes(slot, self.value(slot, i - 1), self.value(slot, i))
        done: set = set()                        # (slot, axis) marked by a function further in
        for layer in reversed(step.layers):
            scope = self.program.scopes.get(layer.scope)
            if scope and step.kind != "done":
                done |= self._point(step, i, layer, scope, at, done)
        for slot, target in self.overlays.items():
            held = self.value(slot, i)
            if isinstance(held, (Seq, Map)):
                tint = (list(self.overlays).index(slot), slot.title)
                for x in held.items if isinstance(held, Seq) else [k for k, _ in held.items]:
                    if target.kind == "grid":
                        at(target).tints[(x.items[0], x.items[1])] = tint
                    elif is_int(x):
                        at(target).tints[(x,)] = tint
        self._labels(at)
        return out

    def _point(self, step, i, layer, scope, at, done) -> set:
        """Pointers and regions of one running function."""
        found = set()
        for p in scope.pointers:
            slot = self.slot(scope, p.container)
            held = self.value(slot, i) if slot else MISSING
            if not isinstance(held, (Seq, str)) or (slot, p.axis) in done:
                continue
            if p.loop is not None:
                if p.loop not in layer.loops or step.kind == "end" and p.loop == step.vid:
                    continue
                total = held.total if isinstance(held, Seq) else len(held)
                position = layer.loops[p.loop][0] + p.offset
                position = total - 1 - position if p.backwards else position
            else:
                position = self._variable(layer, scope, p.var, i)
                if not is_int(position):
                    continue
                position += p.offset
                if p.offset and position < 0:
                    continue                         # i - 1 in the first round is nowhere
            found.add((slot, p.axis))
            if (p.axis, position, p.label) not in at(slot).pointers:
                at(slot).pointers.append((p.axis, position, p.label))
        for span in scope.spans:
            slot = self.slot(scope, span.container)
            lo, hi = self._variable(layer, scope, span.lo, i), self._variable(layer, scope, span.hi, i)
            if not slot or (slot, span.axis) in done or span.axis or not is_int(lo) or not is_int(hi):
                continue
            closing, flipped = self._behaviour(span, scope)
            names = (span.hi, span.lo) if flipped else (span.lo, span.hi)
            lo, hi = (hi, lo) if flipped else (lo, hi)
            if not (span.open and lo >= hi):     # lo == hi: the search is over
                at(slot).region = (lo, hi - 1 if span.open else hi, closing, f"{names[0]} to {names[1]}")
        return found

    def _variable(self, layer, scope, name, i):
        slot = self.slot(scope, name)
        if name in layer.vars:
            return layer.vars[name] if (layer.scope, name) in self.views[i] else MISSING
        return self.value(slot, i) if slot else MISSING

    @staticmethod
    def changes(slot: Slot, old, new) -> set:
        """Paths whose value is different from one step earlier."""
        if isinstance(new, Map) and isinstance(old, Map) and old.oid == new.oid:
            if old is new:
                return set()
            before, out = dict(old.items), set()
            for k, v in new.items:
                if k not in before or before[k] != v:
                    out |= {(k, *p) for p in Stage.changes(slot, before.get(k), v)} or {(k,)}
            return out
        if not isinstance(new, Seq) or not isinstance(old, Seq) or old.oid != new.oid or old is new:
            return set()
        if new.kind == "set":
            return {(x,) for x in new.items if x not in old.items}
        a, b = old.items, new.items
        if new.kind == "deque" and a[1:] == b[:len(a) - 1] and len(b) <= len(a):
            return set()                         # the front left, everything moved up
        if len(b) > len(a) and b[len(b) - len(a):] == a:
            return {(n,) for n in range(len(b) - len(a))}             # added at the front
        out = set()
        for n, x in enumerate(b):
            y = a[n] if n < len(a) else MISSING
            if x == y:
                continue
            if isinstance(x, Seq) and isinstance(y, Seq) and len(x.items) == len(y.items):
                out |= {(n, c) for c, (p, q) in enumerate(zip(x.items, y.items)) if p != q}
            else:
                out |= {(n, *p) for p in Stage.changes(slot, y, x)} or {(n,)}
        return out

    def _behaviour(self, span, scope) -> tuple:
        """(does the region only get smaller?, are the two names the other way round?)"""
        known = self.behaviour.get((scope.key, span))
        if known is None:
            grows, shrinks, backwards, total, last = 0, 0, 0, 0, None
            for step in self.run.steps:
                for layer in step.layers:
                    if layer.scope == scope.key:
                        lo, hi = layer.vars.get(span.lo), layer.vars.get(span.hi)
                        if is_int(lo) and is_int(hi):
                            total += 1
                            backwards += lo > hi
                            if last and last[0] == layer.call:
                                grows += hi > last[1]
                                shrinks += hi < last[1]
                            last = (layer.call, hi)
            known = self.behaviour[scope.key, span] = (shrinks >= grows, backwards > total / 2)
        return known

    def _labels(self, at):
        """Counters of letters get a-z instead of 0-25; tables over two strings get the strings on their sides."""
        for slot in self.slots:
            base = next((self.program.letters[n] for n in slot.names if n in self.program.letters), None)
            if base and slot.kind == "array" and slot.history and all(
                    isinstance(v, Seq) and v.total == 26 for v in slot.history):
                at(slot).labels[0] = [chr(ord(base) + n) for n in range(26)]
        for scope in self.program.scopes.values():
            for p in scope.pointers:
                table = self.slot(scope, p.container)
                if not table or table.kind != "grid" or not p.var:
                    continue
                for q in scope.pointers:
                    text = self.slot(scope, q.container)
                    if q.var == p.var and text and text.kind == "array" and isinstance(text.history[0], str):
                        chars, shift = text.history[0], p.offset - q.offset
                        at(table).labels[p.axis] = [chars[n - shift] if 0 <= n - shift < len(chars) else ""
                                                    for n in range(len(chars) + abs(shift) + 1)]
