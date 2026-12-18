"""Reads a solution's source.

Two jobs:
  * add recorders to it, so a run reports every statement it executes and what each part evaluated to;
  * work out what each variable is for (which array an index belongs to, what is a stack, ...) from how the
    code uses it.
"""

from __future__ import annotations

import ast
import copy
from dataclasses import dataclass, field
from functools import cached_property

FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
LOOPS = (ast.For, ast.AsyncFor)
COMPREHENSIONS = (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)
BITWISE = (ast.BitAnd, ast.BitOr, ast.BitXor)
SHIFTS = (ast.LShift, ast.RShift)
HEAP_CALLS = {"heappush", "heappop", "heapify", "heappushpop", "heapreplace"}
CHANGES = {"append", "appendleft", "add", "insert", "extend", "update", "remove", "discard", "pop", "popleft",
           "popitem", "clear", "sort", "reverse", "setdefault"}


@dataclass(frozen=True)
class Pointer:
    """Something that marks a position in a container."""
    container: str
    axis: int                        # 0 = first index, 1 = second (columns of a grid)
    label: str
    var: str | None = None           # the variable holding the position ...
    offset: int = 0
    loop: int | None = None          # ... or the for-loop whose progress is the position
    backwards: bool = False


@dataclass(frozen=True)
class Span:
    """Two pointers with a region between them: a window, or what is left to search."""
    container: str
    axis: int
    lo: str
    hi: str
    open: bool = False               # the region stops just before hi


@dataclass(eq=False)
class Scope:
    """One function."""
    key: tuple                       # (name, first line)
    node: ast.AST
    parent: "Scope | None"
    cls: str = ""                    # the class it belongs to
    bound: set = field(default_factory=set)
    pointers: list = field(default_factory=list)
    spans: list = field(default_factory=list)
    searches: list = field(default_factory=list)     # (low, middle, high) variable names
    pairs: list = field(default_factory=list)        # (grid, row variable, column variable)
    temporary: dict = field(default_factory=dict)    # variables only used inside for-loops: {name: loops}

    @property
    def name(self) -> str:
        return self.key[0]

    @property
    def params(self) -> list:
        a = self.node.args
        return [x.arg for x in a.posonlyargs + a.args + a.kwonlyargs if x.arg != "self"]


# ── small questions about syntax ─────────────────────────────────────────────

def call_name(node) -> str:
    """'append' for x.append(...), 'len' for len(...)."""
    if not isinstance(node, ast.Call):
        return ""
    f = node.func
    return f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else ""


def name_of(node) -> str | None:
    """The variable behind x or self.x."""
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "self":
        return node.attr
    return None


def root_and_path(node):
    """grid[r][c] -> ('grid', [r, c])"""
    path = []
    while isinstance(node, ast.Subscript):
        path.append(node.slice)
        node = node.value
    return name_of(node), path[::-1]


def index_parts(node):
    """i -> ('i', 0), i - 1 -> ('i', -1), anything else -> None."""
    name = name_of(node)
    if name:
        return name, 0
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub)) \
            and isinstance(node.right, ast.Constant) and isinstance(node.right.value, int):
        name = name_of(node.left)
        if name:
            return name, node.right.value if isinstance(node.op, ast.Add) else -node.right.value
    return None


def is_int(node, value) -> bool:
    """Is this the number written out, like 2 or -1?"""
    try:
        found = ast.literal_eval(node)
    except (ValueError, TypeError, SyntaxError):
        return False
    return isinstance(found, int) and not isinstance(found, bool) and found == value


def own_nodes(fn, comprehensions: bool = False):
    """Every node of a function, without the functions (and comprehensions) nested inside it."""
    todo = list(reversed(fn.body))
    while todo:
        node = todo.pop()
        yield node
        if isinstance(node, FUNCTIONS + (ast.Lambda, ast.ClassDef)):
            continue
        if isinstance(node, COMPREHENSIONS) and not comprehensions:
            continue
        todo.extend(reversed(list(ast.iter_child_nodes(node))))


def header(node) -> tuple:
    """First and last line of a statement, without the block inside it."""
    if isinstance(node, (ast.If, ast.While)):
        return node.lineno, node.test.end_lineno
    if isinstance(node, LOOPS):
        return node.lineno, node.iter.end_lineno
    if isinstance(node, FUNCTIONS):
        parts = [a for a in ast.walk(node.args) if hasattr(a, "end_lineno")] + ([node.returns] if node.returns else [])
        return node.lineno, max([node.lineno] + [p.end_lineno for p in parts])
    if getattr(node, "body", None):
        return node.lineno, node.lineno
    return node.lineno, node.end_lineno


class Program:
    """One solution: the class or function to run, plus the helpers it can use."""

    def __init__(self, module: ast.Module, main: ast.AST, path: str, source: str):
        self.module, self.main, self.path, self.source = module, main, path, source
        self.lines = source.splitlines()
        self.nodes, self.parents = [], {}
        for node in ast.walk(module):
            node.vid = len(self.nodes)
            self.nodes.append(node)
        for node in self.nodes:
            for name, value in ast.iter_fields(node):
                for child in value if isinstance(value, list) else [value]:
                    if isinstance(child, ast.AST):
                        self.parents[child.vid] = (node, name)
        # Constructors of helper classes (Node, TrieNode, ...) run without being shown.
        self.quiet = {f.vid for c in module.body if isinstance(c, ast.ClassDef) and c is not main
                      for f in c.body if isinstance(f, FUNCTIONS) and f.name == "__init__"}
        self.scopes: dict = {}
        self._scan(module, None)
        self.functions = {s.name for s in self.scopes.values() if s.node.vid not in self.quiet}
        self._structures()
        for scope in self.scopes.values():            # parents come before children
            scope.temporary = self._temporary(scope)
            self._pointers(scope)
        self._handed_over()

    # ── running ──────────────────────────────────────────────────────────────

    def compile(self):
        tree = _Instrument(self.quiet).visit(copy.deepcopy(self.module))
        return compile(ast.fix_missing_locations(tree), self.path, "exec")

    # ── layout of the source ─────────────────────────────────────────────────

    def _scan(self, node, parent, cls=""):
        for child in ast.iter_child_nodes(node):
            if not isinstance(child, FUNCTIONS):
                self._scan(child, parent, child.name if isinstance(child, ast.ClassDef) else cls)
                continue
            scope = Scope((child.name, child.lineno), child, parent, cls)
            scope.bound |= {"self", *scope.params}
            borrowed = set()
            for n in own_nodes(child):
                if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
                    scope.bound.add(n.id)
                elif isinstance(n, (ast.MatchAs, ast.MatchStar)) and n.name:
                    scope.bound.add(n.name)
                elif isinstance(n, (ast.Nonlocal, ast.Global)):
                    borrowed |= set(n.names)
            scope.bound -= borrowed
            self.scopes[scope.key] = scope
            self._scan(child, scope, cls)

    def _temporary(self, scope) -> dict:
        loops, targets = {}, set()
        for node in own_nodes(scope.node):
            if isinstance(node, LOOPS):
                for n in ast.walk(node.target):
                    if isinstance(n, ast.Name) and n.id not in scope.params:
                        loops.setdefault(n.id, set()).add(node.vid)
                        targets.add(n.vid)
        around: dict = {}                             # other variables: the loops that every use of them is in
        for n in ast.walk(scope.node):
            if not isinstance(n, ast.Name) or self.owner(self.scope_of(n), n.id) != scope.key:
                continue                              # a function inside this one may have its own variable of that name
            if n.id in loops and n.vid not in targets and not self.loops_around[n.vid] & loops[n.id]:
                del loops[n.id]                       # used somewhere else too
            elif n.id in scope.bound and n.id not in scope.params:
                around[n.id] = around.get(n.id, self.loops_around[n.vid]) & self.loops_around[n.vid]
        return {**{name: found for name, found in around.items() if found}, **loops}

    def parent(self, node):
        """(the node around this one, which part of it this is)"""
        return self.parents.get(node.vid, (None, ""))

    @cached_property
    def loops_around(self) -> dict:
        """statement -> the for-loops it is inside of (or is)"""
        out = {}
        for node in self.nodes:
            found, at = set(), node
            while at is not None:
                if isinstance(at, LOOPS):
                    found.add(at.vid)
                at = self.parent(at)[0]
            out[node.vid] = found
        return out

    def scope_of(self, node) -> Scope | None:
        while node is not None:
            if isinstance(node, FUNCTIONS):
                return self.scopes.get((node.name, node.lineno))
            node = self.parent(node)[0]
        return None

    def text(self, node) -> str:
        """The source of an expression, on one line."""
        found = getattr(node, "shown", None)
        if found is None:
            if any(isinstance(n, ast.NamedExpr) for n in ast.walk(node)):
                found = ast.unparse(_ByName().visit(copy.deepcopy(node)))
            else:
                found = " ".join((ast.get_source_segment(self.source, node) or ast.unparse(node)).split())
            node.shown = found
        return found

    def comment(self, node) -> str:
        """A comment written on the statement's line, or directly above it."""
        if not isinstance(node, FUNCTIONS):
            line = self.lines[header(node)[1] - 1]
            end = node.test if isinstance(node, (ast.If, ast.While)) else node.iter if isinstance(node, LOOPS) else node
            rest = line.encode()[end.end_col_offset:].decode(errors="ignore").lstrip(" :);")
            if rest.startswith("#"):
                return rest.strip(" #")
        above = []
        for text in reversed(self.lines[:node.lineno - 1]):
            text = text.strip()
            if not text.startswith("#"):
                break
            above.append(text.strip(" #-="))
        return " ".join(reversed(above)).strip()

    def is_elif(self, node) -> bool:
        parent, where = self.parent(node)
        return isinstance(node, ast.If) and isinstance(parent, ast.If) and where == "orelse" \
            and self.lines[node.lineno - 1].lstrip().startswith("elif")

    def returned(self, function: str) -> set:
        """Variables a function hands back by name."""
        return {name_of(n.value) for s in self.scopes.values() if s.name == function
                for n in own_nodes(s.node) if isinstance(n, ast.Return) and name_of(n.value)}

    def owner(self, scope: Scope | None, name: str) -> tuple:
        """The key of the function a variable lives in; ('self', class) when it is an attribute."""
        cls = scope.cls if scope else ""
        while scope is not None:
            if name in scope.bound:
                return scope.key
            scope = scope.parent
        return ("self", cls)

    # ── what the variables are for ───────────────────────────────────────────

    def _structures(self):
        self.heaps, self.stacks, self.queues, self.buckets = set(), set(), set(), set()
        self.grids, self.records, self.bits, self.letters = set(), set(), set(), {}
        self.indexed, self.lengths, self.positions = set(), {}, {}
        by_number, by_name, resized = set(), set(), set()     # indexed like edge[0] / like nums[i]
        appended, taken, dropped, peeked, items, changed = set(), set(), set(), set(), set(), set()
        assigned, coded, by_pop = {}, {}, {}
        scopes = [s for s in self.scopes.values() if s.node.vid not in self.quiet]
        for scope in scopes:
            for node in own_nodes(scope.node, comprehensions=True):
                if isinstance(node, ast.Assign):
                    for t in node.targets:
                        for n in ast.walk(t):
                            if name_of(n) and isinstance(getattr(n, "ctx", None), ast.Store):
                                assigned.setdefault(name_of(n), []).append(node.value)
                                if t is n and call_name(node.value) == "len" and name_of(node.value.args[0]):
                                    self.lengths[name_of(n)] = name_of(node.value.args[0])
                                if t is n and _letter_base(node.value):
                                    coded[name_of(n)] = _letter_base(node.value)
                elif isinstance(node, ast.AugAssign) and name_of(node.target):
                    assigned.setdefault(name_of(node.target), []).append(None)
                elif isinstance(node, LOOPS + (ast.comprehension,)):
                    for n in ast.walk(node.target):
                        if name_of(n):
                            assigned.setdefault(name_of(n), []).extend([None, None])
                            if call_name(node.iter) not in ("range", "enumerate"):
                                items.add(name_of(n))         # an item of something, not a position in it
        for scope in scopes:
            for node in own_nodes(scope.node, comprehensions=True):
                if isinstance(node, ast.Call):
                    what = call_name(node)
                    if what in HEAP_CALLS and node.args and name_of(node.args[0]):
                        self.heaps.add(name_of(node.args[0]))
                        resized.add(name_of(node.args[0]))
                    if isinstance(node.func, ast.Attribute):
                        owner = name_of(node.func.value)
                        if what in CHANGES:
                            resized.add(root_and_path(node.func.value)[0])
                        if what in ("append", "add") and isinstance(node.func.value, ast.Subscript):
                            root, path = root_and_path(node.func.value)
                            if root and len(path) == 1:
                                self.buckets.add(root)
                        if owner and what == "append":
                            appended.add(owner)
                        elif owner and what == "pop" and (not node.args or is_int(node.args[0], -1)):
                            # x = path.pop() takes an item; a bare path.pop() may just undo a choice
                            (dropped if isinstance(self.parent(node)[0], ast.Expr) else taken).add(owner)
                        elif owner and (what == "popleft" or what == "pop" and is_int(node.args[0], 0)):
                            self.queues.add(owner)
                elif isinstance(node, ast.Subscript):
                    root, path = root_and_path(node)
                    if not isinstance(node.ctx, ast.Load):
                        changed.add(root)
                    if root and is_int(path[-1], -1) and len(path) == 1:
                        peeked.add(root)
                    elif root and not isinstance(path[0], ast.Slice):
                        self.indexed.add(root)
                    if root:
                        (by_number if isinstance(path[0], ast.Constant) else by_name).add(root)
                    if root and len(path) == 2:
                        (self.records if isinstance(path[1], ast.Constant) else self.grids).add(root)
                    if root and isinstance(path[0], ast.Subscript) and name_of(path[0].value) \
                            and (is_int(path[0].slice, -1) or is_int(path[0].slice, 0)):
                        self.positions[name_of(path[0].value)] = root       # nums[stack[-1]]
                    for value in assigned.get(name_of(path[0]), ()) if root else ():
                        if call_name(value) in ("pop", "popleft") and name_of(value.func.value):
                            by_pop.setdefault(name_of(value.func.value), root)  # i = stack.pop(); nums[i]
                    base = root and (_letter_base(path[0]) or coded.get(name_of(path[0])))
                    if base:
                        self.letters[root] = base
                elif isinstance(node, ast.For) and isinstance(node.target, ast.Tuple) and name_of(node.iter):
                    self.records.add(name_of(node.iter))
                self._bit_names(node)
        self.stacks = appended & (taken | dropped & peeked) - self.heaps - self.queues
        self.positions = {**by_pop, **self.positions}
        self.records -= self.grids
        self.fields = by_number - by_name - resized   # small fixed things like edge = [2, 1, 1]
        changed |= resized
        self.moving = {n for n, values in assigned.items() if len(values) > 1}
        self.lengths = {n: x for n, x in self.lengths.items() if n not in self.moving}
        self.not_positions = {n for n, values in assigned.items() if any(map(_is_distance, values))} | items
        self.constants = {n for n, values in assigned.items() if len(values) == 1 and _literal(values[0])} - changed
        self.descended = self._descended(scopes)

    @staticmethod
    def _descended(scopes) -> set:
        """Variables that go down into what they hold (node = node[letter]), and others for the same thing."""
        down, same = set(), []
        for scope in scopes:
            for node in own_nodes(scope.node):
                if not isinstance(node, ast.Assign):
                    continue
                value = node.value
                inside = value.value if isinstance(value, ast.Subscript) and not isinstance(value.slice, ast.Slice) else \
                    value.func.value if call_name(value) in ("get", "setdefault") and isinstance(value.func, ast.Attribute) else None
                for name in filter(None, map(name_of, node.targets)):
                    if inside is not None and name_of(inside) == name:
                        down.add(name)
                    elif name_of(value):
                        same.append({name, name_of(value)})
        for _ in same:
            for pair in same:
                down |= pair if pair & down else set()
        return down

    def _bit_names(self, node):
        """Numbers the code treats as rows of bits."""
        def add(*parts):
            self.bits.update(name_of(n) for n in parts if name_of(n))
        if isinstance(node, ast.BinOp) and isinstance(node.op, BITWISE):
            add(node.left, node.right)
        elif isinstance(node, ast.BinOp) and isinstance(node.op, SHIFTS):
            add(node.left)
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Invert):
            add(node.operand)
        elif isinstance(node, ast.AugAssign) and isinstance(node.op, BITWISE):
            add(node.target, node.value)
        elif isinstance(node, ast.AugAssign) and isinstance(node.op, SHIFTS):
            add(node.target)
        elif isinstance(node, ast.Assign) and isinstance(node.value, ast.BinOp) \
                and isinstance(node.value.op, BITWISE):
            add(*node.targets)

    def _pointers(self, scope):
        found: dict = {}                              # (container, axis, var) -> {offsets}
        loops: list = []
        nodes = list(own_nodes(scope.node))

        def add(container, axis, node, slack=False):
            parts = index_parts(node)
            if parts and container and parts[0] != container:
                found.setdefault((container, axis, parts[0]), set()).add(0 if slack else parts[1])

        for node in nodes:
            if isinstance(node, ast.Subscript):
                root, path = root_and_path(node)
                if root and len(path) == 2 and name_of(path[0]) and name_of(path[1]):
                    pair = (root, name_of(path[0]), name_of(path[1]))
                    if pair not in scope.pairs:
                        scope.pairs.append(pair)
                for axis, index in enumerate(path[:2]):
                    if isinstance(index, ast.Slice):
                        for bound in (index.lower, index.upper):
                            if bound is not None:
                                add(root, axis, bound, slack=True)
                    else:
                        add(root, axis, index)
            elif call_name(node) == "get" and node.args and isinstance(node.func, ast.Attribute):
                add(name_of(node.func.value), 0, node.args[0])
        follows = [x for node in nodes if isinstance(node, LOOPS) for x in self._loop_pointer(node, loops, found)]

        pointers, known = [], {}
        for (container, axis, var), offsets in found.items():
            offset = next(iter(offsets)) if len(offsets) == 1 else 0
            pointers.append(Pointer(container, axis, var + (f"{offset:+d}" if offset else ""), var, offset))
            known.setdefault(var, pointers[-1])

        # Variables tied to a position are positions too: compared with one, copied from one, bounding one.
        pairs, copies, compared = [], [], []
        for node in nodes:
            if isinstance(node, ast.Compare):
                items = [node.left] + node.comparators
                for a, op, b in zip(items, node.ops, items[1:]):
                    if name_of(a) and name_of(b) and isinstance(op, (ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.Eq)):
                        compared += [(name_of(a), name_of(b)), (name_of(b), name_of(a))]
                        if not isinstance(op, ast.Eq):
                            pairs.append((name_of(a), op, name_of(b)))
            elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Sub) \
                    and name_of(node.left) and name_of(node.right):
                pairs.append((name_of(node.right), ast.Lt(), name_of(node.left)))
            elif isinstance(node, ast.Slice) and node.lower is not None and node.upper is not None:
                lo, hi = index_parts(node.lower), index_parts(node.upper)
                if lo and hi and lo[0] != hi[0]:
                    pairs.append((lo[0], ast.Lt(), hi[0]))
            elif isinstance(node, ast.Assign) and len(node.targets) == 1 and name_of(node.targets[0]) \
                    and index_parts(node.value):
                copies.append((name_of(node.targets[0]), index_parts(node.value)[0]))
        links = compared + [(y, x) for x, y in copies] + follows
        for _ in range(2):
            for x, y in links:
                if x in known and y not in known and y not in self.lengths and y not in self.not_positions \
                        and (y in self.moving and y not in scope.params or (x, y) in follows):
                    p = known[x]
                    known[y] = Pointer(p.container, p.axis, y, y)
                    pointers.append(known[y])

        # Two pointers into the same thing that are compared or subtracted bound a region.
        where = {(p.container, p.axis, p.var) for p in pointers}
        ends_at_len = {name_of(t) for n in nodes if isinstance(n, ast.Assign) and call_name(n.value) == "len"
                       for t in n.targets}
        for a, op, b in pairs:
            lo, hi = (a, b) if isinstance(op, (ast.Lt, ast.LtE)) else (b, a)
            for container, axis in sorted({(c, ax) for c, ax, _ in where}):
                if (container, axis, lo) in where and (container, axis, hi) in where \
                        and not any(s.container == container and s.axis == axis for s in scope.spans):
                    scope.spans.append(Span(container, axis, lo, hi, hi in ends_at_len))
        scope.pointers = pointers + loops
        scope.searches = [m for m in map(_middle, nodes) if m]

    def _handed_over(self):
        """solve(0, len(nums) - 1): inside solve, those two parameters mark a region of nums."""
        for node in self.nodes:
            name = call_name(node)
            for scope in self.scopes.values() if name in self.functions else ():
                if scope.name != name or len(node.args) > len(scope.params):
                    continue
                passed = dict(zip(scope.params, node.args))
                lo = next((p for p, a in passed.items() if is_int(a, 0)), None)
                hi, found = next(((p, self._length(a)) for p, a in passed.items() if self._length(a)), (None, None))
                if lo is None or hi is None:
                    continue
                container = next((p for p, a in passed.items() if name_of(a) == found[0]), found[0])
                if any(s.container == container for s in scope.spans):
                    continue
                for var in (lo, hi):
                    if not any(p.container == container and p.var == var for p in scope.pointers):
                        scope.pointers.append(Pointer(container, 0, var, var))
                scope.spans.append(Span(container, 0, lo, hi, found[1] == 0))

    def _length(self, node):
        """len(x) -> ('x', 0), len(x) - 1 -> ('x', -1), also through a variable that holds the length"""
        shift = 0
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Sub) and is_int(node.right, 1):
            node, shift = node.left, -1
        if call_name(node) == "len" and node.args and name_of(node.args[0]):
            return name_of(node.args[0]), shift
        return (self.lengths[name_of(node)], shift) if name_of(node) in self.lengths else None

    def _loop_pointer(self, node, loops, found) -> list:
        """A for-loop walks through something; mark where it is. Returns pairs (position, name that bounds it)."""
        it, target = node.iter, node.target
        label = self.text(target).strip("()")

        def follow(container, text, backwards=False, offset=0):
            if name_of(container):
                loops.append(Pointer(name_of(container), 0, text, None, offset, node.vid, backwards))

        what = call_name(it)
        if name_of(it):
            follow(it, label)
        elif isinstance(it, ast.Subscript) and isinstance(it.slice, ast.Slice) and it.slice.step is None \
                and (it.slice.lower is None or isinstance(it.slice.lower, ast.Constant)):
            follow(it.value, label, offset=it.slice.lower.value if it.slice.lower else 0)
        elif what == "reversed" and it.args:
            follow(it.args[0], label, backwards=True)
        elif what == "enumerate" and it.args and isinstance(target, ast.Tuple) and name_of(target.elts[0]):
            index = name_of(target.elts[0])
            shifted = len(it.args) > 1 or it.keywords
            follow(it.args[0], self.text(target.elts[1]).strip("()") if shifted else index)
            if name_of(it.args[0]):
                found.pop((name_of(it.args[0]), 0, index), None)
        elif what == "zip" and isinstance(target, ast.Tuple) and len(target.elts) == len(it.args):
            for part, arg in zip(target.elts, it.args):
                follow(arg, self.text(part).strip("()"))
        elif what in ("items", "keys", "values") and isinstance(it.func, ast.Attribute):
            follow(it.func.value, label)
        elif what == "range" and isinstance(target, ast.Name) and it.args:
            down = len(it.args) == 3 and isinstance(it.args[2], ast.UnaryOp)
            apart = any(isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add) and isinstance(n.left, ast.Name)
                        and isinstance(n.right, ast.Name) and target.id in (n.left.id, n.right.id)
                        for n in ast.walk(self.scope_of(node).node))          # left + length: not a position
            for n in ast.walk(it.args[0] if down or len(it.args) == 1 else it.args[1]) if not apart else ():
                if call_name(n) == "len" and n.args and name_of(n.args[0]):
                    found.setdefault((name_of(n.args[0]), 0, target.id), {0})
                elif name_of(n) in self.lengths:
                    found.setdefault((self.lengths[name_of(n)], 0, target.id), {0})
            if len(it.args) > 1 and not down and index_parts(it.args[0]):
                return [(target.id, index_parts(it.args[0])[0])]
        return []


def _literal(node) -> bool:
    """A container written out in full, with something in it."""
    if not isinstance(node, (ast.List, ast.Tuple, ast.Set, ast.Dict)):
        return False
    try:
        return bool(ast.literal_eval(node))
    except (ValueError, TypeError, SyntaxError):
        return False


def _is_distance(node) -> bool:
    """a - b: how far apart two things are, not where something is."""
    while isinstance(node, ast.BinOp) and isinstance(node.right, ast.Constant):
        node = node.left
    return isinstance(node, ast.BinOp) and isinstance(node.op, ast.Sub)


def _letter_base(node) -> str | None:
    """ord(c) - ord('a')  ->  'a'"""
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Sub) and call_name(node.left) == "ord":
        right = node.right
        if call_name(right) == "ord" and isinstance(right.args[0], ast.Constant):
            return right.args[0].value
        if isinstance(right, ast.Constant) and isinstance(right.value, int):
            return chr(right.value)
    return None


def _middle(node):
    """mid = (low + high) // 2, or low + (high - low) // 2  ->  ('low', 'mid', 'high')"""
    if isinstance(node, ast.AnnAssign):
        targets, value = [node.target], node.value
    elif isinstance(node, ast.Assign):
        targets, value = node.targets, node.value
    else:
        return None
    if len(targets) != 1 or not isinstance(targets[0], ast.Name) or not isinstance(value, ast.BinOp):
        return None

    def names(n):
        return [x.id for x in ast.walk(n) if isinstance(x, ast.Name)]

    def halves(n):
        return isinstance(n, ast.BinOp) and (isinstance(n.op, ast.FloorDiv) and is_int(n.right, 2)
                                             or isinstance(n.op, ast.RShift) and is_int(n.right, 1))

    if halves(value) and isinstance(value.left, ast.BinOp):
        found = names(value.left)
        if len(found) == 2 and found[0] != found[1]:
            return found[0], targets[0].id, found[1]
    if isinstance(value.op, ast.Add) and isinstance(value.left, ast.Name) and halves(value.right):
        found = [n for n in names(value.right) if n != value.left.id]
        if len(found) == 1:
            return value.left.id, targets[0].id, found[0]
    return None


class _ByName(ast.NodeTransformer):
    """(left := total - used) > 0  ->  left > 0"""

    def visit_NamedExpr(self, node):
        return node.target


class _Instrument(ast.NodeTransformer):
    """Adds calls that report what happens, without changing what the code does:

        x = nums[i] + 1         ->  x = _viz_val(8, _viz_val(9, nums[i]) + 1); _viz_done(7)
        if diff in seen:        ->  if _viz_test(12, _viz_val(13, diff in seen)):
        for n in nums:          ->  for n in _viz_each(20, nums): _viz_next(20); ...
        return x                ->  return _viz_return(30, x)
    """

    def __init__(self, quiet):
        self.quiet = quiet

    # ── statements ───────────────────────────────────────────────────────────

    def _hook(self, name, node, *args):
        call = ast.Call(ast.Name("_viz_" + name, ast.Load()), [ast.Constant(node.vid), *args], [])
        return ast.fix_missing_locations(ast.copy_location(call, node))

    def _mark(self, name, node):
        return ast.copy_location(ast.Expr(self._hook(name, node)), node)

    def _block(self, body: list) -> list:
        out = []
        for s in body:
            if isinstance(s, (ast.Import, ast.ImportFrom, ast.Global, ast.Nonlocal, ast.ClassDef)) \
                    or isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant) \
                    or isinstance(s, ast.AnnAssign) and s.value is None:
                out.append(s)
            elif isinstance(s, (ast.Break, ast.Continue, ast.Pass, ast.Raise)):
                out += [self._mark("done", s), s]             # nothing runs after these
            elif isinstance(s, (ast.Assign, ast.AugAssign, ast.AnnAssign, ast.Expr, ast.Delete, ast.Assert)):
                out += [self.visit(s), self._mark("done", s)]
            else:
                out.append(self.visit(s))                     # has a block of its own, or reports itself
        return out

    def visit_FunctionDef(self, node):
        if node.vid in self.quiet:
            return node
        body, node.body = node.body, []
        if isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
            node.body, body = body[:1], body[1:]              # the docstring stays first
        node.body += [self._mark("call", node), *self._block(body)]
        if not body or not isinstance(body[-1], ast.Return):
            node.body.append(ast.copy_location(ast.Return(self._hook("return", node, ast.Constant(None))), node))
        return node

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_ClassDef(self, node):
        node.body = [self.visit(s) if isinstance(s, FUNCTIONS) else s for s in node.body]
        return node

    def visit_Module(self, node):
        node.body = [self.visit(s) if isinstance(s, FUNCTIONS + (ast.ClassDef,)) else s for s in node.body]
        return node

    def visit_Return(self, node):
        value = self.visit(node.value) if node.value is not None else ast.Constant(None)
        node.value = self._hook("return", node, value)
        return node

    def visit_If(self, node):
        node.test = self._hook("test", node, self.visit(node.test))
        node.body, node.orelse = self._block(node.body), self._block(node.orelse)
        return node

    visit_While = visit_If

    def visit_For(self, node):
        node.iter = self._hook("each", node, self.visit(node.iter))
        node.target = self.visit(node.target)
        node.body = [self._mark("next", node), *self._block(node.body)]
        node.orelse = self._block(node.orelse)
        return node

    def visit_With(self, node):
        node.items = [self.visit(i) for i in node.items]
        node.body = self._block(node.body)
        return node

    def visit_Try(self, node):
        for part in (node, *node.handlers):
            part.body = self._block(part.body)
        node.orelse, node.finalbody = self._block(node.orelse), self._block(node.finalbody)
        return node

    def visit_Match(self, node):
        node.subject = self.visit(node.subject)
        for case in node.cases:
            case.body = [self._mark("done", case.pattern), *self._block(case.body)]
        return node

    def visit_AnnAssign(self, node):                          # leave the annotation alone
        node.target, node.value = self.visit(node.target), self.visit(node.value)
        return node

    # ── expressions ──────────────────────────────────────────────────────────

    def _report(self, node):
        return self._hook("val", node, node)

    def _inside(self, node):
        return self._report(self.generic_visit(node))

    visit_BinOp = visit_UnaryOp = visit_Compare = visit_BoolOp = visit_IfExp = visit_NamedExpr = _inside
    visit_Dict = visit_Set = _inside

    def _leave(self, node):
        return node

    visit_Lambda = visit_GeneratorExp = visit_Yield = visit_YieldFrom = visit_Await = _leave

    visit_ListComp = visit_SetComp = visit_DictComp = visit_JoinedStr = _report   # the result only

    def _maybe_target(self, node):
        self.generic_visit(node)
        return self._report(node) if isinstance(node.ctx, ast.Load) else node

    visit_Attribute = visit_List = visit_Tuple = visit_Subscript = _maybe_target

    def visit_Slice(self, node):
        return self.generic_visit(node)

    def visit_Call(self, node):
        if isinstance(node.func, ast.Attribute):              # not the method itself, only its owner
            node.func.value = self.visit(node.func.value)
        node.args = [self.visit(a) for a in node.args]
        for k in node.keywords:
            k.value = self.visit(k.value)
        return self._report(node)
