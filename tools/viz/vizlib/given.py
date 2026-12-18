"""What LeetCode gives a solution: names that need no import, node classes, inputs built from an example,
and the functions its judge provides."""

from __future__ import annotations

import bisect
import builtins
import collections
import copy
import functools
import heapq
import inspect
import itertools
import math
import operator
import random
import re
import string
import typing

from .values import OWN


class ListNode:
    def __init__(self, val=0, next=None):
        self.val = val
        self.next = next


class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right


class GraphNode:
    def __init__(self, val=0, neighbors=None):
        self.val = val
        self.neighbors = neighbors if neighbors is not None else []


class RandomNode:
    def __init__(self, x, next=None, random=None):
        self.val = int(x)
        self.next = next
        self.random = random


class NextTreeNode:
    def __init__(self, val=0, left=None, right=None, next=None):
        self.val = val
        self.left = left
        self.right = right
        self.next = next


class QuadNode:
    def __init__(self, val=False, isLeaf=False, topLeft=None, topRight=None, bottomLeft=None, bottomRight=None):
        self.val = val
        self.isLeaf = isLeaf
        self.topLeft = topLeft
        self.topRight = topRight
        self.bottomLeft = bottomLeft
        self.bottomRight = bottomRight


class Interval:
    def __init__(self, start=None, end=None):
        self.start = start
        self.end = end


class MountainArray(list):
    def get(self, index):
        return self[index]

    def length(self):
        return len(self)


NODE_CLASSES = (GraphNode, RandomNode, NextTreeNode, QuadNode)      # LeetCode calls all of these Node
for _c in (ListNode, TreeNode, Interval, *NODE_CLASSES):
    _c.__module__ = OWN
for _c in NODE_CLASSES:
    _c.__name__ = _c.__qualname__ = "Node"

KNOWN_TYPES = set(typing.__all__) | set(dir(builtins)) | {"ListNode", "TreeNode", "Node", "Interval", "MountainArray"}


def prelude(values: dict) -> dict:
    """A namespace with everything a solution can use without importing it."""
    ns: dict = {"__name__": OWN, "ListNode": ListNode, "TreeNode": TreeNode, "Node": _node_class(values),
                "Interval": Interval, "MountainArray": MountainArray}
    ns.update({n: getattr(typing, n) for n in typing.__all__ if hasattr(typing, n)})
    ns.update(collections=collections, heapq=heapq, bisect=bisect, math=math, itertools=itertools,
              functools=functools, random=random, string=string, operator=operator, re=re, inf=math.inf)
    wanted = {
        collections: ["deque", "defaultdict", "Counter", "OrderedDict"],
        heapq: ["heappush", "heappop", "heapify", "heappushpop", "heapreplace", "nlargest", "nsmallest"],
        bisect: ["bisect_left", "bisect_right", "insort"],     # not "bisect": that would hide the module
        functools: ["cache", "lru_cache", "reduce", "cmp_to_key"],
        math: ["gcd", "sqrt", "ceil", "floor", "comb", "factorial"],
        itertools: ["accumulate", "combinations", "permutations", "product", "zip_longest"],
    }
    for mod, names in wanted.items():
        ns.update({n: getattr(mod, n) for n in names})
    if isinstance(values.get("bad"), int):
        ns["isBadVersion"] = lambda version: version >= values["bad"]
    if isinstance(values.get("pick"), int):
        ns["guess"] = lambda num: (values["pick"] > num) - (values["pick"] < num)
    return ns


def _node_class(values: dict):
    """Several problems use a class called Node, each with different links."""
    if "adjList" in values:
        return GraphNode
    if "grid" in values:
        return QuadNode
    head = values.get("head")
    if isinstance(head, list) and head and isinstance(head[0], list):
        return RandomNode
    return NextTreeNode


# ── building inputs ──────────────────────────────────────────────────────────

def new_node(cls, val, *links):
    """A node of the file's own class, whatever its constructor asks for."""
    asked = [p for p in inspect.signature(cls).parameters.values() if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)]
    node = cls(*[val, *[None] * len(asked)][:max(sum(p.default is p.empty for p in asked), min(len(asked), 1))])
    if not hasattr(node, "val"):
        node.val = val
    for name in links:
        setattr(node, name, None)
    return node


def build_list(vals, cls=ListNode):
    head = None
    for v in reversed(vals):
        node = new_node(cls, v)
        node.next, head = head, node
    return head


def build_tree(vals, cls=TreeNode):
    if not vals or vals[0] is None:
        return None
    root = new_node(cls, vals[0], "left", "right")
    queue, i = collections.deque([root]), 1
    while queue and i < len(vals):
        node = queue.popleft()
        for side in ("left", "right"):
            if i < len(vals) and vals[i] is not None:
                child = new_node(cls, vals[i], "left", "right")
                setattr(node, side, child)
                queue.append(child)
            i += 1
    return root


def build_random_list(pairs, cls=RandomNode):
    """[[7, None], [13, 0]] -> nodes with a random link to the node at that position."""
    nodes = [new_node(cls, v) for v, _ in pairs]
    for n, (node, (_, to)) in enumerate(zip(nodes, pairs)):
        node.next = nodes[n + 1] if n + 1 < len(nodes) else None
        node.random = nodes[to] if to is not None else None
    return nodes[0] if nodes else None


def build_graph(adjacent, cls=GraphNode):
    """[[2, 4], [1, 3], ...] -> nodes 1, 2, ... with their neighbours; returns node 1."""
    nodes = [new_node(cls, n + 1) for n in range(len(adjacent))]
    for node, others in zip(nodes, adjacent):
        node.neighbors = [nodes[m - 1] for m in others]
    return nodes[0] if nodes else None


def list_nodes(head) -> list:
    out, seen = [], set()
    while head is not None and id(head) not in seen:
        seen.add(id(head))
        out.append(head)
        head = head.next
    return out


def find_node(root, val):
    queue = collections.deque([root])
    while queue:
        node = queue.popleft()
        if node is None:
            continue
        if node.val == val:
            return node
        queue.extend((node.left, node.right))
    return None


def build(values: dict, annotations: dict, ns: dict) -> dict:
    """{parameter: example value} -> {parameter: live object}, following the parameter's type."""
    out = {}
    for name, value in values.items():
        kind = annotations.get(name, "")
        if not isinstance(value, list):
            out[name] = value
        elif re.search(r"List\[.*ListNode", kind):
            out[name] = [build_list(v, ns["ListNode"]) for v in value]
        elif "ListNode" in kind:
            out[name] = build_list(value, ns["ListNode"])
        elif "TreeNode" in kind:
            out[name] = build_tree(value, ns["TreeNode"])
        elif re.search(r"\bNode\b", kind):
            cls = ns["Node"]
            links = vars(new_node(cls, 0))
            shape = build_graph if "neighbors" in links else build_random_list if "random" in links else build_tree
            out[name] = shape(value, cls)
        elif "Interval" in kind:
            out[name] = [[Interval(*x) for x in v] if v and isinstance(v[0], list) else Interval(*v) for v in value]
        elif "MountainArray" in kind:
            out[name] = MountainArray(value)
        else:
            out[name] = copy.deepcopy(value)
    trees = [v for v in out.values() if isinstance(v, ns["TreeNode"])]
    for name, value in values.items():                   # p = 2 where p is a TreeNode: find that node
        if isinstance(value, int) and "TreeNode" in annotations.get(name, "") and trees:
            out[name] = find_node(trees[0], value)
    return out


def joined_names(values: dict) -> list | None:
    """Some examples describe a shape in pieces: a list with a cycle (head, pos), two lists that meet.
    The names of what those pieces make, or None for an ordinary example."""
    if set(values) == {"head", "pos"}:
        return ["head"]
    return ["headA", "headB"] if {"listA", "listB", "skipA", "skipB"} <= set(values) else None


def join(values: dict, ns: dict) -> list:
    """Build what joined_names promised."""
    if "pos" in values:
        head = build_list(values["head"], ns["ListNode"])
        nodes = list_nodes(head)
        if nodes and 0 <= values["pos"] < len(nodes):
            nodes[-1].next = nodes[values["pos"]]
        return [head]
    a = build_list(values["listA"], ns["ListNode"])
    b = build_list(values["listB"][:values["skipB"]], ns["ListNode"])
    shared = list_nodes(a)[values["skipA"]:]
    if b is None:
        b = shared[0] if shared else None
    elif shared:
        list_nodes(b)[-1].next = shared[0]
    return [a, b]


def judged(values: dict) -> bool:
    """Is the rest of the example used by a function the judge provides (see prelude)?"""
    return isinstance(values.get("bad"), int) or isinstance(values.get("pick"), int)


# ── reading results ──────────────────────────────────────────────────────────

def to_plain(value):
    """Linked lists, trees and graphs back to the list form used in LeetCode examples."""
    if isinstance(value, Interval):
        return [value.start, value.end]
    if isinstance(value, QuadNode):
        out, queue = [], collections.deque([value])
        while queue:
            node = queue.popleft()
            out.append(node and [int(node.isLeaf), int(node.val)])
            if node is not None:
                queue.extend((node.topLeft, node.topRight, node.bottomLeft, node.bottomRight))
        while out and out[-1] is None:
            out.pop()
        return out
    if hasattr(value, "neighbors"):
        nodes, queue = {value.val: value}, collections.deque([value])
        while queue:
            for other in queue.popleft().neighbors:
                if other.val not in nodes:
                    nodes[other.val] = other
                    queue.append(other)
        return [[n.val for n in nodes[k].neighbors] for k in sorted(nodes)]
    if hasattr(value, "random") and hasattr(value, "next"):
        nodes = list_nodes(value)
        where = {id(n): i for i, n in enumerate(nodes)}
        return [[n.val, where.get(id(n.random))] for n in nodes]
    if hasattr(value, "left") and hasattr(value, "right") and hasattr(value, "next"):
        out, level = [], value                           # level by level along the next links, "#" ends each
        while level is not None:
            out += [n.val for n in list_nodes(level)] + ["#"]
            level = level.left
        return out
    if hasattr(value, "val") and hasattr(value, "next"):
        return [n.val for n in list_nodes(value)]
    if hasattr(value, "val") and hasattr(value, "left"):
        out, queue = [], collections.deque([value])
        while queue:
            node = queue.popleft()
            out.append(None if node is None else node.val)
            if node is not None:
                queue.extend((node.left, node.right))
        while out and out[-1] is None:
            out.pop()
        return out
    if isinstance(value, (list, tuple, set, frozenset, collections.deque)):
        return [to_plain(v) for v in value]
    return value
