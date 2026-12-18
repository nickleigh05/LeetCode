"""Pictures of linked objects: lists, trees, tries and graphs, with the variables that point into them."""

from __future__ import annotations

from dataclasses import dataclass, field

from .canvas import Canvas, width
from .stage import Stage
from .theme import Style, Theme
from .values import Ref, Seq, children, is_scalar, show
from .widgets import Sprite, center, label, middle


@dataclass
class Layout:
    places: dict = field(default_factory=dict)       # node -> (x, y) of the text in its box
    strokes: list = field(default_factory=list)      # [(x, y, text, nodes it belongs to)]
    gaps: dict = field(default_factory=dict)         # (node, link) -> the middle of where a missing child would be
    w: int = 0
    h: int = 0


def link(node, name: str):
    held = node.links.get(name)
    return held.nid if isinstance(held, Ref) else None


def shape(nodes: dict) -> tuple:
    """Two sets of nodes with the same shape are laid out the same way."""
    return tuple((k, tuple(n.links.items())) for k, n in nodes.items())


class Linked:
    """Every linked object of one shape, in one picture."""
    full = True
    margin = False
    kind = "linked"
    shape = ""
    tall = False

    def __init__(self, stage: Stage, theme: Theme):
        self.stage, self.theme, self.steps = stage, theme, stage.run.steps
        self.graphs = [{k: n for k, n in s.nodes.items() if n.shape == self.shape} for s in self.steps]
        self.seen = sum(1 << i for i, nodes in enumerate(self.graphs) if nodes)
        slots = [s for s in stage.slots if s.kind == "node"]
        steady = {s for s in slots if len({v for v in s.history if isinstance(v, Ref)}) == 1
                  and s.history[0] is not None}
        self.pointers = []                               # per step: {node: [(variable, does it move?)]}
        for i, nodes in enumerate(self.graphs):
            at: dict = {}
            for slot in slots:
                value = stage.value(slot, i)
                if isinstance(value, Ref) and value.nid in nodes:
                    entry = (stage.title(slot, i), slot not in steady)
                    if entry not in at.setdefault(value.nid, []):
                        at[value.nid].append(entry)
            self.pointers.append(at)
        self._progress()
        self.w = self.h = 0

    @classmethod
    def found(cls, stage: Stage) -> bool:
        return any(n.shape == cls.shape for s in stage.run.steps for n in s.nodes.values())

    def _progress(self):
        """For every step: nodes with a call still running, nodes waiting in a queue or stack, finished ones,
        and what was returned for them."""
        self.path, self.waiting, self.done, self.results = [], [], [], []
        stores = [s for s in self.stage.slots if s.kind in ("queue", "stack")]
        self.stores = [s.title for s in stores if any(isinstance(x, Ref) for v in s.history if isinstance(v, Seq)
                                                      for item in v.items
                                                      for x in (item.items if isinstance(item, Seq) else [item]))]
        recursive = any(len({call.scope for call in s.calls}) < len(s.calls) for s in self.steps)
        done: set = set()
        results, before, active, turn = {}, {}, set(), 0
        for i, step in enumerate(self.steps):
            if step.turn != turn:                                           # what earlier calls returned is history
                turn, results = step.turn, {}
            running = {}
            for call in step.calls:
                nid = next((v.nid for v in call.args.values() if isinstance(v, Ref)), None)
                if nid is not None:
                    running[call.number] = nid
            for number in set(running) - set(before):
                below = self._below(self.graphs[i], running[number])     # starting over: forget an earlier visit
                done, results = done - below, {k: v for k, v in results.items() if k not in below}
            done |= {before[n] for n in set(before) - set(running)} - set(running.values())
            if step.kind == "return" and len(step.calls) > 1 and step.calls[-1].number in running \
                    and step.result is not None and is_scalar(step.result):
                results = {**results, running[step.calls[-1].number]: show(step.result, limit=6)}
            queued = {x.nid for s in stores for v in [self.stage.value(s, i)] if isinstance(v, Seq)
                      for item in v.items for x in (item.items if isinstance(item, Seq) else [item]) if isinstance(x, Ref)}
            pointed = {n for n, names in self.pointers[i].items() if any(moves for _, moves in names)}
            if len(step.calls) <= 1 and self.shape != "list":
                done = (done | active) - queued - pointed
                active = queued | pointed
            if self.shape == "trie":                                        # the letters matched so far
                self.path.append(self._above(self.graphs[i], pointed))
            else:
                self.path.append(set(running.values()) if recursive and len(step.calls) > 1 else set())
            self.waiting.append(queued)
            self.done.append(set() if step.kind == "done" or self.shape == "trie" or self.shape == "list" and not recursive
                             else set(done))
            self.results.append(results)
            before = running

    def _below(self, nodes: dict, nid: int) -> set:
        out, todo = set(), [nid]
        while todo and self.shape in ("tree", "trie"):
            n = todo.pop()
            if n in nodes and n not in out:
                out.add(n)
                todo += [x.nid for x in nodes[n].links.values() if isinstance(x, Ref)] + [k for _, k in children(nodes[n])]
        return out

    @staticmethod
    def _above(nodes: dict, start: set) -> set:
        """Everything on the way from the root to these nodes."""
        parent = {child: n for n, node in nodes.items() for _, child in children(node)}
        out, todo = set(), list(start)
        while todo:
            n = todo.pop()
            if n not in out:
                out.add(n)
                todo += [parent[n]] if n in parent else []
        return out

    # ── colours ──────────────────────────────────────────────────────────────

    def state(self, i: int, nid: int) -> str:
        nodes, old = self.graphs[i], self.graphs[i - 1] if i else self.graphs[i]
        node = nodes[nid]
        if nid not in old and node.made or nid in old and (
                old[nid].extra != node.extra or old[nid].label != node.label and self.shape != "trie"):
            return "new"
        names = self.pointers[i].get(nid, ())
        if any(moves for _, moves in names):
            return "here"
        if nid in self.waiting[i]:
            return "waiting"
        if names and self.shape != "list":
            return "fixed"
        if nid in self.path[i]:
            return "path"
        return "done" if nid in self.done[i] else ""

    def style(self, i: int, nid: int) -> Style:
        t = self.theme
        return {"new": t.new, "here": t.here, "waiting": t.tints[0], "fixed": t.fixed, "path": t.range,
                "done": t.tile_off, "": t.tile}[self.state(i, nid)]

    def meanings(self) -> list:
        """[(style, what it means)] for the colours this picture uses."""
        t, out = self.theme, []
        if any(self.path):
            out.append((t.range, "letters so far" if self.shape == "trie" else "call still open"))
        if any(self.waiting):
            out.append((t.tints[0], "in " + " and ".join(self.stores)))
        if any(self.done):
            out.append((t.tile_off, "finished"))
        return out

    # ── drawing ──────────────────────────────────────────────────────────────

    def caption(self, nid: int, node) -> str:
        return label(node.label)

    def caption_w(self) -> int:
        return max([width(label(n.label)) for nodes in self.graphs for n in nodes.values()] + [1])

    def measure(self, room: int):
        """Lay out every step and take the most room any of them needs."""
        known: dict = {}
        self.layouts = []
        for nodes in self.graphs:
            mark = shape(nodes)
            if mark not in known:
                known[mark] = self.layout(nodes, room) if nodes else Layout()
            self.layouts.append(known[mark])
        self.w = min(room, max([a.w for a in self.layouts] + [1]))
        self.h = max([a.h for a in self.layouts] + [1])

    def layout(self, nodes: dict, room: int) -> Layout:
        raise NotImplementedError

    def fit(self, room: int, level: int, gutter: int = 0):
        raise NotImplementedError

    def draw(self, c: Canvas, x: int, y: int, i: int, sprites: list):
        nodes, layout = self.graphs[i], self.layouts[i]
        before = self.layouts[i - 1].places if i else layout.places
        old = self.graphs[i - 1] if i else nodes
        for sx, sy, text, owners in layout.strokes:
            moved = any(before.get(o) != layout.places[o] for o in owners)
            fresh = any(o in old and old[o].links != nodes[o].links for o in owners[:1])
            style = Style(self.theme.good if fresh else self.theme.muted, None, True)
            if moved:
                sprites.append(Sprite((id(self), "stroke", sx, sy), x + sx, y + sy, text, style))
            else:
                c.put(x + sx, y + sy, text, style)
        for nid, (nx, ny) in layout.places.items():
            style = self.style(i, nid)
            if self.tall:
                for dy, edge in ((-1, "▄"), (1, "▀")):
                    sprites.append(Sprite((id(self), nid, dy), x + nx, y + ny + dy, edge * self.tile, Style(style.bg)))
            sprites.append(Sprite((id(self), nid), x + nx, y + ny, center(self.caption(nid, nodes[nid]), self.tile), style))
        self.annotate(c, x, y, i, sprites)

    def annotate(self, c, x, y, i, sprites):
        raise NotImplementedError

    def name_style(self, moves: bool) -> Style:
        return Style(self.theme.spot if moves else self.theme.steady, None, True)


# ── lists ────────────────────────────────────────────────────────────────────

class Lists(Linked):
    shape = "list"

    def __init__(self, stage, theme):
        super().__init__(stage, theme)
        first = self.graphs[0]
        self.home = [row for row, _ in self.chains(first)]             # the input's lists, node by node
        made = sorted({nid for nodes in self.graphs for nid, n in nodes.items() if n.made})
        self.rows = self.home + ([made] if made else [])
        self.where = {nid: (r, c) for r, row in enumerate(self.rows) for c, nid in enumerate(row)}
        self.random = any("random" in n.links for n in first.values())
        self.doubly = any("prev" in n.links for nodes in self.graphs for n in nodes.values())
        self._arrange()

    @staticmethod
    def chains(nodes: dict) -> list:
        """[(nodes in order, node the last one links back to or None)]"""
        after = {k: link(n, "next") for k, n in nodes.items()}
        reached = {v for v in after.values() if v is not None}
        out, seen = [], set()
        for head in [k for k in sorted(nodes) if k not in reached] + sorted(nodes):
            row, at = [], head
            while at is not None and at in nodes and at not in seen:
                seen.add(at)
                row.append(at)
                at = after[at]
            if row:
                out.append((row, at))
        return out

    def in_place(self, nodes: dict) -> bool:
        """Can every link be an arrow between two neighbours of the original order? True while reversing a list."""
        for nid, node in nodes.items():
            to = link(node, "next")
            if to is not None and (to not in self.where or self.where[to][0] != self.where[nid][0]
                                   or abs(self.where[to][1] - self.where[nid][1]) != 1):
                return False
        return True

    def _arrange(self):
        """For every step: which row and column each node is in. A list keeps its row as long as it can."""
        self.grid, last, mark = [], {}, None         # per step: ({node: (row, column)}, [nodes closing a loop])
        for nodes in self.graphs:
            now = shape(nodes)
            if now == mark:
                self.grid.append(self.grid[-1])
                continue
            mark, loops = now, []
            if self.in_place(nodes):
                places = {nid: self.where[nid] for nid in nodes}
            else:
                places, taken = {}, set()
                chains = self.chains(nodes)
                longest = max(len(row) for row, _ in chains)
                loose = [row[0] for row, _ in chains if len(row) == 1 < longest and nodes[row[0]].made]

                def wish(chain):
                    head = chain[0][0]
                    kept = last.get(head, (0, 0 if any(nid in last for nid in chain[0]) else 1))[1] == 0
                    return not kept, self.where[head][0], head
                for row, back in sorted(chains, key=wish):
                    if row[0] in loose:
                        continue
                    if row[0] in last:
                        spots = [last[row[0]][0]] if last[row[0]][1] == 0 else []
                    else:                                              # ListNode(0, head): join the row of head
                        spots = [last[nid][0] for nid in row if nid in last][:1]
                    spots += [self.where[row[0]][0], *range(len(nodes) + len(self.rows))]
                    spot = next(s for s in spots if s not in taken)
                    taken.add(spot)
                    places.update({nid: (spot, c) for c, nid in enumerate(row)})
                    if back is not None and back in row:
                        loops.append((row[-1], back))
                if loose:                              # nodes outside of any list share a row, under where they were
                    spots = [last[nid][0] for nid in loose if nid in last] + list(range(len(nodes) + len(self.rows)))
                    spot, columns = next(s for s in spots if s not in taken), set()
                    for nid in sorted(loose, key=lambda n: (n not in last, n)):
                        column = last[nid][1] if nid in last else 0
                        while column in columns:
                            column += 1
                        columns.add(column)
                        places[nid] = (spot, column)
            last = places
            self.grid.append((places, loops))

    def fit(self, room, level, gutter=0):
        text_w = self.caption_w()
        longest = max([c + 1 for places, _ in self.grid for _, c in places.values()] + [1])
        self.tall = level == 0
        for pad, gap in ((4, 5), (2, 5), (2, 3)) if level < 2 else ((2, 3),):
            self.tile, self.gap = min(16, text_w + pad), gap
            pitch = self.tile + self.gap
            if longest * pitch - gap + 7 <= room:
                break
        self.pitch, self.per_row = pitch, max(2, (room - 7 + self.gap) // pitch)
        box_h = 3 if self.tall else 1
        under, above, lines = {}, {}, {}                       # for each row of the picture, over the whole run
        self.named = []
        for i, (places, loops) in enumerate(self.grid):
            named = self._names(i, places)
            self.named.append(named)
            for nid, (row, column) in places.items():
                lines[row] = max(lines.get(row, 1), column // self.per_row + 1)
            for nid, *_, level_ in named:
                under[places[nid][0]] = max(under.get(places[nid][0], 0), level_ + 2)
            for tail, _ in loops:
                above[places[tail][0]] = 1
        self.row_y, self.line_h, y = {}, {}, 0
        for row in range(max(lines, default=0) + 1):
            if row in lines:
                self.line_h[row] = box_h + int(self.random) + under.get(row, 0) + (1 if lines[row] > 1 or self.tall else 0)
                y += above.get(row, 0)
                self.row_y[row] = y + (1 if self.tall else 0)
                y += self.line_h[row] * lines[row] + (0 if self.tall else 1)
        known: dict = {}
        self.layouts = []
        for nodes, (places, loops) in zip(self.graphs, self.grid):
            mark = (shape(nodes), tuple(places.items()))
            if mark not in known:
                known[mark] = self._coordinates(nodes, places, loops)
            self.layouts.append(known[mark])
        self.w = min(room, max([a.w for a in self.layouts] + [1]))
        self.h = max(1, y - 1)

    def _names(self, i, places) -> list:
        """[(node, text, moves, row under it)], stacked where they would overlap"""
        out, taken = [], {}
        for nid, (row, column) in sorted(places.items(), key=lambda p: p[1]):
            line, n = divmod(column, self.per_row)
            centre = n * self.pitch + middle(self.tile)
            for text, moves in self.pointers[i].get(nid, ()):
                start, level = max(0, centre - middle(width(text))), 0
                while taken.get((row, line, level), -99) >= start:
                    level += 1
                taken[row, line, level] = start + width(text)
                out.append((nid, text, moves, level))
        return out

    def _coordinates(self, nodes, places, loops) -> Layout:
        out = Layout()
        at = {spot: nid for nid, spot in places.items()}
        for nid, (row, column) in places.items():
            line, n = divmod(column, self.per_row)
            out.places[nid] = (n * self.pitch, self.row_y[row] + line * self.line_h[row])
            out.w = max(out.w, n * self.pitch + self.tile)
        back = dict(loops)
        for nid, (row, column) in places.items():
            px, py = out.places[nid]
            to, nxt, last = link(nodes[nid], "next"), at.get((row, column + 1)), at.get((row, column - 1))
            from_next = nxt is not None and nid in (link(nodes[nxt], "next"), link(nodes[nxt], "prev"))
            if nxt is not None and (to == nxt or from_next):
                arrow = "⇄" if to == nxt and from_next else "→" if to == nxt else "←"
                out.strokes.append((px + self.tile, py, center(self._shaft(arrow), self.gap), (nid, nxt) if to == nxt else (nxt, nid)))
            if to is None and nxt is None:                             # no arrow at all says it too, if there's a neighbour
                out.strokes.append((px + self.tile, py, " → None", (nid,)))
                out.w = max(out.w, px + self.tile + 7)
            if nid in back:
                (ax, ay), centre = out.places[back[nid]], middle(self.tile)
                if ay == py and px > ax:
                    out.strokes.append((ax + centre, py - (2 if self.tall else 1), "▼" + "─" * (px - ax - 1) + "╮", (nid,)))
                else:
                    out.strokes.append((px + self.tile, py, f" → back to {label(nodes[back[nid]].label)}", (nid,)))
        return out

    def _shaft(self, arrow: str) -> str:
        if self.gap < 5:
            return {"→": "─►", "←": "◄─", "⇄": "◄►"}[arrow]
        return {"→": "──►", "←": "◄──", "⇄": "◄─►"}[arrow]

    def style(self, i, nid):
        if not self.state(i, nid) and len(self.home) > 1:              # show which list each node came from
            row = self.where[nid][0]
            if row < len(self.home):
                return self.theme.tints[row % len(self.theme.tints)]
        return super().style(i, nid)

    def meanings(self):
        out = super().meanings()
        if len(self.home) > 1:
            for n, row in enumerate(self.home[:3]):
                name = next((text for text, _ in self.pointers[0].get(row[0], ())), None)
                if name:
                    out.append((self.theme.tints[n % len(self.theme.tints)], f"from {name}"))
        return out

    def annotate(self, c, x, y, i, sprites):
        places, below = self.layouts[i].places, 2 if self.tall else 1
        if self.random:
            for nid, (nx, ny) in places.items():
                to = self.graphs[i][nid].links.get("random")
                held = self.graphs[i].get(to.nid) if isinstance(to, Ref) else None
                text = f"{'random ' if self.pitch >= 11 else 'r:'}{label(held.label) if held else '–'}"
                c.put(max(0, x + nx + middle(self.tile) - middle(width(text))), y + ny + below, text, Style(self.theme.muted))
            below += 1
        arrows = set()
        for nid, text, moves, level in self.named[i]:
            centre, top = x + places[nid][0] + middle(self.tile), y + places[nid][1] + below
            style = self.name_style(moves)
            if nid not in arrows:
                arrows.add(nid)
                strong = any(m for _, m in self.pointers[i][nid])
                sprites.append(Sprite((id(self), text, "▲"), centre, top, "▲", self.name_style(strong)))
            sprites.append(Sprite((id(self), text, ""), max(0, centre - middle(width(text))), top + 1 + level, text, style))


# ── trees ────────────────────────────────────────────────────────────────────

class Trees(Linked):
    shape = "tree"

    def __init__(self, stage, theme):
        super().__init__(stage, theme)
        self.spots = [s.calls[-1].spot if s.calls else None for s in self.steps]
        self.visited = {spot for spot in self.spots if spot}

    def missing(self, i: int) -> list:
        """Parameters that are None in this step and shown as an empty place in the tree."""
        if self.spots[i] not in self.layouts[i].gaps:
            return []
        return [name for name, v in self.steps[i].calls[-1].args.items() if v is None]

    def kids(self, node) -> list:
        """[(link, child or None)] from left to right"""
        return [("left", link(node, "left")), ("right", link(node, "right"))]

    def fit(self, room, level, gutter=0):
        results = [width(text) for r in self.results for text in r.values()]
        text_w = self.caption_w()
        for self.tall, pad, gap, self.ghosts in (
                (True, 4, 3, True), (True, 4, 2, True), (True, 2, 2, True), (True, 2, 2, False), (False, 2, 2, True),
                (False, 2, 2, False), (False, 2, 1, False), (False, 0, 1, False)):
            if self.tall and level > 0:
                continue
            self.tile, self.gap = min(16, max(3, text_w + pad)), gap
            self.note = max(results) + 2 if results else 0
            self.measure(room)
            if max(a.w for a in self.layouts) <= room:
                break

    def layout(self, nodes, room):
        out, x = Layout(), 0
        inside = {k for n in nodes.values() for _, k in self.kids(n) if k is not None}
        for root in [n for n in sorted(nodes) if n not in inside]:
            x += self._place(out, nodes, root, x, int(self.tall), set()) + 3
        edges = [px + self.tile for px, _ in out.places.values()] + [gx + 3 for gx, _ in out.gaps.values()]
        out.w = max(edges + [0])
        out.h = max([py + 1 + int(self.tall) for _, py in [*out.places.values(), *out.gaps.values()]] + [0])
        return out

    def _place(self, out, nodes, nid, x, y, seen) -> int:
        """Put a subtree with its left edge at x; returns its width."""
        seen.add(nid)
        half, down = middle(self.tile), 4 if self.tall else 2
        kids = [(name, k if k in nodes and k not in seen else None) for name, k in self.kids(nodes[nid])]
        at, centres, real = x, [], []
        for n, (name, k) in enumerate(kids):
            ghost = k is None and self.ghosts and (nid, name) in self.visited
            if k is None and not ghost:
                centres.append(None)
                continue
            if any(p is not None for p in centres):
                at += self.gap
            if ghost:
                out.gaps[nid, name] = (at + 1, y + down)
                centres.append(at + 1)
                at += 3
            else:
                at += self._place(out, nodes, k, at, y + down, seen)
                centres.append(out.places[k][0] + half)
                real.append(centres[-1])
        found = [p for p in centres if p is not None]
        if not found:
            out.places[nid] = (x, y)
            return self.tile + self.note
        if len(found) == 1 and len(kids) == 2:
            centre = found[0] + (half + 2 if centres[0] is not None else -half - 2)
        else:
            centre = (found[0] + found[-1]) // 2
        if centre - half < x:                                  # no room to the left: move what was placed over
            shift = x - (centre - half)
            self._shift(out, nodes, nid, kids, shift)
            at, centre, real = at + shift, centre + shift, [p + shift for p in real]
        out.places[nid] = (centre - half, y)
        if real:
            left, right = min(real + [centre]), max(real + [centre])
            text = ""
            for px in range(left, right + 1):
                child, up = px in real, px == centre
                text += {(True, True): "│" if left == right else "├" if px == left else "┤" if px == right else "┼",
                         (True, False): "╭" if px == left else "╮" if px == right else "┬",
                         (False, True): "╰" if px == left else "╯" if px == right else "┴",
                         (False, False): "─"}[child, up]
            out.strokes.append((left, y + (2 if self.tall else 1), text, (nid, *[k for _, k in kids if k is not None])))
        return max(at - x, centre + half + 1 + self.note - x)

    def _shift(self, out, nodes, nid, kids, by):
        below = set()
        for _, k in kids:
            if k is not None:
                todo = [k]
                while todo:
                    n = todo.pop()
                    if n in nodes and n not in below:
                        below.add(n)
                        todo += [child for _, child in self.kids(nodes[n]) if child is not None]
        for n in below:
            if n in out.places:
                out.places[n] = (out.places[n][0] + by, out.places[n][1])
        for key, (gx, gy) in list(out.gaps.items()):
            if key[0] in below or key[0] == nid:
                out.gaps[key] = (gx + by, gy)
        out.strokes[:] = [(sx + by, sy, text, owners) if owners[0] in below else (sx, sy, text, owners)
                          for sx, sy, text, owners in out.strokes]

    def annotate(self, c, x, y, i, sprites):
        """Names go beside a box if there is room, or else below or above it."""
        t, layout, box = self.theme, self.layouts[i], 1 if self.tall else 0
        busy: dict = {}
        for px, py in layout.places.values():
            for dy in range(-box, box + 1):
                busy.setdefault(py + dy, []).append((px - 1, px + self.tile))
        for sx, sy, text, _ in layout.strokes:
            busy.setdefault(sy, []).append((sx, sx + width(text) - 1))
        for key, (gx, gy) in layout.gaps.items():
            if self.spots[i] == key:
                sprites.append(Sprite((id(self), "gap"), x + gx - 1, y + gy, "None", t.here))
                busy.setdefault(gy, []).append((gx - 2, gx + 3))
            else:
                c.put(x + gx, y + gy, "·", Style(t.muted))

        def free(x0, x1, row):
            return x0 >= -2 and all(x1 < a or x0 > b for a, b in busy.get(row, ()))
        for nid, (nx, ny) in layout.places.items():
            edge, result = nx + self.tile, self.results[i].get(nid)
            if result and not self.pointers[i].get(nid):
                text = f"↑{result}"
                if free(edge + 1, edge + width(text) + 1, ny):
                    c.put(x + edge + 1, y + ny, text, Style(t.good, None, True))
                    busy.setdefault(ny, []).append((edge, edge + 1 + width(text)))
        for nid, (nx, ny) in layout.places.items():
            names = self.pointers[i].get(nid)
            if not names:
                continue
            text, edge, moves = ",".join(n for n, _ in names), nx + self.tile, any(m for _, m in names)
            size, centre = width(text), nx + middle(self.tile)
            spots = [(edge + 1, ny, f"◄ {text}", edge + 2 + size), (nx - size - 3, ny, f"{text} ►", nx - 2),
                     (max(0, centre - size // 2), ny + 1 + box, text, centre - size // 2 + size),
                     (max(0, centre - size // 2), ny - 1 - box, text, centre - size // 2 + size)]
            for sx, sy, shown, end in spots:
                if sy >= 0 and free(sx, end, sy) and x + sx >= 0:
                    sprites.append(Sprite((id(self), names[0][0], "name"), x + sx, y + sy, shown, self.name_style(moves)))
                    busy.setdefault(sy, []).append((sx, end))
                    break

    def meanings(self):
        out = super().meanings()
        if any(self.results):
            out.append((Style(self.theme.good, None, True), "↑ what a call returned"))
        return out


class Tries(Trees):
    """Any number of children. A box shows the letter that leads to it."""
    shape = "trie"

    def __init__(self, stage, theme):
        super().__init__(stage, theme)
        self.letters = {nid: text for nodes in self.graphs for n in nodes.values() for text, nid in children(n)}

    def kids(self, node):
        return children(node)

    def caption_w(self):
        return max([width(v) for v in self.letters.values()] + [1])

    def caption(self, nid, node):
        return self.letters.get(nid, "•")

    @staticmethod
    def ends(node) -> bool:
        return any(v is True or isinstance(v, str) and v for v in node.extra.values())

    def style(self, i, nid):
        found = super().style(i, nid)
        return Style(self.theme.good, found.bg, True) if self.state(i, nid) in ("", "done") and self.ends(self.graphs[i][nid]) \
            else found

    def meanings(self):
        out = super().meanings()
        if any(self.ends(n) for n in self.graphs[-1].values()):
            out.append((Style(self.theme.good, self.theme.tile.bg, True), "a word ends here"))
        return out


class Graphs(Linked):
    """Nodes with neighbours, as a list of who is next to whom."""
    shape = "graph"

    def fit(self, room, level, gutter=0):
        self.tile = self.caption_w() + 2
        self.side = {made: max([width(",".join(n for n, _ in names)) + 3 for at, nodes in zip(self.pointers, self.graphs)
                                for nid, names in at.items() if nodes[nid].made == made] + [0]) for made in (False, True)}
        self.most = max([len(held.items) for nodes in self.graphs for n in nodes.values()
                         for held in [n.links.get("neighbors")] if isinstance(held, Seq)] + [1])
        self.measure(room)

    def layout(self, nodes, room):
        out, x = Layout(), 0
        for made in (False, True):
            group = sorted((k for k, n in nodes.items() if n.made == made), key=lambda k: (str(type(nodes[k].label)), nodes[k].label))
            side = self.side[made]
            for row, nid in enumerate(group):
                held = nodes[nid].links.get("neighbors")
                names = [label(nodes[r.nid].label) for r in held.items if isinstance(r, Ref) and r.nid in nodes] \
                    if isinstance(held, Seq) else []
                out.places[nid] = (x + side, 1 + row)
                out.strokes.append((x + side + self.tile, 1 + row, " → " + ("  ".join(names) if names else "–"), (nid,)))
            if group:
                out.strokes.append((x + side, 0, "the copy" if made else "the graph", ()))
                x += side + self.tile + 3 + self.most * self.tile + 2
                out.h = max(out.h, 1 + len(group))
        out.w = x
        return out

    def annotate(self, c, x, y, i, sprites):
        for nid, (nx, ny) in self.layouts[i].places.items():
            names = self.pointers[i].get(nid)
            if names:
                text = ",".join(n for n, _ in names) + " ►"
                sprites.append(Sprite((id(self), names[0][0], "name"), x + nx - 1 - width(text), y + ny, text,
                                      self.name_style(any(m for _, m in names))))


SHAPES = (Lists, Trees, Tries, Graphs)
