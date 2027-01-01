"""Says in plain words what one step did, with the real values in it."""

from __future__ import annotations

import ast
from dataclasses import dataclass, field

from .code import FUNCTIONS, LOOPS, call_name, is_int, name_of, own_nodes, root_and_path
from .loader import Outcome, Prefix, Problem
from .moment import MISSING, Moment
from .recorder import Run
from .values import LINKS, Map, Obj, Other, Ref, Seq, is_int as is_whole, is_number, is_scalar, show

OPS = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/", ast.FloorDiv: "//", ast.Mod: "%", ast.Pow: "**",
       ast.BitAnd: "&", ast.BitOr: "|", ast.BitXor: "^", ast.LShift: "<<", ast.RShift: ">>", ast.MatMult: "@",
       ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=", ast.Eq: "==", ast.NotEq: "!=",
       ast.In: "in", ast.NotIn: "not in", ast.Is: "is", ast.IsNot: "is not"}
OPPOSITE = {ast.Lt: ast.GtE, ast.LtE: ast.Gt, ast.Gt: ast.LtE, ast.GtE: ast.Lt, ast.Eq: ast.NotEq,
            ast.NotEq: ast.Eq, ast.In: ast.NotIn, ast.NotIn: ast.In, ast.Is: ast.IsNot, ast.IsNot: ast.Is}
WORDS = {ast.In: "is in", ast.NotIn: "is not in", ast.Is: "is", ast.IsNot: "is not"}
SUMS, PRODUCTS = (ast.Add, ast.Sub), (ast.Mult, ast.Div, ast.FloorDiv)
EMPTY = {"list": "an empty list", "deque": "an empty queue", "set": "an empty set", "tuple": "an empty tuple"}


@dataclass
class Story:
    tag: str                                 # the word on the label
    mood: str                                # its colour, a key of Theme.tags
    title: list                              # [(text, role)]; role is "", "name", "value" or "code"
    detail: list = field(default_factory=list)
    answer: bool | None = None               # for checks: yes or no
    then: str = ""                           # what happens because of it
    why: str = ""                            # the reason this line runs, or the author's own comment

    def text(self) -> str:
        answer = "" if self.answer is None else "YES" if self.answer else "NO"
        parts = ["".join(t for t, _ in self.title), "".join(t for t, _ in self.detail), answer, self.then, self.why]
        return f"{self.tag}: " + " | ".join(p for p in parts if p)


def N(text):
    return text, "name"


def V(text):
    return text, "value"


def C(text):
    return text, "code"


def say(*parts) -> list:
    return [p if isinstance(p, tuple) else (p, "") for p in parts if p]


def count(n: int, what: str) -> str:
    return f"{n} {what}" if n == 1 else f"{n} {what}s"


def join(items: list, last: str = " and ") -> list:
    """[[a], [b], [c]] -> a, b and c"""
    out: list = []
    for n, item in enumerate(items):
        out += ([", "] if 0 < n < len(items) - 1 else [last] if n else []) + item
    return out


class Teller:
    def __init__(self, problem: Problem, run: Run, moment: Moment, outcome: Outcome):
        self.problem, self.run, self.m, self.outcome = problem, run, moment, outcome
        self.program, self.step, self.node = moment.program, moment.step, moment.node
        self.nodes = {**self.step.before.nodes, **self.step.nodes}

    def tell(self) -> Story:
        story = getattr(self, "_" + self.step.kind)()
        if not story.why and self.node is not None and self.step.kind != "end":
            story.why = self.reason()
        return story

    # ── values as text ───────────────────────────────────────────────────────

    def show(self, value, limit: int = 44) -> str:
        return "?" if value is MISSING else show(value, self.nodes, limit)

    def src(self, node, limit: int = 60) -> str:
        text = self.program.text(node)
        return text if len(text) <= limit else text[:limit - 1] + "…"

    def short(self, node) -> str:
        """An expression's value; containers go by their name."""
        value = self.m.value(node)
        if value is MISSING or isinstance(value, (Seq, Map, Obj, Other)) \
                and isinstance(node, (ast.Name, ast.Attribute, ast.Subscript)):
            return self.spot(node)
        return self.show(value, 30)

    def term(self, node) -> str:
        """Part of a sum: 1 + max(0, 2) says more than 1 + 2."""
        return self.worked(node) if call_name(node) in ("max", "min") and len(node.args) > 1 else self.short(node)

    def side(self, node) -> str:
        return self.worked(node) if isinstance(node, ast.BinOp) else self.short(node)

    def worked(self, node) -> str:
        """The expression with its parts replaced by their values: nums[l] + nums[r] -> 2 + 15"""
        if isinstance(node, ast.BinOp):
            level = SUMS if isinstance(node.op, SUMS) else PRODUCTS if isinstance(node.op, PRODUCTS) else ()
            flat = isinstance(node.left, ast.BinOp) and isinstance(node.left.op, level)
            right = self.term(node.right)
            return f"{self.worked(node.left) if flat else self.term(node.left)} {OPS[type(node.op)]} " \
                + (f"({right})" if right.startswith("-") else right)
        if isinstance(node, ast.Compare):
            parts = [self.side(node.left)]
            for op, right in zip(node.ops, node.comparators):
                parts += [OPS[type(op)], self.side(right)]
            return " ".join(parts)
        if isinstance(node, ast.UnaryOp):
            inner = self.short(node.operand)
            return ("not " if isinstance(node.op, ast.Not) else "~" if isinstance(node.op, ast.Invert) else "-") \
                + (f"({inner})" if inner.startswith("-") else inner)
        if isinstance(node, ast.BoolOp):
            word = " and " if isinstance(node.op, ast.And) else " or "
            return word.join(self.worked(v) for v in node.values if self.m.value(v) is not MISSING)
        if isinstance(node, ast.Call):
            name = call_name(node)
            args = ", ".join(self.side(a) for a in node.args)
            owner = f"{self.short(node.func.value)}." if isinstance(node.func, ast.Attribute) else ""
            return f"{owner}{name}({args})"
        if isinstance(node, ast.Subscript):
            return self.spot(node)
        if isinstance(node, ast.IfExp):
            test = self.m.value(node.test)
            return self.src(node) if test is MISSING else self.side(node.body if self.truth(test) else node.orelse)
        if isinstance(node, (ast.Tuple, ast.List)):
            inner = ", ".join(self.side(e) for e in node.elts)
            return f"[{inner}]" if isinstance(node, ast.List) else f"({inner})"
        return self.short(node)

    def spot(self, node) -> str:
        """nums[i + 1] -> nums[3]"""
        if not isinstance(node, ast.Subscript):
            return self.src(node, 30)
        (root, path), base = root_and_path(node), node
        if root is None:
            return self.src(node, 30)
        while isinstance(base, ast.Subscript):
            base = base.value

        def index(n):
            if isinstance(n, ast.Slice):
                return ":".join(self.short(x) if x is not None else "" for x in (n.lower, n.upper))
            return self.short(n)
        return self.src(base) + "".join(f"[{index(p)}]" for p in path)

    def formula(self, node) -> list:
        """nums[l] + nums[r] = 2 + 15 = 17"""
        value = self.m.value(node)
        if value is MISSING or isinstance(node, (ast.Constant, ast.Name, ast.List, ast.Tuple, ast.Dict, ast.Set)) \
                or call_name(node) == "float" and isinstance(node.args[0], ast.Constant):
            return []
        copied = self.copied(node)
        if copied is not None:
            return say("a copy of ", N(self.src(copied)))
        source, worked, result = self.src(node, 70), self.worked(node), self.show(value, 50)
        if isinstance(value, (Seq, Map)):
            if isinstance(node, ast.Subscript):
                return say("that is ", C(source))
            return say(C(source), " = ", V(worked)) if worked != source and "…" not in worked and len(worked) < 40 \
                and isinstance(node, ast.BinOp) else []
        if isinstance(node, ast.BoolOp):
            return self.evidence(node)
        if isinstance(node, ast.Subscript) and isinstance(getattr(node.slice, "operand", node.slice), ast.Constant):
            worked = source                                   # stack[-1] = stack[-1] says nothing
        if result == "the root":
            return []
        chain = [C(source)]
        if worked not in (source, result) and len(worked) < 60:
            chain.append(V(worked))
        if result != source and not (isinstance(value, Ref) and isinstance(node, ast.Subscript) and len(chain) > 1):
            chain.append(V(result))
        if len(chain) < 2:
            return []
        out = say(chain[0])
        for part in chain[1:]:
            out += say(" = ", part)
        return out

    @staticmethod
    def copied(node):
        """x for x[:], x.copy() and list(x)"""
        if isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Slice) \
                and not (node.slice.lower or node.slice.upper or node.slice.step):
            return node.value
        if call_name(node) == "copy" and isinstance(node.func, ast.Attribute) and not node.args:
            return node.func.value
        return node.args[0] if call_name(node) == "list" and len(node.args) == 1 and name_of(node.args[0]) else None

    @staticmethod
    def truth(value) -> bool:
        if isinstance(value, (Seq, Map)):
            return value.total > 0
        return bool(value) if is_scalar(value) else True

    # ── conditions ───────────────────────────────────────────────────────────

    def state_of(self, node, yes: bool) -> str:
        """What it means for a bare value to count as true or false: 'is not empty', 'is None', ..."""
        value = self.m.value(node)
        if isinstance(value, (Seq, Map)) or isinstance(value, str):
            return "is not empty" if yes else "is empty"
        if value is None or isinstance(value, (Ref, Obj)):
            return "exists" if yes else "is None"
        if is_number(value):
            return "is not 0" if yes else "is 0"
        return "is True" if yes else "is False"

    def phrase(self, test, yes: bool = True) -> str:
        """A condition as a statement: 'diff is in seen', 'stack is empty'."""
        if isinstance(test, ast.UnaryOp) and isinstance(test.op, ast.Not):
            return self.phrase(test.operand, not yes)
        if isinstance(test, ast.Compare) and len(test.ops) == 1:
            op = type(test.ops[0]) if yes else OPPOSITE[type(test.ops[0])]
            if self.is_none(test.comparators[0]):
                return f"{self.src(test.left)} " + ("is None" if op in (ast.Is, ast.Eq) else "exists")
            return f"{self.src(test.left)} {WORDS.get(op) or OPS[op]} {self.src(test.comparators[0])}"
        if isinstance(test, (ast.BoolOp, ast.Compare)):
            return self.src(test, 80) if yes else f"this is not true: {self.src(test, 70)}"
        return f"{self.src(test)} {self.state_of(test, yes)}"

    def question(self, test) -> list:
        if isinstance(test, ast.Compare) and len(test.ops) == 1:
            op = type(test.ops[0])
            left, right = C(self.src(test.left)), C(self.src(test.comparators[0]))
            if self.is_none(test.comparators[0]):
                return say("Is ", left, " None?") if op in (ast.Is, ast.Eq) else say("Does ", left, " exist?")
            return say("Is ", left, f" {OPS[op].removeprefix('is ') if op is ast.IsNot else '' if op is ast.Is else OPS[op]} ".replace("  ", " "), right, "?")
        if isinstance(test, ast.BoolOp):
            both = len(test.values) == 2
            ask = ("Are both true?" if both else "Are all of these true?") if isinstance(test.op, ast.And) else \
                ("Is either one true?" if both else "Is any of these true?")
            return say(ask, "  ", C(self.src(test))) if len(self.src(test, 200)) <= 60 else say(ask)
        if isinstance(test, ast.Compare):
            return say("Is ", C(self.src(test)), "?")
        yes = not (isinstance(test, ast.UnaryOp) and isinstance(test.op, ast.Not))
        inner = test if yes else test.operand
        state = self.state_of(inner, yes) if not isinstance(inner, (ast.BoolOp, ast.Compare)) else "false"
        if state == "exists":
            return say("Does ", C(self.src(inner)), " exist?")
        return say("Is ", C(self.src(inner)), f" {state.removeprefix('is ')}?")

    def evidence(self, test) -> list:
        """The same condition with the numbers filled in."""
        if isinstance(test, ast.BoolOp):
            out: list = []
            for part in test.values:
                value = self.m.value(part)
                if value is MISSING:
                    break                                     # already decided; the rest never ran
                good = self.truth(value)
                out += (say("   ") if out else []) + self.evidence(part) + [(" ✓" if good else " ✗", "good" if good else "bad")]
            return out
        if isinstance(test, ast.UnaryOp) and isinstance(test.op, ast.Not):
            return self.evidence(test.operand)
        if isinstance(test, ast.Compare) and not self.is_none(test.comparators[0]):
            return say(V(self.worked(test)))
        test = test.left if isinstance(test, ast.Compare) else test
        value = self.m.value(test)
        if isinstance(value, Seq):
            return say(C(self.src(test)), " has ", V(count(value.total, "item"))) if value.total else \
                say(C(self.src(test)), " is empty")
        if isinstance(value, Map):
            return say(C(self.src(test)), " has ", V(count(value.total, "key"))) if value.total else \
                say(C(self.src(test)), " is empty")
        return say(C(self.src(test)), " is ", V(self.show(value))) if value is not MISSING else []

    @staticmethod
    def is_none(node) -> bool:
        return isinstance(node, ast.Constant) and node.value is None

    def reason(self) -> str:
        """The author's comment on this line, or else the condition that led here."""
        comment = self.program.comment(self.node)
        if comment:
            return "# " + comment
        parent, where = self.program.parent(self.node)
        if self.step.kind == "check" or not isinstance(parent, ast.If) or where not in ("body", "orelse"):
            return ""
        if where == "body":
            return "because " + self.phrase(parent.test)
        if self.program.is_elif(parent):
            return "because none of the checks above were true"
        return "because " + self.phrase(parent.test, False)

    # ── control flow ─────────────────────────────────────────────────────────

    def _check(self) -> Story:
        node, yes = self.node, self.step.result
        proof = self.evidence(node.test)
        for named in [n for n in ast.walk(node.test) if isinstance(n, ast.NamedExpr)][:1]:
            proof = say(N(named.target.id), " = ", *(self.formula(named.value) or self.where(named.value))) \
                + (say("   ", *proof) if named is not node.test else [])
        if isinstance(node, ast.While):
            if isinstance(node.test, ast.Constant):
                return Story("LOOP", "loop", say("Go around the loop again"))
            last = self.step.before.vid
            inside = last is not None and node.lineno < self.program.nodes[last].lineno <= node.end_lineno
            then = ("keep looping" if inside else "start looping") if yes else \
                self.leaving(node, "leave the loop" if inside else "skip the loop")
            return Story("CHECK", "check", self.question(node.test), proof, yes, then)
        if yes:
            then = self.plan(node.body[0])
        elif node.orelse:
            first = node.orelse[0]
            then = self.plan(first, "take the else part")
        else:
            then = self.skipping(node)
        return Story("CHECK", "check", self.question(node.test), proof, yes, then)

    def skipping(self, node, otherwise: str = "skip this part") -> str:
        """What comes after a statement: the next one, or whatever follows the block it is in."""
        ended = isinstance(node, LOOPS + (ast.While,))        # then the loop around it is another one
        while True:
            parent, where = self.program.parent(node)
            block = getattr(parent, where, None)
            if not isinstance(block, list):
                return otherwise
            here = next(n for n, other in enumerate(block) if other is node)
            if here + 1 < len(block):
                return self.plan(block[here + 1], otherwise)
            if isinstance(parent, ast.While):
                return "check the outer loop again" if ended else "check the loop again"
            if isinstance(parent, LOOPS):
                return "go to the next round" + (" of the outer loop" if ended else "")
            if isinstance(parent, FUNCTIONS):
                return "this call is done"
            if not isinstance(parent, ast.If):
                return otherwise
            node = parent

    def leaving(self, loop, how: str = "leave the loop") -> str:
        after = self.skipping(loop, "")
        return f"{how}, then {after}" if after and after != "this call is done" else how

    def plan(self, first, otherwise: str = "go inside") -> str:
        """What the code is about to do: the first statement of the part it goes into."""
        if isinstance(first, ast.Return):
            return "return" + (f" {self.src(first.value, 40)}" if first.value is not None else "")
        if isinstance(first, ast.If):
            return "make the next check"
        if isinstance(first, (ast.For, ast.While)):
            return "start the loop"
        if isinstance(first, ast.Break):
            loop = first
            while loop is not None and not isinstance(loop, (ast.For, ast.While)):
                loop = self.program.parent(loop)[0]
            return self.leaving(loop) if loop is not None else "leave the loop"
        if isinstance(first, ast.Pass):
            return "do nothing"
        if isinstance(first, ast.Delete):
            return f"delete {self.src(first.targets[0], 30)}"
        if isinstance(first, ast.Continue):
            return "skip to the next round"
        if isinstance(first, ast.AugAssign) and isinstance(first.op, (ast.Add, ast.Sub)):
            name, up = self.src(first.target, 24), isinstance(first.op, ast.Add)
            if name_of(first.target) and self.is_position(name_of(first.target)) and is_int(first.value, 1):
                return f"move {name} " + ("forward" if up else "back")
            return (f"add {self.src(first.value, 24)} to {name}" if up else f"take {self.src(first.value, 24)} away from {name}")
        if isinstance(first, ast.AugAssign):
            return f"update {self.src(first.target, 30)}"
        target = first.targets[0] if isinstance(first, ast.Assign) and len(first.targets) == 1 else \
            first.target if isinstance(first, ast.AnnAssign) and first.value is not None else None
        if isinstance(target, ast.Tuple):
            names = [self.src(t, 22) for t in target.elts if name_of(t) != "_"]
            values = [self.src(v, 22) for v in first.value.elts] if isinstance(first.value, ast.Tuple) else []
            return (f"swap {names[0]} and {names[1]}" if len(names) == 2 and values == names[::-1] else
                    f"work out {' and '.join(names)}" if 0 < len(names) < 4 else otherwise)
        if isinstance(target, (ast.Name, ast.Attribute, ast.Subscript)):
            name = self.src(target, 30)
            if isinstance(target, ast.Subscript) and self.makes_node(first.value) and self.trie_node(target) is not None:
                return f"add a node for {self.src(target.slice, 24)}"
            if isinstance(first.value, ast.Constant) and first.value.value is True and not name_of(target) \
                    and self.shape(target.value) == "trie":
                return "mark the end of the word"
            if isinstance(target, ast.Name) and isinstance(first.value, ast.Subscript) and self.trie_node(first.value) is not None:
                return f"move {name} down to {self.src(first.value.slice, 24)}"
            empty = {"List": "an empty list", "Dict": "an empty hash map", "set": "an empty set", "deque": "an empty queue",
                     "list": "an empty list", "dict": "an empty hash map"}.get(call_name(first.value) or type(first.value).__name__)
            if empty and not (getattr(first.value, "elts", None) or getattr(first.value, "keys", None) or getattr(first.value, "args", None)):
                return f"start {name} as {empty}"
            if isinstance(target, ast.Subscript) or len(self.src(first.value, 99)) > 28:
                simple = isinstance(first.value, (ast.Constant, ast.Name, ast.Subscript, ast.Attribute))
                return f"set {name} to {self.src(first.value, 28)}" if simple else f"work out {name}"
            moves = name_of(target) and self.is_position(name_of(target)) \
                or isinstance(first.value, ast.Attribute) and first.value.attr in LINKS and isinstance(target, ast.Name)
            if moves and isinstance(first.value, ast.Name):
                return f"move {name} to where {first.value.id} is"
            return f"{'move' if moves else 'set'} {name} to {self.src(first.value, 28)}"
        call = first.value if isinstance(first, ast.Expr) and isinstance(first.value, ast.Call) else None
        what = call_name(call)
        if self.own_call(call):
            return f"call {what}"
        if call and isinstance(call.func, ast.Attribute):
            owner, arg = self.src(call.func.value, 24), self.src(call.args[0], 24) if call.args else ""
            if call.args and self.copied(call.args[0]) is not None:
                arg = f"a copy of {self.src(self.copied(call.args[0]), 18)}"
            if what in ("append", "add", "appendleft") and arg:
                return f"add {arg} to {owner}" if "…" not in arg else f"add to {owner}"
            if what in ("pop", "popleft") and not arg:
                return f"take one out of {owner}"
            if what in ("remove", "discard") and arg:
                return f"remove {arg} from {owner}"
            if what in ("sort", "reverse"):
                return f"{what} {owner}"
        if what == "heappush" and len(call.args) == 2:
            return f"push onto {self.src(call.args[0], 24)}"
        if what.startswith("insort") and len(call.args) == 2:
            return f"insert {self.src(call.args[1], 24)} into {self.src(call.args[0], 24)}"
        if what == "heappop" and call.args:
            return f"take the smallest out of {self.src(call.args[0], 24)}"
        return otherwise

    def own_call(self, call) -> bool:
        """Does this call a function of the solution? self.items.pop() doesn't, not even in a method named pop."""
        return call_name(call) in self.program.functions and not (
            isinstance(call.func, ast.Attribute) and isinstance(self.m.value(call.func.value), (Seq, Map, str)))

    def recursive(self) -> bool:
        """Does this function call itself?"""
        return any(call_name(n) == self.m.scope.name for n in own_nodes(self.m.scope.node) if isinstance(n, ast.Call))

    def bindings(self, target) -> list:
        """i = 1, num = 7"""
        parts = []
        for n in ast.walk(target):
            if name_of(n) and name_of(n) != "_" and self.m.now(name_of(n)) is not MISSING \
                    and not any(isinstance(x, ast.Attribute) for x in ast.walk(n)):
                parts.append(say(N(name_of(n)), " = ", V(self.show(self.m.now(name_of(n))))))
        return join(parts, ", ")

    def _round(self):
        """(which round of the loop this is, how many there are or None, what it goes through)"""
        position, total = next((layer.loops[self.node.vid] for layer in reversed(self.step.layers)
                                if self.node.vid in layer.loops), (0, None))
        pointer = next((p for p in self.m.scope.pointers if p.loop == self.node.vid), None)
        name = pointer.container if pointer else None
        items = self.m.now(name) if name else MISSING
        if total is None and isinstance(items, (Seq, Map)):
            total = items.total - (pointer.offset if pointer else 0)
        return position, total, name

    def _next(self) -> Story:
        position, total, name = self._round()
        values = self.bindings(self.node.target)
        lead = "Start the loop" if position == 0 else "Next round"
        title = say(lead, ": ", *values) if values else say(lead)
        detail = say(f"round {position + 1}" + (f" of {total}" if total else ""))
        if name:
            detail += say(", going through ", N(name))
        return Story("LOOP", "loop", title, detail)

    def _end(self) -> Story:
        (position, _total, name), after = self._round(), self.skipping(self.node, "")
        if position == 0:
            return Story("LOOP", "loop", say("Nothing to loop over"), say("so the loop is skipped"), then=after)
        return Story("LOOP", "loop", say("The loop is finished"),
                     say("nothing left in ", N(name)) if name else say("that was the last round"), then=after)

    def arguments(self, call) -> list:
        parts = [say(N(k), " = ", V(self.show(v, 24))) for k, v in call.args.items()
                 if is_scalar(v) or isinstance(v, Ref) or isinstance(v, Seq) and v.kind == "tuple"]
        return join(parts, ", ")

    def _call(self) -> Story:
        call = self.step.calls[-1]
        name = call.scope[0]
        if len(self.step.calls) == 1:
            if self.problem.design:
                args = join([say(N(k), " = ", V(self.show(v))) for k, v in call.args.items()], ", ")
                if name == "__init__":
                    return Story("CALL", "call", say("Create a ", N(self.problem.entry), *(say(" with ", *args) if args else [])))
                return Story("CALL", "call", say("Call ", N(name), *(say(" with ", *args) if args else [])))
            args = join([say(N(k), " = ", V(self.show(v, 40))) for k, v in call.args.items()])
            return Story("START", "start", say("Run ", N(name), " with ", *args) if args else say("Run ", N(name)))
        args = self.arguments(call)
        depth = sum(c.scope == call.scope for c in self.step.calls)
        detail = say(f"{name} is now {depth} calls deep") if depth > 1 else []
        return Story("CALL", "call", say("Call ", N(name), *(say(" with ", *args) if args else [])), detail)

    def _return(self) -> Story:
        call, value = self.step.calls[-1], self.step.result
        node = self.node
        name, outermost = call.scope[0], len(self.step.calls) == 1
        detail = self.formula(node.value) if isinstance(node, ast.Return) and node.value is not None else []
        if outermost and self.problem.design:
            if name == "__init__":
                return Story("RETURN", "return", say("The ", N(self.problem.entry), " is ready"))
            expected = self.problem.expected[self.step.turn] if self.problem.has_expected else None
            title = say(N(name), " returns ", V(self.show(value))) if value is not None or expected is not None else \
                say(N(name), " is done")
            return Story("RETURN", "return", title, detail)
        if outermost:
            if value is None and self.outcome.where:
                return Story("RETURN", "return", say("Finished: ", N(self.outcome.where), " was changed in place"))
            return Story("RETURN", "return", say("Return ", V(self.show(value, 60))), detail,
                         then="that's the answer" if self.step.turn == len(self.problem.calls) - 1 else "")
        if value is None and not (isinstance(node, ast.Return) and node.value is not None):
            args = self.arguments(call)
            return Story("RETURN", "return", say(N(name), "(", *args, ") is done"), say("go back to where it was called"))
        args = self.arguments(call)
        return Story("RETURN", "return", say(N(name), "(", *args, ") returns ", V(self.show(value, 50))), detail)

    def _done(self) -> Story:
        got, p = self.outcome, self.problem
        if p.design:
            right = p.has_expected and len(self.run.answers) == len(p.expected) and got.verdict == "match"
            return Story("DONE", "done", say("All ", V(count(len(p.calls), "call")), " are done"),
                         say(("every answer matches the example", "good")) if right else
                         say(("some answers differ from the example", "bad")) if got.verdict == "differs" else [])
        value = self.run.value if not got.where else None
        shown = self.show(value, 60) if value is not None and not isinstance(value, Ref) else show_plain(got.value)
        title = say(N(got.where), " is now ", V(shown)) if got.where else say("The answer is ", V(shown))
        verdict = {
            "match": say(("matches the expected output", "good")),
            "reordered": say(("matches the expected output, in a different order", "good")),
            "another": say(("a different answer than the example, which is allowed here", "good")),
            "differs": say(("but the example expects ", "bad"), V(p.expected_text)),
        }.get(got.verdict, say("not checked against the example" if p.example_no else "your own input has no expected answer"))
        if got.start:
            verdict = say(N(got.start[0]), " starts with ", V(show_plain(got.start[1])))
        if isinstance(p.expected, Prefix) and got.verdict != "differs":
            verdict = say(("matches the expected output: ", "good"), V(p.expected_text))
        return Story("DONE", "done", title, verdict)

    def _error(self) -> Story:
        return Story("ERROR", "error", say("The code crashed"), say((self.run.error or "", "bad")))

    def _stopped(self) -> Story:
        return Story("STOP", "error", say(f"Stopped after {(n := len(self.run.steps) - 1)} step{'s' * (n != 1)}"),
                     say("this example runs longer than the recorder follows"))

    # ── ordinary statements ──────────────────────────────────────────────────

    def _line(self) -> Story:
        node = self.node
        handler = {ast.Assign: self._assign, ast.AnnAssign: self._assign, ast.AugAssign: self._augment,
                   ast.Expr: self._expression, ast.Delete: self._delete}.get(type(node))
        if handler:
            return handler()
        if isinstance(node, ast.pattern):
            return self._case()
        fixed = {ast.Break: ("LEAVE", "move", "Leave the loop"), ast.Continue: ("SKIP", "move", "Skip to the next round"),
                 ast.Pass: ("PASS", "move", "Nothing to do here"), ast.Raise: ("ERROR", "error", "Raise an error"),
                 ast.Assert: ("CHECK", "check", "This must be true")}.get(type(node))
        tag, mood, text = fixed or ("RUN", "set", self.src(node))
        return Story(tag, mood, say(text))

    def _case(self) -> Story:
        """The case of a match statement that fits."""
        subject = self.program.parent(self.program.parent(self.node)[0])[0].subject
        rest = isinstance(self.node, ast.MatchAs) and self.node.name is None and self.node.pattern is None
        title = say("None of the other cases fit ", *self.where(subject)) if rest else \
            say(*self.where(subject), " fits ", C(f"case {self.src(self.node)}"))
        return Story("MATCH", "check", title, say("that is ", C(self.src(subject))))

    def is_position(self, name: str) -> bool:
        return any(p.var == name and isinstance(self.m.now(p.container), (Seq, str)) for p in self.m.scope.pointers) or \
            any(name in triple for triple in self.m.scope.searches)

    def where(self, node, limit: int = 40) -> list:
        """A value for a sentence: 'node 3', '"abc"'"""
        value = self.m.value(node)
        return say(V(self.show(value, limit))) if value is not MISSING else say(C(self.src(node, limit)))

    def taking(self, node):
        """(sentence about where the value comes from) for pop, popleft and heappop, else None"""
        name = call_name(node)
        if name in ("heappop", "heappushpop", "heapreplace") and node.args:
            return say("Take the smallest item ", *self.where(node), " out of ", N(self.src(node.args[0])))
        if name not in ("pop", "popleft") or not isinstance(node.func, ast.Attribute):
            return None
        owner = self.src(node.func.value)
        held = self.m.value(node.func.value)
        if isinstance(held, Map):
            return say("Remove the key ", *self.where(node.args[0]), " from ", N(owner)) if node.args else None
        if name == "popleft" or node.args and is_int(node.args[0], 0):
            return say("Take ", *self.where(node), " from the front of ", N(owner))
        if node.args and not is_int(node.args[0], -1):
            return say("Remove ", *self.where(node), " from ", N(owner))
        return say("Pop ", *self.where(node), " off the top of ", N(owner))

    def describe(self, value) -> list:
        """A container in a few words: a list of 8 zeros, a 6 by 4 grid"""
        items = value.items if isinstance(value, Seq) and value.kind == "list" else ()
        if len(items) > 3 and is_scalar(items[0]) and all(x == items[0] and type(x) is type(items[0]) for x in items):
            return say("a list of ", V(str(value.total)), " ", V({0: "zeros", 1: "ones"}.get(items[0], "")
                                                                  if is_whole(items[0]) and items[0] in (0, 1)
                                                                  else f"× {self.show(items[0])}"))
        rows = [x for x in items if isinstance(x, Seq) and x.kind == "list"]
        if len(rows) > 1 and len(rows) == len(items) and len({r.total for r in rows}) == 1 and rows[0].total > 1:
            flat = {x for r in rows for x in r.items if is_scalar(x)}
            of = say(" filled with ", V(self.show(*flat))) if len(flat) == 1 else []
            return say("a grid of ", V(str(value.total)), " rows and ", V(str(rows[0].total)), " columns", *of)
        return say(V(self.show(value)))

    def change(self, name: str, old, new, position: bool) -> list:
        """One variable's change as a sentence."""
        if isinstance(new, (Seq, Map)):
            empty = "an empty hash map" if isinstance(new, Map) else EMPTY[new.kind]
            return say("Start ", N(name), " as ", empty) if not new.total else \
                say("Set ", N(name), " to ", *self.describe(new))
        if isinstance(new, Ref) or new is None and isinstance(old, Ref):
            if new is None:
                return say(N(name), " runs off the end: it is now ", V("None"))
            return say("Move " if isinstance(old, Ref) else "Put ", N(name), " to " if isinstance(old, Ref) else " at ",
                       V(self.show(new)))
        if old is MISSING:
            return say("Set ", N(name), " to ", V(self.show(new)))
        if old == new and type(old) is type(new):
            return say(N(name), " stays ", V(self.show(new)))
        verb = "Move" if position and is_whole(old) and is_whole(new) else "Change"
        return say(f"{verb} ", N(name), " from ", V(self.show(old, 30)), " to ", V(self.show(new, 40)))

    def _assign(self) -> Story:
        node = self.node
        targets = node.targets if isinstance(node, ast.Assign) else [node.target]
        target, value = targets[0], node.value
        if isinstance(target, (ast.Tuple, ast.List)):
            return self._assign_several(target, value)
        if len(targets) > 1:
            names = join([say(N(self.src(t))) for t in targets])
            return Story("SET", "set", say("Set ", *names, " to ", *self.where(value)))
        if isinstance(target, ast.Subscript):
            return self._assign_item(target, value)
        if isinstance(target, ast.Attribute) and not name_of(target):
            return self._assign_link(target, value)
        name, shown = name_of(target), self.src(target)
        old, new = self.m.was(target), self.m.now(target)
        taken = self.taking(value)
        if taken:
            return Story("TAKE", "take", say(*taken, ", call it ", N(shown)))
        if any(name == mid for _lo, mid, _hi in self.m.scope.searches):
            return Story("LOOK", "check", say("Look at the middle: ", N(name), " = ", V(self.show(new))), self.formula(value))
        if isinstance(new, Ref) and self.makes_node(value):
            title = say("Start ", N(shown), " as an empty trie") if self.kind(new) == "trie" else \
                say("Make a new ", V(self.show(new)), ", call it ", N(shown))
            return Story("SET", "set", title)
        title = self.change(shown, old, new, self.is_position(name))
        moved = title[0][0].startswith("Move") or " runs off" in "".join(t for t, _ in title)
        detail = self.formula(value)
        if self.own_call(value):
            detail = say(C(self.src(value)), " returned ", V(self.show(self.m.value(value))))
        return Story("MOVE" if moved else "SET", "move" if moved else "set", title, detail)

    def _assign_several(self, target, value) -> Story:
        names = [name_of(t) or self.src(t) for t in target.elts]
        if isinstance(value, ast.Tuple) and len(value.elts) == len(target.elts):
            texts = [self.src(t) for t in target.elts]
            if len(texts) == 2 and [self.src(v) for v in value.elts] == texts[::-1]:
                first, second = ([N(self.spot(t)), " (", V(self.short(v)), ")"]
                                 for t, v in zip(target.elts, reversed(value.elts)))
                return Story("SWAP", "move", say("Swap ", *first, " and ", *second))
            parts, why = [], []
            for t, v in zip(target.elts, value.elts):
                if name_of(t):
                    old, new = self.m.was(name_of(t)), self.m.now(name_of(t))
                    if old is not MISSING and old != new and is_scalar(old) and is_scalar(new):
                        parts.append(say(N(name_of(t)), " ", V(self.show(old, 20)), " → ", V(self.show(new, 24))))
                    else:
                        parts.append(say(N(name_of(t)), " = ", V(self.show(new, 30))))
                elif isinstance(t, ast.Attribute):
                    parts.append(say(*self.who(t.value), f".{t.attr} → ", *self.where(v, 24)))
                else:
                    parts.append(say(N(self.spot(t)), " = ", *self.where(v, 24)))
                if not isinstance(v, (ast.Constant, ast.Name, ast.Attribute)):
                    why.append(self.formula(v))
            return Story("SET", "set", say("Together: " if len(parts) > 2 else "", *join(parts, ", ")),
                         next((w for w in why if w), []))
        bound = join([say(N(n), " = ", V(self.show(self.m.now(n), 24))) for n in names if self.m.now(n) is not MISSING], ", ")
        taken = self.taking(value)
        if taken:
            return Story("TAKE", "take", taken, bound)
        return Story("SET", "set", say("Unpack ", *self.where(value)), bound)

    def _assign_item(self, target, value) -> Story:
        root, path = root_and_path(target)
        held = self.m.value(target.value)
        key, new = self.short(target.slice), self.m.value(value)
        spot, above = self.spot(target), self.trie_node(target)
        if above is not None and self.makes_node(value):
            if isinstance(held, Seq) and held.total == 26 and is_whole(self.m.value(target.slice)):
                key = f'"{chr(97 + self.m.value(target.slice))}"'
            return Story("ADD", "add", say("Add a node for ", V(key), " below ", V(self.show(self.m.value(above)))))
        if above is target.value and new is True:
            return Story("SET", "set", say("Mark ", V(self.show(self.m.value(above))), " as the end of a word"))
        now = self.show(new, 36) if new is not MISSING else self.src(value, 36)
        if isinstance(new, Ref) and isinstance(self.m.value(target.slice), Ref) and self.nodes[new.nid].made:
            now = f"the new {now}"                            # copies[node] = Node(node.val)
        if isinstance(held, Map):
            old = next((v for k, v in held.items if k == self.m.value(target.slice)), MISSING)
            if old is MISSING:
                return Story("ADD", "add", say("Put ", V(key), " → ", V(now), " into ", N(self.src(target.value, 30))),
                             self.formula(value))
        else:
            old = MISSING
            index = self.m.value(target.slice)
            if isinstance(held, Seq) and is_whole(index) and -len(held.items) <= index < len(held.items):
                old = held.items[index]
        if old is MISSING or not is_scalar(old):
            title = say("Set ", N(spot), " to ", V(now))
        elif old == new:
            title = say(N(spot), " stays ", V(now))
        else:
            title = say("Change ", N(spot), " from ", V(self.show(old, 24)), " to ", V(now))
        return Story("SET", "set", title, self.formula(value))

    def who(self, node) -> list:
        """A linked object: 'node 3', or the variable's name when the object has no value of its own."""
        text = self.show(self.m.value(node)) if self.m.value(node) is not MISSING else "node"
        if text == "node" or self.m.value(node) is None:
            return say(N(self.src(node)))
        return say(N(self.src(node)), " (", V(text), ")") if name_of(node) else say(V(text))

    def _assign_link(self, target, value) -> Story:
        spot, new = N(self.src(target)), self.m.value(value)
        if target.attr not in LINKS:
            if new is True and self.shape(target.value) == "trie":
                return Story("SET", "set", say("Mark ", V(self.show(self.m.value(target.value))), " as the end of a word"))
            return Story("SET", "set", say("Set ", spot, " to ", *self.where(value)))
        one, two = self.who(target.value), self.who(value)
        if target.attr in ("left", "right") and self.shape(target.value) == "tree":
            if new is None:
                return Story("LINK", "link", say(*one, f" has no {target.attr} child now"))
            return Story("LINK", "link", say("Make ", *two, f" the {target.attr} child of ", *one))
        start, end = self.show(self.m.value(target.value)), "nothing" if new is None else self.show(new)
        title = say("Point ", spot, " at ", N(self.src(value)))
        return Story("LINK", "link", title, say(V(start), " → ", V(end)) if start != end else [])

    def shape(self, node) -> str:
        return self.kind(self.m.value(node))

    def kind(self, value) -> str:
        return self.nodes[value.nid].shape if isinstance(value, Ref) and value.nid in self.nodes else ""

    def trie_node(self, target):
        """The trie node in node.children[letter] or node[letter], else None."""
        owner = target.value
        if isinstance(owner, ast.Attribute) and owner.attr == "children" and self.shape(owner) != "trie":
            owner = owner.value
        return owner if self.shape(owner) == "trie" else None

    @staticmethod
    def makes_node(value) -> bool:
        """TrieNode(), ListNode(0) or, for tries made of dictionaries, {}"""
        return call_name(value)[:1].isupper() or isinstance(value, ast.Dict) and not value.keys or call_name(value) == "dict"

    def _augment(self) -> Story:
        node = self.node
        name = name_of(node.target)
        amount = self.m.value(node.value)
        if name:
            old, new, text = self.m.was(node.target), self.m.now(node.target), self.src(node.target)
        else:
            text = self.spot(node.target)
            path = self.m.writes[0] if self.m.writes else None
            old, new = (self.item(self.m.was(path[0]), path[1]), self.item(self.m.now(path[0]), path[1])) if path else (MISSING, MISSING)
        change = say("it stays ", V(self.show(new, 40))) if old is not MISSING and old == new else \
            say(V(self.show(old, 30)), " → ", V(self.show(new, 40))) if old is not MISSING and new is not MISSING else \
            say("now ", V(self.show(new, 40))) if new is not MISSING else []
        by = V(self.show(amount, 30)) if amount is not MISSING else C(self.src(node.value, 30))
        why = self.formula(node.value)
        step = why if why and not isinstance(node.value, (ast.Subscript, ast.Attribute)) else []
        op = type(node.op)
        if name and self.is_position(name) and is_whole(old) and is_whole(new) and op in (ast.Add, ast.Sub):
            return Story("MOVE", "move", say("Move ", N(text), " from ", V(str(old)), " to ", V(str(new))), step)
        if op is ast.Add and (isinstance(old, str) or isinstance(new, str)):
            return Story("ADD", "add", say("Add ", by, " to the end of ", N(text)), change)
        if op is ast.Add and isinstance(new, Seq):
            return Story("ADD", "add", say("Add ", by, " to the end of ", N(text)))
        sentence = {
            ast.Add: say("Add ", by, " to ", N(text)), ast.Sub: say("Take ", by, " away from ", N(text)),
            ast.Mult: say("Multiply ", N(text), " by ", by), ast.Div: say("Divide ", N(text), " by ", by),
            ast.FloorDiv: say("Divide ", N(text), " by ", by, ", rounding down"),
            ast.Mod: say("Keep the remainder of ", N(text), " divided by ", by),
            ast.LShift: say("Shift ", N(text), " left by ", by), ast.RShift: say("Shift ", N(text), " right by ", by),
            ast.BitXor: say("XOR ", N(text), " with ", by), ast.BitAnd: say("AND ", N(text), " with ", by),
            ast.BitOr: say("OR ", N(text), " with ", by),
        }.get(op, say("Update ", N(text)))
        return Story("ADD" if op is ast.Add else "SET", "add" if op is ast.Add else "set", say(*sentence, ": ", *change) if change else sentence, step)

    @staticmethod
    def item(value, path):
        """The item at a path inside a frozen container."""
        for index in path:
            if isinstance(value, Map):
                value = next((v for k, v in value.items if k == index), MISSING)
            elif isinstance(value, Seq) and is_whole(index) and -len(value.items) <= index < len(value.items):
                value = value.items[index]
            else:
                return MISSING
        return value

    def _delete(self) -> Story:
        target = self.node.targets[0]
        if isinstance(target, ast.Subscript):
            return Story("TAKE", "take", say("Remove ", V(self.short(target.slice)), " from ", N(self.src(target.value))))
        return Story("TAKE", "take", say("Delete ", N(self.src(target))))

    def _expression(self) -> Story:
        call = self.node.value
        name = call_name(call)
        if not isinstance(call, ast.Call):
            return Story("RUN", "set", say(C(self.src(call))))
        if self.own_call(call):
            here = self.step.calls[-1]
            return Story("BACK", "call", say("Back in ", N(here.scope[0]), "(", *self.arguments(here), ")"),
                         say(C(self.src(call)), " is done"))
        taken = self.taking(call)
        if taken:
            owner = name_of(call.func.value) if isinstance(call.func, ast.Attribute) else None
            if owner and name == "pop" and not call.args and owner not in self.program.stacks and "Pop" in taken[0][0]:
                taken = say("Undo: take ", *self.where(call), " back out of ", N(owner)) if self.recursive() else \
                    say("Remove ", *self.where(call), " from the ", "back" if owner in self.program.queues else "end", " of ", N(owner))
            return Story("TAKE", "take", taken)
        if name == "heappush" and len(call.args) == 2:
            return Story("ADD", "add", say("Push ", *self.where(call.args[1]), " into ", N(self.src(call.args[0]))),
                         self.build_up(call.args[1]))
        if name.startswith("insort") and len(call.args) == 2:
            return Story("ADD", "add", say("Insert ", *self.where(call.args[1]), " into ", N(self.src(call.args[0]))),
                         say("at the place that keeps it sorted"))
        if name == "heapify" and call.args:
            return Story("SET", "set", say("Turn ", N(self.src(call.args[0])), " into a heap"), say("so the smallest item is on top"))
        if not isinstance(call.func, ast.Attribute):
            return Story("RUN", "set", say("Run ", C(self.src(call))))
        owner = self.spot(call.func.value)
        arg = call.args[0] if call.args else None
        if name in ("append", "add", "appendleft") and arg is not None:
            root = name_of(call.func.value)
            if root in self.program.stacks:
                title = say("Push ", *self.where(arg), " onto ", N(owner))
            elif name == "appendleft":
                title = say("Add ", *self.where(arg), " to the front of ", N(owner))
            elif root in self.program.queues:
                title = say("Add ", *self.where(arg), " to the back of ", N(owner))
            else:
                held = self.m.value(call.func.value)
                known = name == "add" and isinstance(held, Seq) and self.m.value(arg) in held.items
                title = say(N(owner), " already has ", *self.where(arg)) if known else \
                    say("Add ", *self.where(arg), " to ", N(owner))
            return Story("ADD", "add", title, self.build_up(arg) or self.holds(root, self.m.value(arg)))
        sentence = {
            "remove": say("Remove ", *(self.where(arg) if arg is not None else []), " from ", N(owner)),
            "discard": say("Remove ", *(self.where(arg) if arg is not None else []), " from ", N(owner)),
            "extend": say("Add all of ", *(self.where(arg) if arg is not None else []), " to ", N(owner)),
            "update": say("Add all of ", *(self.where(arg) if arg is not None else []), " to ", N(owner)),
            "sort": say("Sort ", N(owner)), "reverse": say("Reverse ", N(owner)), "clear": say("Empty ", N(owner)),
        }.get(name)
        if name == "insert" and len(call.args) == 2:
            sentence = say("Insert ", *self.where(call.args[1]), " into ", N(owner), " at position ", *self.where(arg))
        if not sentence:
            return Story("RUN", "set", say("Run ", C(self.src(call))))
        detail = []
        if name in ("sort", "reverse") and name_of(call.func.value):
            detail = say("now ", V(self.show(self.m.now(name_of(call.func.value)), 70)))
        key = next((k.value for k in call.keywords if k.arg == "key"), None)
        if name == "sort" and isinstance(key, ast.Lambda):
            sentence += say(" by ", C(self.src(key.body)))
        mood = "take" if name in ("remove", "discard", "clear") else "add" if name in ("extend", "update", "insert") else "set"
        return Story({"take": "TAKE", "add": "ADD", "set": "SET"}[mood], mood, sentence, detail)

    def holds(self, container: str | None, position) -> list:
        """'temperatures[3] is 71', for a stack or queue of positions."""
        other = self.program.positions.get(container)
        there = self.item(self.m.now(other), (position,)) if other and is_whole(position) else MISSING
        return say(N(f"{other}[{position}]"), " is ", V(self.show(there))) if there is not MISSING else []

    def build_up(self, node) -> list:
        """Where an added value comes from, when it was worked out on the spot."""
        if isinstance(node, (ast.Tuple, ast.List)):
            source, value = self.src(node, 50), self.m.value(node)
            return say(C(source), " = ", V(self.show(value))) if value is not MISSING and source != self.show(value) else []
        return self.formula(node)


def show_plain(value) -> str:
    """A live value that is already in plain list form."""
    from .values import Freezer
    return show(Freezer().freeze(value), limit=60)
