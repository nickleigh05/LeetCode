"""One step of a run, and the questions the picture and the narration both ask about it."""

from __future__ import annotations

import ast
from functools import cached_property

from .code import FUNCTIONS, LOOPS, Program, Scope, call_name, name_of, root_and_path
from .recorder import Run, Step
from .values import Map, Ref, Seq, is_int

MISSING = object()                           # never evaluated, or not set yet


class Moment:
    def __init__(self, program: Program, run: Run, index: int):
        self.program, self.run, self.index = program, run, index
        self.step: Step = run.steps[index]
        self.node = program.nodes[self.step.vid] if self.step.vid is not None else None
        self.scope: Scope | None = program.scope_of(self.node) if self.node is not None else None
        self.before: Step = self.step.before

    # ── variables ────────────────────────────────────────────────────────────

    def _look_up(self, step: Step, what):
        """A variable (a name, or the expression x or self.x) as the running function sees it."""
        if isinstance(what, ast.Attribute):
            owner, name = ("self", self.scope.cls), what.attr
        else:
            name = what.id if isinstance(what, ast.Name) else what
            owner = self.program.owner(self.scope, name)
        for layer in reversed(step.layers):
            if layer.scope == owner:
                me = layer.vars.get("self")
                if isinstance(me, Ref) and me.nid in step.nodes:      # self is itself a linked object, like a trie
                    node = step.nodes[me.nid]
                    return node.links.get(name, node.extra.get(name, MISSING))
                return layer.vars.get(name, MISSING)
        return MISSING

    def was(self, what):
        return self._look_up(self.before, what)

    def now(self, what):
        return self._look_up(self.step, what)

    def value(self, node):
        """What an expression was when the statement ran."""
        if isinstance(node, ast.Constant):
            return node.value
        found = self.step.values.get(node.vid, MISSING)
        return self.was(node) if found is MISSING and name_of(node) else found

    # ── what the statement looked at and changed ─────────────────────────────

    @cached_property
    def parts(self) -> list:
        """The expressions the step evaluated: not the block inside an if or a loop."""
        node = self.node
        if node is None or self.step.kind in ("call", "end") or isinstance(node, FUNCTIONS):
            return []
        if isinstance(node, (ast.If, ast.While)):
            return [node.test]
        if isinstance(node, LOOPS):
            return [node.iter] if self.step.values else []
        return [node]

    def _path(self, node, value_of):
        """grid[r][c + 1] -> ('grid', (2, 5)); a slice becomes a range of positions."""
        root, indexes = root_and_path(node)
        path = []
        for index in indexes:
            if isinstance(index, ast.Slice):
                lo = value_of(index.lower) if index.lower else 0
                hi = value_of(index.upper) if index.upper else None
                if not is_int(lo) or hi is not None and not is_int(hi) or index.step:
                    return None
                if lo < 0 or hi is not None and hi < 0:
                    return None
                path.append(range(lo, 10 ** 6 if hi is None else hi))
            else:
                value = value_of(index)
                if value is MISSING:
                    return None
                path.append(value)
        return (root, tuple(path)) if root else None

    @cached_property
    def reads(self) -> list:
        """[(container name, path)] for everything looked at: nums[i], key in seen, seen.get(key)"""
        out = []
        for part in self.parts:
            for node in ast.walk(part):
                found = None
                if isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Load):
                    parent, where = self.program.parent(node)
                    if node.vid in self.step.values and not (isinstance(parent, ast.Subscript) and where == "value"):
                        found = self._path(node, self.value)
                elif isinstance(node, ast.Compare) and node.vid in self.step.values:
                    left = self.value(node.left)
                    for op, right in zip(node.ops, node.comparators):
                        if isinstance(op, (ast.In, ast.NotIn)) and name_of(right) and left is not MISSING \
                                and isinstance(self.value(right), (Map, Seq)):
                            found = (name_of(right), (left,))
                elif call_name(node) == "get" and node.args and isinstance(node.func, ast.Attribute) \
                        and name_of(node.func.value) and self.value(node.args[0]) is not MISSING:
                    found = (name_of(node.func.value), (self.value(node.args[0]),))
                if found and found not in out:
                    out.append(found)
        item = self._item() if self.step.kind == "next" and isinstance(self.node, LOOPS) else None
        return [f for f in out if f != (item[0], item[1][:-1])] + [item] if item else out

    def _item(self):
        """for other in graph[node]: where in graph the item of this round is"""
        found = self._path(self.node.iter, self.value) if isinstance(self.node.iter, ast.Subscript) else None
        held = self.now(found[0]) if found else MISSING
        for p in found[1] if found else ():
            if isinstance(held, Seq) and (not is_int(p) or not -len(held.items) <= p < len(held.items)):
                return None
            held = dict(held.items).get(p) if isinstance(held, Map) else held.items[p] if isinstance(held, Seq) else None
        n = next((layer.loops[self.node.vid][0] for layer in reversed(self.step.layers) if self.node.vid in layer.loops), 0)
        if not isinstance(held, Seq) or held.kind == "set" or n >= len(held.items):
            return None
        name = name_of(self.node.target)                      # the loop may have changed what graph[node] means
        return (found[0], found[1] + (n,)) if not name or self.now(name) == held.items[n] else None

    @cached_property
    def writes(self) -> list:
        """[(container name, path)] for every nums[i] = ... in the statement"""
        out = []
        for part in self.parts:
            for node in ast.walk(part):
                if isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Store):
                    found = self._path(node, self.value)
                    if found:
                        out.append(found)
        return out
