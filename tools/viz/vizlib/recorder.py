"""Runs a solution and records what every statement did."""

from __future__ import annotations

import ast
import contextlib
import io
import os
import signal
import sys
import threading
import time
import traceback
import warnings
from dataclasses import dataclass, field
from typing import Any

from . import given
from .code import Program, call_name
from .loader import PREVIOUS, Problem, VizError
from .values import LINKS, Freezer, is_hidden, is_node, is_own


@dataclass(frozen=True)
class Layer:
    """The variables of one running function (or the attributes of self) at one moment."""
    scope: tuple                             # Scope.key, or ("self", class name)
    call: int                                # which call of the function
    vars: dict
    loops: dict                              # for-loop -> (position, how many or None)


@dataclass(frozen=True)
class Call:
    number: int
    scope: tuple
    args: dict
    spot: tuple | None = None                # (node, link) when it was called on a child that doesn't exist


@dataclass
class Step:
    kind: str                                # call, line, check, next, end, return, done, error or stopped
    vid: int | None                          # the statement it is about
    layers: tuple                            # every running function, outermost first
    nodes: dict                              # linked objects: {number: Node}
    values: dict                             # what each part of the statement evaluated to: {vid: value}
    result: Any                              # what was returned, or whether a check passed
    before: "Step"                           # the step whose state this statement started from
    calls: tuple                             # the running calls, outermost first
    turn: int = 0                            # which call of a class-design example this belongs to
    line: int | None = None                  # for errors


@dataclass
class Run:
    steps: list = field(default_factory=list)
    result: Any = None                       # live, as the solution returned it
    answers: list = field(default_factory=list)   # what each call of a class-design example returned
    arguments: dict = field(default_factory=dict)
    value: Any = None                        # the result, frozen
    error: str | None = None
    truncated: bool = False


class _Stop(BaseException):
    """Raised inside the solution to end a run that is too long."""


class _NoKeyboard(io.StringIO):
    """What a solution reads from: the keys belong to the player, so input() is an error instead of a silent wait."""

    def readline(self, *_):
        raise EOFError("the solution asks for keyboard input, which it can't get here")

    read = readlines = __next__ = readline


@contextlib.contextmanager
def _alarm(seconds: float):
    """Raises _Stop after this long, even in the middle of a statement. Without timers (Windows, other threads) only
    the recorder's own check between two statements is left."""
    if not hasattr(signal, "setitimer") or threading.current_thread() is not threading.main_thread():
        yield
        return

    def ring(*_):
        raise _Stop
    before = signal.signal(signal.SIGALRM, ring)
    signal.setitimer(signal.ITIMER_REAL, max(0.01, seconds), 0.5)       # again, in case the solution catches it
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, before)


class _Running:
    """A function call in progress."""

    def __init__(self, frame, scope, number):
        self.frame, self.scope, self.number = frame, scope, number
        self.quiet = False
        self.loops: dict = {}
        self.values: dict = {}
        self.args: dict = {}
        self.spot: tuple | None = None
        self.before: Step | None = None


class Recorder:
    def __init__(self, program: Program, max_steps: int, max_seconds: float):
        self.program, self.max_steps, self.deadline = program, max_steps, time.monotonic() + max_seconds
        self.freezer = Freezer()
        self.steps: list = []
        self.stack: list = []
        self.scopes: dict = {}               # code object -> Scope
        self.inputs: list = []               # always drawn, even when no variable refers to them any more
        self.on = False
        self.number = self.turn = 0

    def hooks(self) -> dict:
        return {"_viz_" + name: getattr(self, "on_" + name)
                for name in ("val", "test", "each", "next", "done", "call", "return")}

    # ── called by the solution ───────────────────────────────────────────────

    def on_val(self, vid, value):
        if self.on:
            self._running(sys._getframe(1)).values[vid] = self.freezer.freeze(value)
        return value

    def on_test(self, vid, value):
        if self.on:
            self._step("check", vid, self._running(sys._getframe(1)), bool(value))
        return value

    def on_each(self, vid, items):
        if not self.on:
            return items
        running = self._running(sys._getframe(1))
        total = len(items) if hasattr(items, "__len__") else None

        def walk():
            n = -1
            for n, item in enumerate(items):
                running.loops[vid] = (n, total)
                yield item
            running.loops[vid] = (n + 1, total)
            self._step("end", vid, running)
            running.loops.pop(vid, None)
        return walk()

    def on_next(self, vid):
        if self.on:
            self._step("next", vid, self._running(sys._getframe(1)))

    def on_done(self, vid):
        if self.on:
            self._step("line", vid, self._running(sys._getframe(1)))

    def on_call(self, vid):
        if self.on:
            node, frame = self.program.nodes[vid], sys._getframe(1)
            self.scopes[frame.f_code] = self.program.scopes[(node.name, node.lineno)]
            running = self._running(frame)
            running.quiet = running.scope.name == "__init__" and len(self.stack) > 1   # Trie() inside insert()
            running.args = {k: self.freezer.freeze(frame.f_locals[k]) for k in running.scope.params
                            if k in frame.f_locals and not is_hidden(k, frame.f_locals[k])}
            running.spot = self._spot(self.stack[-2]) if len(self.stack) > 1 else None
            self._step("call", vid, running)

    def on_return(self, vid, value):
        if self.on:
            running = self._running(sys._getframe(1))
            self._step("return", vid, running, self.freezer.freeze(value), [value])
            self.stack.remove(running)
        return value

    def _spot(self, caller) -> tuple | None:
        """dfs(root.left) without a left child: where in the picture that is."""
        call = None
        for vid in reversed(list(caller.values)):
            call, part = self.program.parent(self.program.nodes[vid])
            if isinstance(call, ast.Call) and part == "args":
                break
        else:
            return None
        for arg in call.args:
            if isinstance(arg, ast.Attribute) and arg.attr in LINKS and isinstance(arg.value, ast.Name):
                owner = caller.frame.f_locals.get(arg.value.id)
                return (self.freezer.number(owner), arg.attr) if is_node(owner) and caller.values.get(arg.vid, 0) is None \
                    else None
        return None

    # ── bookkeeping ──────────────────────────────────────────────────────────

    def _running(self, frame) -> _Running:
        """The record of a call. Calls above it in the stack were left by an exception."""
        for n in range(len(self.stack) - 1, -1, -1):
            if self.stack[n].frame is frame:
                del self.stack[n + 1:]
                return self.stack[n]
        self.number += 1
        self.stack.append(_Running(frame, self.scopes[frame.f_code], self.number))
        return self.stack[-1]

    def _step(self, kind, vid, running, result=None, extra=()):
        if len(self.steps) >= self.max_steps or time.monotonic() > self.deadline:
            raise _Stop
        if running.quiet:
            return
        around = self.program.loops_around[vid]
        running.loops = {k: v for k, v in running.loops.items() if k in around}     # left by break
        layers, nodes = self._look(extra)
        calls = tuple(Call(r.number, r.scope.key, r.args, r.spot) for r in self.stack)
        step = Step(kind, vid, layers, nodes, running.values, result, running.before, calls, self.turn)
        step.before = step.before or step
        self.steps.append(step)
        running.values, running.before = {}, step

    def _look(self, extra=()):
        layers, owners, roots = [], set(), [*self.inputs, *extra]
        latest = {r.scope.key: r for r in self.stack}
        for r in self.stack:
            local = dict(r.frame.f_locals)
            me = local.get("self")
            if is_own(me) and id(me) not in owners:
                owners.add(id(me))
                if is_node(me):
                    roots.append(me)
                    layers.append(Layer(("self", type(me).__name__), 0, {"self": self.freezer.freeze(me)}, {}))
                    me = None
                found = {k: self._freeze(k, v) for k, v in vars(me).items() if not is_hidden(k, v)} if me else {}
                roots.extend(vars(me).values() if me else ())
                if found:
                    layers.append(Layer(("self", type(me).__name__), 0, found, {}))
            data = {k: v for k, v in local.items() if k in r.scope.bound and not is_hidden(k, v)}
            roots.extend(data.values())
            if latest[r.scope.key] is r:
                layers.append(Layer(r.scope.key, r.number, {k: self._freeze(k, v) for k, v in data.items()}, dict(r.loops)))
        return tuple(layers), self.freezer.nodes(roots)

    def _freeze(self, name: str, value):
        if name in self.program.descended:
            self.freezer.adopt(value)
        return self.freezer.freeze(value)

    def finish(self, kind, line=None):
        """A last step, after everything has run."""
        last = self.steps[-1]
        self.steps.append(Step(kind, None, last.layers, last.nodes, {}, None, last, (), self.turn, line))


def run(problem: Problem, max_steps: int = 3000, max_seconds: float = 10.0) -> Run:
    program, out = problem.program, Run()
    rec = Recorder(program, max_steps, max_seconds)
    ns = {**given.prelude(problem.values), **rec.hooks()}
    typed = sys.stdin
    sys.stdin = _NoKeyboard()
    try:
        return _run(problem, rec, ns, out, max_seconds)
    finally:
        sys.stdin = typed


def _run(problem: Problem, rec: Recorder, ns: dict, out: Run, max_seconds: float) -> Run:
    program = problem.program
    with contextlib.redirect_stdout(io.StringIO()):           # a solution's own prints would land in the picture
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                with _alarm(max_seconds):
                    exec(program.compile(), ns)
            main = ns[program.main.name]
            target = main if problem.design or not isinstance(main, type) else main()
        except _Stop:
            raise VizError(f"loading {os.path.basename(problem.path)} takes more than {max_seconds:g} seconds") from None
        except (Exception, SystemExit) as e:
            raise VizError(f"error while loading {os.path.basename(problem.path)}: {type(e).__name__}: {e}")
        limit = sys.getrecursionlimit()
        sys.setrecursionlimit(max(limit, 20000))
        try:
            with _alarm(rec.deadline - time.monotonic()):
                _go(problem, ns, rec, target, out)
        except _Stop:
            out.truncated = True
        except (Exception, SystemExit) as e:
            out.error = f"{type(e).__name__}: {e}"
            lines = [f.lineno for f in traceback.extract_tb(e.__traceback__) if f.filename == program.path]
            rec.on = False
            if rec.steps:
                rec.finish("error", lines[-1] if lines else None)
        finally:
            rec.on = False
            sys.setrecursionlimit(limit)
    if not rec.steps:
        raise VizError(out.error or out.truncated and "the solution takes too long" or "the solution ran without executing any lines")
    if not out.error:
        rec.finish("stopped" if out.truncated else "done")
    out.steps = _tidy(program, rec.steps)
    out.value = rec.freezer.freeze(out.result)
    return out


def _tidy(program: Program, steps: list) -> list:
    """A call made only for its effect ends twice: when the function finishes, and when its caller goes on.
    Keep one of the two."""
    out: list = []
    for step in steps:
        last = out[-1] if out else None
        if step.kind == "line" and last is not None and last.kind == "return" and last.result is None:
            node = program.nodes[step.vid]
            if isinstance(node, ast.Expr) and last.calls and call_name(node.value) == last.calls[-1].scope[0]:
                if isinstance(program.nodes[last.vid], ast.Return):
                    continue
                out.pop()
        out.append(step)
    return out


def _go(problem: Problem, ns: dict, rec: Recorder, target, out: Run):
    if problem.design:
        out.arguments = {}
        for rec.turn, (name, args) in enumerate(problem.calls):
            rec.on = True
            if rec.turn == 0:
                target, answer = target(*args), None
            else:
                answer = getattr(target, name)(*args)
            rec.on = False
            rec.stack.clear()
            out.answers.append(given.to_plain(answer))
        out.result = out.answers
        return
    entry, names = problem.calls[0]
    if given.joined_names(problem.values):
        live = dict(zip(names, given.join(problem.values, ns)))
    else:
        live = given.build({p: problem.values[n] for p, n in names.items()}, problem.annotations.get(entry, {}), ns)
    out.arguments = live
    rec.inputs = list(live.values())
    rec.freezer.nodes(rec.inputs)                             # number the input's nodes first, in order
    rec.freezer.given = len(rec.freezer.objects)
    for rec.turn, (name, args) in enumerate(problem.calls):
        function = getattr(target, name) if hasattr(target, name) else target
        rec.on = True
        out.result = function(**live) if rec.turn == 0 else \
            function(*[out.result if a is PREVIOUS else a for a in args])
        rec.on = False
        rec.stack.clear()
