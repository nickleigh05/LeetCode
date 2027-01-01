"""Find a solution file, read an example from its docstring, and decide what to call with it."""

from __future__ import annotations

import ast
import glob
import json
import math
import os
import re
import warnings
from dataclasses import dataclass, field
from typing import Any

from . import given
from .code import FUNCTIONS, Program, own_nodes

DEFAULT_PATTERN = "problems/*/{n}.py"
PREVIOUS = object()                          # an argument: whatever the previous call returned
ROUND_TRIPS = (("encode", "decode"), ("serialize", "deserialize"))

# "Input: ... Output: ..." up to a blank line, an "Explanation:", or the end.
_EXAMPLE = re.compile(
    r"Input:\s*(?P<inp>.*?)\s*Output:\s*(?P<out>.*?)\s*(?=\n\s*\n|\n\s*(?:Explanation|Example\s*\d*)\s*:|\Z)", re.S)
# Class-design problems list method names, then their arguments, then their results.
_CALLS = re.compile(
    r"Input:?\s*(?P<names>\[[^\[\]]*\])\s*(?P<args>\[.*?\])\s*Output:?\s*(?P<out>\[.*?\])[ \t]*(?=\n|\Z)", re.S)
_JSONISH = re.compile(r'"(?:[^"\\]|\\.)*"|\b(true|false|null)\b')
_TOKEN = re.compile(r'"(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\'|[\[({]|[\])}]|[^\s"\'\[\](){}]+|\s+')
_RUN_TOGETHER = re.compile(                  # the 2 in "x = 2y = 7"; strings are matched first, to skip them
    r'"(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\'|(?<==)(\s*-?\d+(?:\.\d+)?)(?=[A-Za-z_]\w*\s*=(?!=))')
_INVISIBLE = {ord(c): None for c in "\u200b\u2060\ufeff"} | {0xa0: " "}      # left over from copying a web page
_SEVERAL_ANSWERS = re.compile(r"also accepted|any (?:order|of them|valid)|return any|random|multiple (?:answers|solutions)", re.I)


class VizError(Exception):
    """Something the user can fix; shown without a traceback."""


@dataclass(frozen=True)
class Prefix:
    """'2, nums = [1,2,_]': return 2, and the first two items of nums are these."""
    count: int
    name: str
    items: tuple


@dataclass
class Problem:
    path: str
    title: str
    difficulty: str
    goal: str                                # the sentence that says what to return
    values: dict                             # the example, as written
    calls: list                              # what to run: [(function, [arguments])]; one entry unless a design problem
    design: bool
    expected: Any
    has_expected: bool
    expected_text: str
    several_answers: bool
    example_no: int
    example_count: int
    solution_no: int
    solution_count: int
    solution_name: str
    program: Program
    entry: str                               # the function (or class) the example is for
    annotations: dict                        # {function: {parameter: type}}
    shown: list                              # [(first, last)] lines of the file worth showing
    dropped: list = field(default_factory=list)   # example values the solution never receives
    sample: Any = None                       # for own input: an answer from the docstring, to see what kind it is
    in_place: bool = False                   # the solution returns nothing: its answer is the changed input


# ── reading the example ──────────────────────────────────────────────────────

def _pyfy(text: str) -> str:
    """true/false/null -> Python, leaving string literals alone."""
    swap = {"true": "True", "false": "False", "null": "None"}
    return _JSONISH.sub(lambda m: swap[m.group(1)] if m.group(1) else m.group(0), text)


def _add_missing_commas(text: str) -> str:
    """Docstrings pasted from LeetCode sometimes run arguments together:
    'a = "x"b = 2', 'a = [1]  b = [2]' or 'a = 2b = 7'. Put the comma back, outside strings and brackets."""
    text = _RUN_TOGETHER.sub(lambda m: m[1] + ", " if m[1] else m[0], text)
    out, depth, last = [], 0, ""          # last = the previous non-space token
    tokens = _TOKEN.findall(text)
    for n, tok in enumerate(tokens):
        if tok[0] in "[({":
            depth += 1
        elif tok[0] in "])}":
            depth -= 1
        elif depth == 0 and last and last != "=" and not last.endswith(","):
            name = re.match(r"[A-Za-z_]\w*", tok)
            if name:
                rest = (tok[name.end():] + "".join(tokens[n + 1:n + 3])).lstrip()
                if rest.startswith("=") and not rest.startswith("=="):
                    out.append(", ")
        if not tok.isspace():
            last = tok
        out.append(tok)
    return "".join(out)


def parse_inputs(text: str) -> dict:
    """'nums = [2,7], target = 9' -> {'nums': [2, 7], 'target': 9}. Values without a name are numbered."""
    text = text.translate(_INVISIBLE)
    lines = [_literal(line) for line in text.splitlines() if line.strip()]
    if len(lines) > 1 and all(ok for ok, _ in lines):      # one value on each line, like LeetCode's test cases
        return {f"#{n}": value for n, (_, value) in enumerate(lines, 1)}
    text = _pyfy(text.replace("\n", " ").strip())
    for attempt in (text, _add_missing_commas(text)):
        try:
            call = ast.parse(f"f({attempt})", mode="eval").body
            if any(k.arg is None for k in call.keywords):
                break
            out = {f"#{n + 1}": ast.literal_eval(a) for n, a in enumerate(call.args)}
            return {**out, **{k.arg: ast.literal_eval(k.value) for k in call.keywords}}
        except (SyntaxError, ValueError):
            continue
    raise VizError(f"can't read input {text[:70]!r}; expected 'name = value, name = value', with quotes around text")


def _are_calls(names, args) -> bool:
    """["MinStack","push","top"], [[],[5],[]]"""
    return isinstance(names, list) and isinstance(args, list) and 0 < len(names) == len(args) \
        and all(isinstance(n, str) for n in names) and all(isinstance(a, list) for a in args)


def _literal(text: str):
    """(could it be read?, value)"""
    try:
        return True, ast.literal_eval(_pyfy(" ".join(text.split())))
    except (SyntaxError, ValueError):
        return False, None


def _read_output(text: str, values: dict):
    ok, value = _literal(re.sub(r"(?<=[\[,])\s*#\s*(?=[,\]])", '"#"', text))     # "#" ends a level in problem 116
    if ok:
        return True, value
    m = re.match(r"(\d+),\s*(\w+) = \[(.*)\]$", text.strip(), re.S)        # "2, nums = [1,2,_]"
    if m and m[2] in values:
        items = [x.strip() for x in m[3].split(",")]
        return True, Prefix(int(m[1]), m[2], tuple(_literal(x)[1] for x in items[:int(m[1])]))
    m = re.match(r"Intersected at '(-?\d+)'", text.strip(), re.I)
    if m:
        return True, int(m[1])
    m = re.search(r"connects to node index (\d+)", text)
    if m and isinstance(values.get("head"), list):
        return True, values["head"][int(m[1])]
    if re.match(r"no (cycle|intersection)", text.strip(), re.I):
        return True, None
    return False, None


def _like_the_examples(own: dict, examples: list) -> tuple:
    """(own input, with the docstring's names for values that have none; the first answer in the docstring)"""
    names, sample = None, None
    for inputs, answer in examples:
        try:
            values = parse_inputs(inputs)
        except VizError:
            continue
        if len(values) == len(own) and all(n.startswith("#") for n in own):
            names = names or list(values)
        if sample is None:
            sample = _read_output(answer, values)[1]
    return dict(zip(names or own, own.values())), sample


# ── finding the file and the code in it ──────────────────────────────────────

def _walk_up(start: str):
    cur = start
    while True:
        yield cur
        parent = os.path.dirname(cur)
        if parent == cur:
            return
        cur = parent


def find_file(target: str, root: str | None = None, pattern: str | None = None) -> str:
    if os.path.isfile(target):
        return os.path.abspath(target)
    if not target.isdigit():
        raise VizError(f"no such file: {target}")
    pattern = pattern or os.environ.get("VIZ_PATTERN") or DEFAULT_PATTERN
    rel = pattern.format(n=int(target))
    for base in ([os.path.abspath(root)] if root else _walk_up(os.getcwd())):
        hits = sorted(glob.glob(os.path.join(base, rel)))
        if hits:
            return hits[0]
    where = "the given root" if root else "the current directory or its parents"
    raise VizError(f"no file for problem {target}: looked for {rel!r} in {where}")


def _solutions(tree: ast.Module, wanted: str | None) -> list:
    """The classes (or plain functions) in the file that solve the problem."""
    classes = [n for n in tree.body if isinstance(n, ast.ClassDef)]
    for name in (wanted, "Solution"):
        found = [c for c in classes if c.name == name]
        if found:
            return found
    functions = [n for n in tree.body if isinstance(n, FUNCTIONS)]
    if functions:
        used = {n.id for f in functions for n in ast.walk(f) if isinstance(n, ast.Name) and n.id != f.name}
        return [f for f in functions if f.name not in used] or functions[-1:]
    if classes:
        return classes[-1:]
    raise VizError("no class or function found in the file")


def _separate(tree: ast.Module, main: ast.AST, others: list) -> ast.Module:
    """The file with only one of its solutions, and the helpers as that solution sees them."""
    body, names = [], set()
    for node in tree.body:
        if node in others and node is not main:
            continue
        name = getattr(node, "name", None)
        if name and node.lineno > main.lineno and name in names:
            continue                                       # redefined later, for another solution
        names.add(name)
        body.append(node)
    return ast.Module(body, tree.type_ignores)


def _shown_lines(module: ast.Module, main: ast.AST) -> list:
    """The solution plus the helpers it uses."""
    helpers = {n.name: n for n in module.body if isinstance(n, (ast.ClassDef, *FUNCTIONS)) and n is not main}
    used, todo = {}, [main]
    while todo:
        for n in ast.walk(todo.pop()):
            if isinstance(n, ast.Name) and n.id in helpers and n.id not in used:
                used[n.id] = helpers[n.id]
                todo.append(helpers[n.id])
    return sorted((min([n.lineno] + [d.lineno for d in n.decorator_list]), n.end_lineno) for n in (main, *used.values()))


def _label(lines: list, main: ast.AST) -> str:
    """A comment above the solution that names it: '### iterative BFS ###'."""
    above = [ln.strip() for ln in lines[:main.lineno - 1] if ln.strip()][-2:]
    if not above or not above[-1].startswith("#") or len(above) > 1 and above[-2].startswith("#"):
        return ""                                          # nothing, or a block of commented-out code
    return " ".join(above[-1].strip("#-=*~ ").split())


def _functions(main: ast.AST) -> dict:
    """{name: [parameters]} of everything that could be called."""
    nodes = [f for f in main.body if isinstance(f, FUNCTIONS)] if isinstance(main, ast.ClassDef) else [main]
    return {f.name: [a.arg for a in f.args.args if a.arg != "self"] for f in nodes}


def _types(function: ast.AST, doc: str) -> dict:
    """{parameter: type}, from annotations, ':type root: TreeNode' lines, or what the parameter is called."""
    out = {}
    for m in re.finditer(r":type\s+(\w+):\s*(.+)", ast.get_docstring(function) or ""):
        out[m[1]] = m[2].strip()
    for a in function.args.args:
        if a.annotation:
            out[a.arg] = ast.unparse(a.annotation)
        elif a.arg not in out:
            if "root" in a.arg.lower() and re.search(r"\b(tree|BST)\b", doc, re.I):
                out[a.arg] = "TreeNode"
            elif re.match(r"head|list|l\d", a.arg) and re.search(r"linked[ -]list", doc, re.I):
                out[a.arg] = "ListNode"
    return out


def _pick(functions: dict, names: list, method: str | None) -> str:
    """The function to call: the one whose parameters match the example's names."""
    if not functions:
        raise VizError("no function to run in the solution")
    if method:
        if method not in functions:
            raise VizError(f"no method {method!r}; found: {', '.join(functions)}")
        return method
    public = {k: p for k, p in functions.items() if not k.startswith("_")}
    given_names = set(names)
    tiers = [
        lambda p: set(p) == given_names,           # the parameters are exactly the example's names
        lambda p: given_names <= set(p),           # ... plus optional ones
        lambda p: p and set(p) <= given_names,     # the example lists extras only the judge uses (pos, bad, ...)
        lambda p: len(p) == len(given_names),      # the same count, named differently
    ]
    for ok in tiers:
        found = [(k, p) for k, p in public.items() if ok(p)]
        if found:
            return max(found, key=lambda kp: len(kp[1]))[0] if ok is tiers[2] else found[0][0]
    got = ", ".join(n for n in names if not n.startswith("#")) or f"{len(names)} without a name"
    raise VizError(f"the input has {got}, but the solution takes "
                   + " or ".join(f"{k}({', '.join(v)})" for k, v in functions.items()))


def _statement(doc: str) -> tuple:
    """(title, difficulty, the sentence that says what to do)"""
    lines = [ln.strip() for ln in re.split(r"\n\s*Example\s*\d*\s*:", doc)[0].splitlines()]
    heading = [ln for ln in lines if ln][:2]
    title = heading[0] if heading else ""
    difficulty = heading[1] if len(heading) > 1 and heading[1] in ("Easy", "Medium", "Hard") else ""
    rest = lines[lines.index(heading[-1]) + 1:] if difficulty else lines[1:]
    paragraphs = [" ".join(p.split()) for p in "\n".join(rest).split("\n\n")]
    sentences = [s for p in paragraphs for s in re.split(r"(?<=[.!?])\s+(?=[A-Z])", p) if s]
    wanted = (r"^return\b|(, |and |then )return\b", r"\?$", "")      # the first that fits, best kind first
    goal = next((s for w in wanted for s in sentences
                 if re.search(w, s, re.I) and not re.match(r"you (can|may)|if there", s, re.I)), "")
    return title, difficulty, re.sub(r"\s*https?://\S+", "", goal)


# ── putting it together ──────────────────────────────────────────────────────

def load(target: str, example: int = 1, inputs: str | None = None, root: str | None = None,
         pattern: str | None = None, method: str | None = None, solution: int = 1) -> Problem:
    path = find_file(target, root, pattern)
    with open(path, encoding="utf-8") as f:
        source = f.read()
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")      # docstrings with ASCII-art trees contain "\ "
            tree = ast.parse(source, path)
    except SyntaxError as e:
        raise VizError(f"{os.path.basename(path)}: {e}")
    if any(isinstance(n, ast.Import) and any(a.name == "pandas" for a in n.names) for n in tree.body):
        raise VizError("this is a pandas problem; only plain Python can be shown")
    doc = (ast.get_docstring(tree) or "").translate(_INVISIBLE)

    designs = [(m["names"], m["args"], m["out"]) for m in _CALLS.finditer(doc)]
    designs = [d for d in designs if _literal(d[0])[0] and all(isinstance(x, str) for x in _literal(d[0])[1])]
    examples = [(m["inp"], m["out"]) for m in _EXAMPLE.finditer(doc)] if not designs else designs
    if inputs is None:
        if not examples:
            raise VizError("no 'Input: ... Output: ...' example in the docstring; "
                           "pass --input \"name = value, ...\"")
        if not 1 <= example <= len(examples):
            raise VizError(f"example {example} doesn't exist; this file has {len(examples)}")
    own = parse_inputs(inputs) if inputs is not None else {}
    classes = [n.name for n in tree.body if isinstance(n, ast.ClassDef)]
    typed = list(own.values()) if set(own) == {"#1", "#2"} and _are_calls(*own.values()) \
        and (designs or own["#1"][0] in classes) else None
    if designs and inputs is not None and not typed and not method:
        like = ", ".join(json.dumps(_literal(text)[1][:2]) for text in designs[0][:2])
        raise VizError(f"this one needs a list of calls and a list of their arguments, like --input '{like}'")
    design = typed is not None or bool(designs) and inputs is None

    names = typed[0] if typed else _literal(designs[example - 1][0])[1] if design else []
    found = _solutions(tree, names[0] if design else None)
    if not 1 <= solution <= len(found):
        raise VizError(f"solution {solution} doesn't exist; this file has {len(found)}")
    main = found[solution - 1]
    module = _separate(tree, main, found)
    shown, label = _shown_lines(module, main), _label(source.splitlines(), main)
    functions = _functions(main)
    annotations = {f.name: _types(f, doc) for f in ast.walk(main) if isinstance(f, FUNCTIONS)}

    values, dropped, expected, has_expected, expected_text = {}, [], None, False, ""
    sample, in_place = None, False
    if design:
        if typed:
            (ok, args), out_text, example = (True, typed[1]), "", 0
        else:
            _, args_text, out_text = designs[example - 1]
            (ok, args), (has_expected, expected) = _literal(args_text), _literal(out_text)
        if not ok or len(args) != len(names):
            raise VizError("can't read the method calls in the example")
        calls, entry, expected_text = list(zip(names, args)), names[0], " ".join(out_text.split())
        unknown = [n for n in names[1:] if n not in functions]
        if unknown:
            raise VizError(f"{main.name} has no method {unknown[0]!r}")
    else:
        if inputs is not None:
            (values, sample), example = _like_the_examples(own, [] if designs else examples), 0
        else:
            raw_in, raw_out = examples[example - 1]
            values = parse_inputs(raw_in)
            expected_text = " ".join(raw_out.split())
            has_expected, expected = _read_output(raw_out, values)
        joined = given.joined_names(values)
        wanted = joined or list(values)
        trip = next((t for t in ROUND_TRIPS if set(t) <= set(functions)), None)
        entry = trip[0] if trip and not method else _pick(functions, wanted, method)
        params = functions[entry]
        if joined:
            passed = {p: n for p, n in zip(params, joined)}
        elif set(params) <= set(values):
            passed = {p: p for p in params}                  # drop example values only the judge uses
        else:
            passed = dict(zip(params, values))               # same count, different names
        function = next(f for f in ([main] if isinstance(main, FUNCTIONS) else main.body) if getattr(f, "name", "") == entry)
        missing = [p for p in params[:len(params) - len(function.args.defaults)] if p not in passed]
        if missing:
            raise VizError(f"the input has no {missing[0]}; the solution takes {entry}({', '.join(params)})")
        called = {n: p for p, n in passed.items() if n.startswith("#")}
        values = {called.get(n, n): v for n, v in values.items()}
        passed = {p: called.get(n, n) for p, n in passed.items()}
        used = set(passed.values())
        dropped = [] if joined or given.judged(values) else [k for k in values if k not in used]
        in_place = not any(isinstance(n, ast.Return) and n.value is not None and
                           not (isinstance(n.value, ast.Constant) and n.value.value is None) for n in own_nodes(function))
        calls = [(entry, passed)] + ([(trip[1], [PREVIOUS])] if trip and entry == trip[0] else [])
        _check_types(annotations.get(entry, {}))

    title, difficulty, goal = _statement(doc)
    return Problem(
        path=path, title=title or os.path.basename(path), difficulty=difficulty, goal=goal, values=values,
        calls=calls, design=design, expected=expected, has_expected=has_expected, expected_text=expected_text,
        several_answers=bool(_SEVERAL_ANSWERS.search(doc)), example_no=example, example_count=len(examples),
        solution_no=solution, solution_count=len(found), solution_name=label,
        program=Program(module, main, path, source), entry=entry, annotations=annotations, shown=shown,
        dropped=dropped, sample=sample, in_place=in_place,
    )


def _check_types(annotations: dict):
    for name, kind in annotations.items():
        unknown = [t for t in re.findall(r"[A-Za-z_]\w*", kind) if t not in given.KNOWN_TYPES]
        if unknown:
            raise VizError(f"'{name}' is a {unknown[0]}, which can't be built from an example yet")


# ── checking the result ──────────────────────────────────────────────────────

@dataclass
class Outcome:
    value: Any                               # what to show as the answer
    where: str                               # "" when it was returned, or the argument that was changed in place
    verdict: str                             # "match", "reordered", "another", "differs" or "unknown"
    start: tuple = ()                        # (argument, items): the answer says how many of its items count


def _same(a, b) -> bool:
    if isinstance(a, float) or isinstance(b, float):
        return isinstance(a, (int, float)) and isinstance(b, (int, float)) and math.isclose(a, b, abs_tol=1e-5)
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    return a == b


def _sorted(value):
    if isinstance(value, (list, tuple)):
        return sorted((_sorted(v) for v in value), key=repr)
    return value


def outcome(problem: Problem, result, arguments: dict) -> Outcome:
    """What the run produced, and whether it agrees with the example's output.
    arguments: the live objects the function was called with, which it may have changed."""
    value, where, expected = given.to_plain(result), "", problem.expected
    like = expected if problem.has_expected else problem.sample       # what kind of answer it is
    if isinstance(like, Prefix) and not problem.has_expected:
        return Outcome(value, where, "unknown", (like.name, list(arguments.get(like.name) or [])[:value]))
    if isinstance(expected, Prefix):
        changed = list(arguments.get(expected.name) or [])[:expected.count]
        if value != expected.count:
            verdict = "differs"
        else:
            verdict = "match" if changed == list(expected.items) else \
                "reordered" if sorted(changed, key=repr) == sorted(expected.items, key=repr) else "differs"
        return Outcome(value, where, verdict)
    if result is None and arguments and problem.in_place and not (problem.has_expected and expected is None):
        where = next(iter(arguments))                        # the answer is the changed input
        value = given.to_plain(arguments[where])
    if hasattr(result, "val") and like is not None and not isinstance(like, list):
        value = result.val                                   # e.g. lowest common ancestor: the example shows the value
    if value is None and (expected == [] if problem.has_expected else isinstance(like, list)):
        value = []                                           # an empty list or tree
    if not problem.has_expected or problem.dropped:
        return Outcome(value, where, "unknown")
    if _same(value, expected):
        return Outcome(value, where, "match")
    if isinstance(expected, list) and _sorted(value) == _sorted(expected):
        return Outcome(value, where, "reordered")
    return Outcome(value, where, "another" if problem.several_answers else "differs")
