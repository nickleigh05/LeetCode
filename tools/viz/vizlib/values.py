"""Frozen copies of the running program's values, so later steps can't change an earlier picture."""

from __future__ import annotations

import copy
import inspect
import math
from collections import deque
from dataclasses import dataclass, field
from itertools import islice
from typing import Any

MAX_ITEMS = 200
MAX_LEVEL = 4
OWN = "solution"                               # __module__ of every class the solution defines or is given
QUARTERS = ("topLeft", "topRight", "bottomLeft", "bottomRight")
LINKS = ("left", "right", "next", "prev", "random", "children", "neighbors") + QUARTERS


@dataclass(frozen=True)
class Seq:
    kind: str                                  # "list", "tuple", "deque" or "set"
    items: tuple
    total: int
    oid: int = field(default=0, compare=False)  # the same list always has the same number


@dataclass(frozen=True)
class Map:
    items: tuple                               # ((key, value), ...)
    total: int
    oid: int = field(default=0, compare=False)


@dataclass(frozen=True)
class Ref:
    nid: int                                   # an object with links; its contents are in Step.nodes


@dataclass(frozen=True)
class Obj:
    name: str                                  # any other object of a class the solution defines
    fields: tuple                              # ((name, value), ...)
    oid: int = field(default=0, compare=False)


@dataclass(frozen=True)
class Other:
    text: str


@dataclass(frozen=True)
class Node:
    shape: str                                 # "list", "tree", "trie" or "graph"
    label: Any
    links: dict
    extra: dict                                # its other plain fields
    made: bool = False                         # created by the solution, not part of the input


def is_scalar(v) -> bool:
    return v is None or isinstance(v, (bool, int, float, str))


def is_number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def is_own(v) -> bool:
    return type(v).__module__ == OWN and hasattr(v, "__dict__")


def is_node(v) -> bool:
    """Does it link to more objects like itself? (An LRUCache with left and right Nodes is not a node.)"""
    if not is_own(v):
        return False
    links = [x for k, x in vars(v).items() if k in LINKS]
    return bool(links) and not any(is_own(x) and type(x) is not type(v) for x in links)


class Freezer:
    """Turns live values into frozen ones and keeps track of linked objects."""

    def __init__(self):
        self.ids: dict = {}
        self.objects: list = []                # keeps everything alive, so ids are never reused
        self.given = 0                         # objects numbered up to here belong to the input
        self.levels: set = set()               # numbers of the dictionaries that are trie nodes

    def number(self, obj) -> int:
        n = self.ids.get(id(obj))
        if n is None:
            self.objects.append(obj)
            n = self.ids[id(obj)] = len(self.objects)
        return n

    def adopt(self, v):
        """Nested dictionaries that a variable walks down are a trie: {"c": {"a": {"t": {"$": True}}}}"""
        if isinstance(v, dict):
            self.levels.add(self.number(v))

    def is_level(self, v) -> bool:
        return isinstance(v, dict) and self.ids.get(id(v)) in self.levels

    def freeze(self, v, level: int = 0):
        if v is None or isinstance(v, (bool, int, float, str)):
            return v
        if is_node(v) or self.is_level(v):
            return Ref(self.number(v))
        if level >= MAX_LEVEL:
            return Other("…")
        if isinstance(v, dict):
            return Map(tuple((self.freeze(k, level + 1), self.freeze(x, level + 1))
                             for k, x in islice(v.items(), MAX_ITEMS)), len(v), self.number(v))
        if isinstance(v, (list, tuple, deque, set, frozenset)):
            kind = ("deque" if isinstance(v, deque) else "tuple" if isinstance(v, tuple)
                    else "list" if isinstance(v, list) else "set")
            return Seq(kind, tuple(self.freeze(x, level + 1) for x in islice(v, MAX_ITEMS)), len(v), self.number(v))
        if isinstance(v, (type({}.keys()), type({}.values()), type({}.items()), range)):
            return Seq("list", tuple(self.freeze(x, level + 1) for x in islice(v, MAX_ITEMS)), len(v))
        if is_own(v):
            return Obj(type(v).__name__, tuple((k, self.freeze(x, level + 1)) for k, x in vars(v).items()),
                       self.number(v))
        if isinstance(v, (type(iter([])), type(reversed([])))):        # a copy can be used up, the original can't
            return self.freeze(list(islice(copy.copy(v), MAX_ITEMS)), level)
        return Other(_short(v))

    def nodes(self, roots) -> dict:
        """Every linked object reachable from the given live values: {number: Node}."""
        out, seen, todo = {}, set(), deque(roots)
        while todo and len(out) < MAX_ITEMS:
            v = todo.popleft()
            if v is None or isinstance(v, (bool, int, float, str)):
                continue
            if id(v) in seen:
                continue
            seen.add(id(v))
            if self.is_level(v):
                below = {k: x for k, x in v.items() if isinstance(x, dict)}
                for x in below.values():
                    self.adopt(x)
                out[self.number(v)] = Node("trie", "", {"children": Map(tuple((k, self.freeze(x)) for k, x in below.items()), len(below))},
                                           {str(k): x for k, x in v.items() if k not in below and is_scalar(x)}, True)
                todo.extend(below.values())
            elif isinstance(v, dict):
                todo.extend(list(v.keys()))
                todo.extend(list(v.values()))
            elif isinstance(v, (list, tuple, set, frozenset, deque)):
                todo.extend(v)
            elif is_node(v):
                fields = vars(v)
                links = {k: x for k, x in fields.items() if k in LINKS}
                extra = {k: x for k, x in fields.items() if k not in LINKS and is_scalar(x)}
                nid = self.number(v)
                out[nid] = Node(shape_of(fields), _label(extra), {k: self.freeze(x) for k, x in links.items()},
                                extra, nid > self.given)
                todo.extend(links.values())
            elif is_own(v):
                todo.extend(vars(v).values())
        _name_tries(out)
        return out


def children(node: Node) -> list:
    """[(what the link is called, child)] for a trie node or anything else with several children"""
    out = []
    for name, link in node.links.items():
        if isinstance(link, Map):
            out += [(show(k, quote=False), v.nid) for k, v in link.items if isinstance(v, Ref)]
        elif isinstance(link, Seq):
            out += [(chr(97 + n) if link.total == 26 else str(n), v.nid)
                    for n, v in enumerate(link.items) if isinstance(v, Ref)]
        elif isinstance(link, Ref) and name in QUARTERS:
            out.append((name, link.nid))
    return out


def _name_tries(nodes: dict):
    """Trie nodes rarely store their letter; call each one by the prefix that leads to it."""
    inside = {nid for n in nodes.values() if n.shape == "trie" for _, nid in children(n)}
    todo = [(nid, "") for nid, n in nodes.items() if n.shape == "trie" and nid not in inside]
    while todo:
        nid, prefix = todo.pop()
        node = nodes.get(nid)
        by_letter = node and any(isinstance(x, Map) or isinstance(x, Seq) and x.total == 26 for x in node.links.values())
        if node is None or node.label not in ("", None) and not by_letter or any(k in QUARTERS for k in node.links):
            continue
        nodes[nid] = Node(node.shape, prefix or "root", node.links, node.extra, node.made)
        todo += [(child, prefix + letter) for letter, child in children(node)]


def shape_of(fields) -> str:
    if "children" in fields or "topLeft" in fields:
        return "trie"
    if "left" in fields and "right" in fields:
        return "tree"
    if "neighbors" in fields:
        return "graph"
    return "list" if "next" in fields else "object"


def _label(extra: dict):
    for name in ("val", "value", "data", "key", "x"):
        if name in extra:
            if name == "key":
                other = next((extra[k] for k in ("val", "value") if k in extra), None)
                return extra[name] if other is None else f"{extra[name]}:{other}"
            if name != "key" and "key" in extra:
                return f"{extra['key']}:{extra[name]}"
            return extra[name]
    return next((v for v in extra.values() if not isinstance(v, bool) and v is not None), "")


def _short(v) -> str:
    try:
        text = repr(v)
    except Exception:
        text = f"<{type(v).__name__}>"
    if " object at 0x" in text:
        return f"{type(v).__name__}(…)"
    return text if len(text) <= 40 else text[:39] + "…"


def is_hidden(name: str, value) -> bool:
    """Things that live in a function's variables but aren't data."""
    return (name in ("self", "_") or name.startswith("__") or inspect.isroutine(value)
            or inspect.ismodule(value) or inspect.isclass(value) or inspect.isgenerator(value))


def show(v, nodes: dict | None = None, limit: int = 60, quote: bool = True) -> str:
    """A frozen value as short text."""
    text = _show(v, nodes or {}, quote)
    return text if len(text) <= limit else text[:limit - 1] + "…"


def _number(v) -> str:
    if v == math.inf:
        return "∞"
    if v == -math.inf:
        return "-∞"
    if isinstance(v, float) and abs(v) < 1e12:
        return f"{v:.1f}" if v == int(v) else f"{v:.5f}".rstrip("0")
    return str(v)


def _show(v, nodes, quote) -> str:
    if v is None or isinstance(v, bool):
        return str(v)
    if isinstance(v, (int, float)):
        return _number(v)
    if isinstance(v, str):
        return f'"{v}"' if quote else v
    if isinstance(v, Ref):
        node = nodes.get(v.nid)
        label = _show(node.label, nodes, False) if node and node.label not in ("", None) else ""
        if node and node.shape == "trie" and label:
            return "the root" if label == "root" else f'node "{label}"'
        return f"node {label}".strip()
    if isinstance(v, Map):
        more = ", …" if v.total > len(v.items) else ""
        return "{" + ", ".join(f"{_show(k, nodes, True)}: {_show(x, nodes, True)}" for k, x in v.items) + more + "}"
    if isinstance(v, Seq):
        inner = ", ".join(_show(x, nodes, True) for x in v.items) + (", …" if v.total > len(v.items) else "")
        if v.kind == "set":
            return "{" + inner + "}" if v.items else "{}"
        if v.kind == "tuple":
            return f"({inner},)" if len(v.items) == 1 else f"({inner})"
        return f"[{inner}]"
    return v.text if isinstance(v, Other) else v.name if isinstance(v, Obj) else str(v)
