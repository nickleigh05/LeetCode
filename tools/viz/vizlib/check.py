"""Tries every solution that a markdown file links to, and lists how it went."""

from __future__ import annotations

import os
import re
from urllib.parse import unquote

from rich.console import Console

from . import loader, recorder

LINK = re.compile(r"\]\(<?([^)\s>]+\.py)(?:#[^)]*)?>?\)")
GOOD, PARTLY, BAD = ("✓", "green"), ("~", "yellow"), ("✗", "red")


def linked(path: str) -> list:
    """The .py files a markdown file links to, each one once."""
    with open(path, encoding="utf-8") as f:
        text = f.read()
    folder = os.path.dirname(os.path.abspath(path))
    found = [os.path.normpath(os.path.join(folder, unquote(link))) for link in LINK.findall(text) if "://" not in link]
    return list(dict.fromkeys(found))


def attempt(path: str) -> tuple:
    """((mark, colour), title, what happened) for every example of every solution in a file: the worst that happened."""
    mark, title, text, problem = _one(path, 1, 1)
    if problem is None:
        return mark, title, text
    solutions, examples = problem.solution_count, problem.example_count
    runs = [((1, 1), mark, text)]
    for s in range(1, solutions + 1):
        for e in range(1, examples + 1):
            if (s, e) != (1, 1):
                found = _one(path, e, s)
                runs.append(((s, e), found[0], found[2]))
    several = [f"{n} {word}" for n, word in ((solutions, "solutions"), (examples, "examples")) if n > 1]
    for worst in (BAD, PARTLY):
        failed = [(at, what) for at, how, what in runs if how == worst]
        if failed:
            (s, e), what = failed[0]
            where = ", ".join([f"solution {s}"] * (solutions > 1) + [f"example {e}"] * (examples > 1))
            more = f" (and {len(failed) - 1} more)" if len(failed) > 1 else ""
            return worst, title, (f"{where}: " if where else "") + what + more
    return GOOD, title, ", ".join([text, *several])


def _one(path: str, example: int, solution: int) -> tuple:
    """(mark, title, what happened, the problem or None if it can't be loaded) for one run."""
    problem = None
    try:
        problem = loader.load(path, example, solution=solution)
        return *_judge(problem, recorder.run(problem)), problem
    except FileNotFoundError:
        return BAD, os.path.basename(path), "the file doesn't exist", None
    except loader.VizError as e:
        return BAD, problem.title if problem else os.path.basename(path), str(e), problem


def _judge(problem, run) -> tuple:
    """(mark, title, what happened)"""
    steps, last = f"{len(run.steps)} steps", run.steps[-1].kind if run.steps else "error"
    if last == "error":
        return BAD, problem.title, f"crashed: {run.error}"
    if last == "stopped":
        return PARTLY, problem.title, f"{steps}, then the recorder stops: this example runs too long"
    verdict = loader.outcome(problem, run.result, run.arguments).verdict
    return {
        "match": (GOOD, problem.title, steps),
        "reordered": (GOOD, problem.title, f"{steps}, same answer in another order"),
        "another": (GOOD, problem.title, f"{steps}, a different valid answer"),
        "unknown": (PARTLY, problem.title, f"{steps}, nothing to compare the answer with"),
    }.get(verdict, (BAD, problem.title, f"{steps}, but the example expects {problem.expected_text}"))


def report(path: str) -> int:
    console = Console(highlight=False)
    try:
        files = linked(path)
    except OSError as e:
        raise loader.VizError(f"can't read {path}: {e.strerror}") from None
    if not files:
        raise loader.VizError(f"{path} doesn't link to any .py files")
    fit = {"overflow": "ellipsis", "no_wrap": True} if console.is_terminal else {"soft_wrap": True}
    totals: dict = {}
    for file in files:
        mark, title, text = attempt(file)
        totals[mark] = totals.get(mark, 0) + 1
        console.print(f" [bold {mark[1]}]{mark[0]}[/]  {_plain(title[:58]):<58}  {_plain(text)}", **fit)
    words = {GOOD: "work", PARTLY: "work partly", BAD: "don't work"}
    parts = [f"[bold {mark[1]}]{totals[mark]}[/] {text}" for mark, text in words.items() if mark in totals]
    console.print(f"\n {len(files)} solutions: " + ", ".join(parts))
    return 1 if BAD in totals else 0


def _plain(text: str) -> str:
    """Brackets are markup to rich."""
    return text.replace("[", "\\[")
