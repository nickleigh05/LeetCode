"""Self-contained tests: they write their own solution files, so they don't depend on any repo layout.

    python -B -m unittest discover tools/viz/tests
"""

import contextlib
import io
import os
import re
import signal
import sys
import tempfile
import time
import types
import unittest
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import viz  # noqa: E402
from vizlib import loader, player, recorder  # noqa: E402
from vizlib.canvas import PALETTES, _codes, nearest  # noqa: E402
from vizlib.scene import Scene, Show  # noqa: E402
from vizlib.theme import Style, Theme, contrast  # noqa: E402

TWO_SUM = '''"""
1. Two Sum

Easy

Given an array of integers, return indices of the two numbers that add up to target.

Example 1:

    Input: nums = [2,7,11,15], target = 9
    Output: [0,1]

Example 2:

    Input: nums = [3,3], target = 6
    Output: [0,1]
"""

class Solution:
    def twoSum(self, nums: List[int], target: int) -> List[int]:
        seen = {}
        for i, n in enumerate(nums):
            if target - n in seen:
                return [seen[target - n], i]
            seen[n] = i
'''

SEARCH = '''"""
704. Binary Search

Example 1:

    Input: nums = [-1,0,3,5,9,12], target = 9
    Output: 4
"""

class Solution:
    def search(self, nums: List[int], target: int) -> int:
        a, b = 0, len(nums) - 1
        while a <= b:
            half = (a + b) // 2
            if nums[half] == target:
                return half
            elif nums[half] < target:
                a = half + 1
            else:
                b = half - 1
        return -1
'''

REVERSE = '''"""
206. Reverse Linked List

Example 1:

    Input: head = [1,2,3]
    Output: [3,2,1]
"""

class Solution:
    def reverseList(self, head: Optional[ListNode]) -> Optional[ListNode]:
        prev = None
        while head:
            head.next, prev, head = prev, head, head.next
        return prev
'''

DEPTH = '''"""
104. Maximum Depth of Binary Tree

Example 1:

    Input: root = [3,9,20,null,null,15,7]
    Output: 3
"""

class Solution:
    def maxDepth(self, root: Optional[TreeNode]) -> int:
        if not root:
            return 0
        return 1 + max(self.maxDepth(root.left), self.maxDepth(root.right))
'''

ISLANDS = '''"""
200. Number of Islands

Example 1:

    Input: grid = [["1","1","0"],["0","0","0"],["0","0","1"]]
    Output: 2
"""

class Solution:
    def numIslands(self, grid: List[List[str]]) -> int:
        count = 0
        for r in range(len(grid)):
            for c in range(len(grid[0])):
                if grid[r][c] == "1":
                    count += 1
                    todo = deque([(r, c)])
                    while todo:
                        y, x = todo.popleft()
                        if 0 <= y < len(grid) and 0 <= x < len(grid[0]) and grid[y][x] == "1":
                            grid[y][x] = "0"
                            todo.extend([(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)])
        return count
'''

MIN_STACK = '''"""
155. Min Stack

Example 1:

    Input
    ["MinStack","push","push","getMin","pop","top"]
    [[],[2],[-3],[],[],[]]
    Output
    [null,null,null,-3,null,2]
"""

class MinStack:
    def __init__(self):
        self.items = []

    def push(self, val: int) -> None:
        self.items.append((val, min(val, self.items[-1][1]) if self.items else val))

    def pop(self) -> None:
        self.items.pop()

    def top(self) -> int:
        return self.items[-1][0]

    def getMin(self) -> int:
        return self.items[-1][1]
'''

TRIE = '''"""
208. Trie

Example 1:

    Input
    ["Words","add","add","has","has"]
    [[],["to"],["tea"],["tea"],["te"]]
    Output
    [null,null,null,true,false]
"""

class Words:
    def __init__(self):
        self.root = {}

    def add(self, word):
        node = self.root
        for letter in word:
            if letter not in node:
                node[letter] = {}
            node = node[letter]
        node["$"] = True

    def has(self, word):
        node = self.root
        for letter in word:
            if letter not in node:
                return False
            node = node[letter]
        return "$" in node
'''

IN_PLACE = '''"""
283. Move Zeroes

Example 1:

    Input: nums = [0,1,0,3]
    Output: [1,3,0,0]
"""

def moveZeroes(nums):
    write = 0
    for read in range(len(nums)):
        if nums[read]:
            nums[write], nums[read] = nums[read], nums[write]
            write += 1
'''

USES_BISECT = '''"""
1268. Example

Example 1:

    Input: words = ["a","c","e"], target = "d"
    Output: 2
"""

class Solution:
    def find(self, words: List[str], target: str) -> int:
        return bisect.bisect_left(words, target)
'''

BITS = '''"""
191. Number of 1 Bits

Example 1:

    Input: n = 11
    Output: 3
"""

class Solution:
    def hammingWeight(self, n: int) -> int:
        ones = 0
        while n:
            n &= n - 1
            ones += 1
        return ones
'''

EVERYTHING = {"1.py": TWO_SUM, "704.py": SEARCH, "206.py": REVERSE, "104.py": DEPTH, "200.py": ISLANDS,
              "155.py": MIN_STACK, "283.py": IN_PLACE, "1268.py": USES_BISECT, "191.py": BITS, "208.py": TRIE}
KITTY = Theme("#251f17")


def write(directory, name, source):
    path = os.path.join(directory, name)
    with open(path, "w") as f:
        f.write(source)
    return path


def record(source, name="1.py", limit=3000, **options):
    with tempfile.TemporaryDirectory() as d:
        problem = loader.load(write(d, name, source), **options)
    return problem, recorder.run(problem, max_steps=limit)


def verdict(problem, run):
    return loader.outcome(problem, run.result, run.arguments).verdict


def show(source, theme=KITTY, **options):
    return Show(*record(source, **options), theme)


def step_where(shown, words):
    """The first step whose sentence contains these words."""
    return next(i for i, story in enumerate(shown.stories) if words in story.text())


class ReadingExamples(unittest.TestCase):
    def test_plain(self):
        self.assertEqual(loader.parse_inputs("nums = [2,7,11,15], target = 9"),
                         {"nums": [2, 7, 11, 15], "target": 9})

    def test_json_words(self):
        self.assertEqual(loader.parse_inputs("ok = true, x = null"), {"ok": True, "x": None})

    def test_json_words_inside_strings_are_kept(self):
        self.assertEqual(loader.parse_inputs('s = "true null"'), {"s": "true null"})

    def test_arguments_run_together(self):
        self.assertEqual(loader.parse_inputs('a = "x"b = "y z"'), {"a": "x", "b": "y z"})
        self.assertEqual(loader.parse_inputs("a = [1, 2]    b = [3]"), {"a": [1, 2], "b": [3]})

    def test_numbers_run_together(self):
        for text in ("x = 2y = -7z = 4.5", "x=2y=-7z=4.5"):
            self.assertEqual(loader.parse_inputs(text), {"x": 2, "y": -7, "z": 4.5})
        self.assertEqual(loader.parse_inputs('s = "a = 2b = 3"t = 1'), {"s": "a = 2b = 3", "t": 1})

    def test_invisible_characters_from_a_web_page(self):
        self.assertEqual(loader.parse_inputs("a = [1,2]\u200b\u200b,\u00a0b = 3\ufeff"), {"a": [1, 2], "b": 3})
        self.assertEqual(verdict(*record(TWO_SUM.replace("Output: [0,1]", "Output: [0,1]\u200b\u200b"))), "match")

    def test_unreadable_input_is_a_clear_error(self):
        for text in ("nums", "nums = [1,2", "nums = open('x')"):
            with self.subTest(text), self.assertRaises(loader.VizError):
                loader.parse_inputs(text)


class Loading(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)

    def test_second_example_and_title(self):
        problem = loader.load(write(self.dir.name, "1.py", TWO_SUM), example=2)
        self.assertEqual(problem.values, {"nums": [3, 3], "target": 6})
        self.assertEqual((problem.title, problem.difficulty, problem.example_no, problem.example_count),
                         ("1. Two Sum", "Easy", 2, 2))
        self.assertIn("return indices", problem.goal)

    def test_a_number_is_found_with_a_custom_pattern(self):
        os.makedirs(os.path.join(self.dir.name, "src", "easy"))
        write(os.path.join(self.dir.name, "src", "easy"), "0001.py", TWO_SUM)
        problem = loader.load("1", root=self.dir.name, pattern="src/*/{n:04d}.py")
        self.assertTrue(problem.path.endswith("0001.py"))

    def test_a_file_without_an_example_is_reported(self):
        path = write(self.dir.name, "x.py", "class Solution:\n    def f(self, a): return a\n")
        with self.assertRaises(loader.VizError):
            loader.load(path)

    def test_own_input_replaces_the_example(self):
        problem = loader.load(write(self.dir.name, "1.py", TWO_SUM), inputs="nums = [1,5,5], target = 10")
        self.assertEqual(problem.values["nums"], [1, 5, 5])
        self.assertFalse(problem.has_expected)

    def test_own_calls_of_a_class(self):
        for text in ('["MinStack","push","top"], [[],[5],[]]', '["MinStack","push","top"]\n[[],[5],[]]'):
            problem, run = record(MIN_STACK, inputs=text)
            self.assertEqual(run.answers, [None, None, 5])
            self.assertEqual((problem.example_no, problem.has_expected), (0, False))
        with self.assertRaisesRegex(loader.VizError, r'like --input \'\["MinStack", "push"\], \[\[\], \[2\]\]\''):
            record(MIN_STACK, inputs="x = 3")

    def test_node_classes_of_the_file_itself(self):
        loop = "    def f(self, head):\n        out = []\n        while head:\n" \
               "            out.append(head.val)\n            head = head.next\n        return out\n"
        for init in ("    def __init__(self, x):\n        self.val = x\n        self.next = None\n",
                     "    def __init__(self, val=0, next=None):\n        self.val, self.next = val, next\n", "    pass\n"):
            source = f'class ListNode:\n{init}\nclass Solution:\n{loop.replace("head):", "head: ListNode):")}'
            self.assertEqual(record(source, inputs="[1,2,3]")[1].value.items, (1, 2, 3))
        graph = "class Node:\n    def __init__(self, val, neighbors):\n        self.val, self.neighbors = val, neighbors\n\n" \
                "def degree(node: 'Node'):\n    many = len(node.neighbors)\n    return many\n"
        self.assertEqual(record(graph, inputs="[[2,3],[1],[1]]")[1].value, 2)

    def test_own_input_gets_the_same_kind_of_answer_as_the_example(self):
        for source, text, where, value in ((REVERSE, "[1,2]", "", [2, 1]), (REVERSE, "[]", "", []),
                                           (IN_PLACE, "[0,1,0,3]", "nums", [1, 3, 0, 0])):
            problem, run = record(source, inputs=text)
            got = loader.outcome(problem, run.result, run.arguments)
            self.assertEqual((got.where, got.value, got.verdict), (where, value, "unknown"))

    def test_own_input_is_called_what_the_solution_calls_it(self):
        self.assertEqual(record(TWO_SUM, inputs="[3,3], 6")[0].values, {"nums": [3, 3], "target": 6})
        with self.assertRaisesRegex(loader.VizError, r"no target; the solution takes twoSum\(nums, target\)"):
            record(TWO_SUM, inputs="nums = [3,3]")

    def test_one_value_on_each_line(self):
        self.assertEqual(loader.parse_inputs('"abcde"\n"ace"\n'), {"#1": "abcde", "#2": "ace"})
        self.assertEqual(loader.parse_inputs("[1,2]\n[0]"), {"#1": [1, 2], "#2": [0]})
        self.assertEqual(loader.parse_inputs("a = [1,\n2]"), {"a": [1, 2]})

    def test_input_that_does_not_fit_names_the_parameters(self):
        with self.assertRaisesRegex(loader.VizError, r"has foo, but the solution takes twoSum\(nums, target\)"):
            loader.load(write(self.dir.name, "1.py", TWO_SUM), inputs="foo = 3")


class Recording(unittest.TestCase):
    def test_every_sample_gets_the_expected_answer(self):
        for name, source in EVERYTHING.items():
            with self.subTest(name):
                problem, run = record(source, name)
                self.assertIsNone(run.error)
                self.assertEqual(verdict(problem, run), "match")

    def test_copies_do_not_change_later(self):
        _, run = record(TWO_SUM)
        sizes = [len(s.layers[-1].vars["seen"].items) for s in run.steps if s.layers and "seen" in s.layers[-1].vars]
        self.assertEqual((sizes[0], sizes[-1]), (0, 1))
        self.assertEqual(sizes, sorted(sizes))

    def test_class_design_records_every_answer(self):
        _, run = record(MIN_STACK, "155.py")
        self.assertEqual(run.answers, [None, None, None, -3, None, 2])

    def test_endless_solution_is_cut_off(self):
        _, run = record(TWO_SUM.replace("seen[n] = i", "seen[n] = i\n            while True:\n                pass"), limit=60)
        self.assertTrue(run.truncated)
        self.assertEqual(run.steps[-1].kind, "stopped")

    def test_an_empty_answer_is_not_mistaken_for_a_changed_input(self):
        source = REVERSE.replace("[1,2,3]", "[7]").replace("[3,2,1]", "[]").replace("return prev", "return None if prev else prev")
        problem, run = record(source)
        got = loader.outcome(problem, run.result, run.arguments)
        self.assertEqual((got.where, got.value, got.verdict), ("", [], "match"))

    def test_return_none_still_means_in_place(self):
        problem, run = record(IN_PLACE + "    return None\n")
        self.assertEqual(loader.outcome(problem, run.result, run.arguments).where, "nums")
        self.assertEqual(verdict(problem, run), "match")

    @unittest.skipUnless(hasattr(signal, "setitimer"), "needs timers")
    def test_one_slow_statement_is_cut_off(self):
        slow = "sum(1 for _ in iter(int, 1))"
        with tempfile.TemporaryDirectory() as d:
            problem = loader.load(write(d, "1.py", TWO_SUM.replace("seen[n] = i", slow)))
            module = loader.load(write(d, "2.py", TWO_SUM + slow))
        before, start = signal.getsignal(signal.SIGALRM), time.monotonic()
        run = recorder.run(problem, max_seconds=0.3)
        self.assertEqual((run.truncated, run.steps[-1].kind), (True, "stopped"))
        with self.assertRaisesRegex(loader.VizError, "takes more than 0.3 seconds"):
            recorder.run(module, max_seconds=0.3)
        self.assertLess(time.monotonic() - start, 5)
        self.assertEqual(signal.getsignal(signal.SIGALRM), before)
        self.assertEqual(signal.getitimer(signal.ITIMER_REAL)[0], 0)

    def test_asking_for_input_or_leaving_is_an_error(self):
        for line, words in (("input()", "asks for keyboard input"), ("raise SystemExit(3)", "SystemExit")):
            before = sys.stdin
            _, run = record(TWO_SUM.replace("seen[n] = i", line))
            self.assertIn(words, run.error)
            self.assertEqual(run.steps[-1].kind, "error")
            self.assertIs(sys.stdin, before)

    def test_exception_is_recorded_not_raised(self):
        problem, run = record(TWO_SUM.replace("seen[n] = i", "1 / 0"))
        self.assertIn("ZeroDivisionError", run.error)
        self.assertEqual(run.steps[-1].kind, "error")


class Narration(unittest.TestCase):
    def test_a_check_says_the_numbers_the_answer_and_what_follows(self):
        told = [s.text() for s in show(SEARCH).stories]
        self.assertIn("CHECK: Is nums[half] < target? | 3 < 9 | YES | move a to half + 1", told)
        self.assertIn("CHECK: Is nums[half] == target? | 9 == 9 | YES | return half", told)

    def test_a_method_named_like_a_list_method_is_not_confused_with_it(self):
        told = [s.text() for s in show(MIN_STACK).stories]
        self.assertTrue(any(t.startswith("TAKE: Pop (-3, -3) off the top of self.items") for t in told), told)
        self.assertFalse(any(t.startswith("BACK") for t in told))

    def test_skipping_and_leaving_say_where_to(self):
        told = " ".join(s.text() for s in show(IN_PLACE).stories)
        self.assertIn("NO | go to the next round", told)
        told = " ".join(s.text() for s in show(REVERSE).stories)
        self.assertIn("leave the loop, then return prev", told)

    def test_newer_python(self):
        source = "def f(ops, need):\n    out = 0\n    while (left := need - out) > 0:\n        match ops.pop():\n" \
                 "            case ('add', n):\n                out += n\n            case _:\n                out += 1\n    return out\n"
        told = [s.text() for s in show(source, inputs="[('x',), ('add', 2)], 3").stories]
        self.assertIn("CHECK: Is left > 0? | left = need - out = 3 - 0 = 3   3 > 0 | YES | start looping", told)
        self.assertIn("MATCH: (\"add\", 2) fits case ('add', n) | that is ops.pop()", told)
        self.assertIn("ADD: Add 2 to out: 0 → 2", told)
        self.assertIn('MATCH: None of the other cases fit ("x",) | that is ops.pop()', told)

    def test_a_trie_made_of_dictionaries_is_a_trie(self):
        shown = show(TRIE)
        told = [s.text() for s in shown.stories]
        self.assertIn('ADD: Add a node for "o" below node "t" | because letter is not in node', told)
        self.assertIn('SET: Mark node "tea" as the end of a word', told)
        self.assertEqual([w.kind for w in shown.linked], ["linked"])

    def test_the_last_sentence_gives_the_answer(self):
        self.assertIn("[0, 1]", show(TWO_SUM).stories[-1].text())


class Drawing(unittest.TestCase):
    def test_positions_are_found_by_use_not_by_name(self):
        shown = show(SEARCH)
        text = Scene(shown, 113, 40).canvas(step_where(shown, "Is nums[half] == target?")).text()
        self.assertRegex(text, r"a +half +b")

    def test_every_kind_of_picture_is_drawn(self):
        for name, words in {"1.py": ("seen", "▲"), "206.py": ("→", "head"), "104.py": ("╭", "15"), "200.py": ("grid", "count"),
                            "155.py": ("top", "push(2)"), "191.py": ("1   0   1   0", "= 10")}.items():
            shown = show(EVERYTHING[name], name=name)
            scene = Scene(shown, 113, 47)
            page = "\n".join(scene.canvas(i).text() for i in range(len(shown.run.steps)))
            for word in words:
                with self.subTest(name, word=word):
                    self.assertIn(word, page)

    def test_input_and_output_are_always_visible(self):
        shown = show(TWO_SUM)
        for size in ((229, 47), (113, 47), (80, 24), (50, 16)):
            scene = Scene(shown, *size)
            for i in range(len(shown.run.steps)):
                text = scene.canvas(i).text()
                self.assertIn("INPUT", text)
                self.assertIn("OUTPUT", text)
            self.assertIn("matches the example", text)

    def test_the_line_that_ran_is_marked(self):
        shown = show(TWO_SUM)
        scene = Scene(shown, 113, 47)
        for i in range(1, len(shown.run.steps) - 1):
            line = shown.lines_of(i)[0]
            self.assertRegex(scene.canvas(i).text(), rf"❯ +{line}\b")

    def test_any_window_size_works(self):
        for name, source in EVERYTHING.items():
            shown = show(source, name=name)
            for size in ((1, 1), (20, 5), (50, 16), (60, 20), (80, 24), (95, 30), (96, 30), (130, 60), (300, 90)):
                with self.subTest(name, size=size):
                    scene = Scene(shown, *size)
                    for i in range(0, len(shown.run.steps), 4):
                        canvas = scene.canvas(i, 0.5)
                        self.assertEqual((len(canvas.cells), len(canvas.cells[0])), size[::-1])

    def test_a_small_window_says_so(self):
        self.assertIn("make the window larger", Scene(show(TWO_SUM), 40, 12).canvas(0).text())

    def test_pointers_travel(self):
        shown = show(SEARCH)
        scene, i = Scene(shown, 113, 40), step_where(shown, "Move a from 0 to 3")

        def place(t):
            pictures = [row[54:] for row in scene.canvas(i, t).text().split("\n")]
            return next(m.start() for row in pictures for m in re.finditer(r"\ba\b", row) if re.search(r"half.* b$", row))
        self.assertTrue(scene.moves(i))
        self.assertLess(place(0.2), place(1.0))


class Rows(unittest.TestCase):
    """What is marked inside the rows of a hash map."""
    SOURCE = "def f(edges):\n    graph = {1: []}\n    for b in edges:\n        graph[1].append((b, 'ab'))\n" \
             "    n = 0\n    for other in graph[1]:\n        n += 1\n    return n\n"

    def colours(self, shown, step):
        """The backgrounds of both items in the row of key 1."""
        page = Scene(shown, 113, 40).canvas(step)
        row, line = next((n, line) for n, line in enumerate(page.text().split("\n")) if "7,ab  8,ab" in line)
        return [page.cells[row][line.index(text)][1].bg for text in ("7,ab", "8,ab")]

    def test_only_the_new_item_is_new(self):
        shown = show(self.SOURCE, inputs="[7,8]")
        self.assertEqual(self.colours(shown, step_where(shown, 'Add (8, "ab") to graph')), [KITTY.tile.bg, KITTY.new.bg])

    def test_the_item_of_this_round_is_marked(self):
        shown = show(self.SOURCE, inputs="[7,8]")
        for words, colours in (("Start the loop: other", [KITTY.read.bg, KITTY.tile.bg]),
                               ("Next round: other", [KITTY.tile.bg, KITTY.read.bg])):
            self.assertEqual(self.colours(shown, step_where(shown, words)), colours)


class Colours(unittest.TestCase):
    def test_every_word_is_readable_on_every_background(self):
        for background in ("#000000", "#1b1b1b", "#251f17", "#0d1117", "#002b36", "#282a36", "#3b4252", "#ffffff", "#fdf6e3"):
            for name, text, behind in Theme(background).pairs():
                with self.subTest(name, on=background):
                    self.assertGreaterEqual(contrast(text, behind), 4.5)


    def test_every_word_is_still_readable_with_256_colours(self):
        palette = PALETTES["256"]
        for background in ("#000000", "#1b1b1b", "#251f17", "#282a36", "#ffffff"):
            theme = Theme(background)
            for name, text, behind in theme.pairs():
                on = background if behind == background else palette[nearest(behind, "256")]
                shown = palette[nearest(text, "256", on, behind) if behind != background else nearest(text, "256")]
                with self.subTest(name, on=background):
                    self.assertGreaterEqual(contrast(shown, on), 4.2)
            grey = [int(palette[nearest(theme.surface, "256")][k:k + 2], 16) for k in (1, 3, 5)]
            self.assertLess(max(grey) - min(grey), 20, "the code panel has turned into a colour")

    def test_the_escape_codes_of_every_kind_of_terminal(self):
        style = Style("#ffffff", "#000000", True)
        self.assertEqual({system: _codes(style, system) for system in ("truecolor", "256", "standard")}, {
            "truecolor": "\x1b[1;38;2;255;255;255;48;2;0;0;0m", "256": "\x1b[1;38;5;231;48;5;16m", "standard": "\x1b[1;97;40m"})


class Keyboard(unittest.TestCase):
    def keys(self, count, fd=None):
        screen = player.Terminal()
        screen.fd, screen.waiting, screen.size = fd, [], None
        return [screen.key(0.05) for _ in range(count)]

    def test_escape_codes(self):
        out, into = os.pipe()
        self.addCleanup(os.close, out)
        os.write(into, b"\x1b[C\x1bOD\x1b[A\t \r")
        os.close(into)
        self.assertEqual(self.keys(7, out), ["right", "left", "up", "x", " ", "right", "q"])      # q: nobody is there

    def test_windows_key_codes(self):
        pressed = list("\xe0M\xe0K\x00H+s")
        windows = types.SimpleNamespace(kbhit=lambda: bool(pressed), getwch=lambda: pressed.pop(0))
        with mock.patch.dict(sys.modules, {"msvcrt": windows}):
            self.assertEqual(self.keys(6), ["right", "left", "up", "+", "s", None])


class CommandLine(unittest.TestCase):
    def run_viz(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = viz.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)

    def test_dump_prints_every_step(self):
        code, out, _ = self.run_viz(write(self.dir.name, "1.py", TWO_SUM), "--dump")
        self.assertEqual(code, 0)
        self.assertIn("step 1 of ", out)
        self.assertIn("matches the example", out)

    def test_a_missing_file_is_a_message_not_a_traceback(self):
        code, _, err = self.run_viz("nowhere.py", "--dump")
        self.assertEqual(code, 2)
        self.assertTrue(err.startswith("viz: "))

    def test_check_lists_the_solutions_a_page_links_to(self):
        write(self.dir.name, "1.py", TWO_SUM)
        write(self.dir.name, "2.py", TWO_SUM.replace("[0,1]", "[5,6]", 1))
        page = write(self.dir.name, "list.md", "[a](1.py) [b](1.py) [site](https://example.com/x.py)")
        self.assertEqual(self.run_viz("--check", page)[0], 0)
        page = write(self.dir.name, "list.md", "[a](1.py) [b](2.py) [c](gone.py)")
        code, out, _ = self.run_viz("--check", page)
        self.assertEqual(code, 1)
        self.assertIn("3 solutions: 1 work, 2 don't work", out)

    def test_check_tries_every_example_and_every_solution(self):
        write(self.dir.name, "1.py", TWO_SUM)
        write(self.dir.name, "2.py", "[5,6]".join(TWO_SUM.rsplit("[0,1]", 1)))
        write(self.dir.name, "3.py", TWO_SUM + "\nclass Solution:\n    def twoSum(self, nums, target):\n        return 1 / 0\n")
        _, out, _ = self.run_viz("--check", write(self.dir.name, "list.md", "[a](1.py) [b](2.py) [c](3.py)"))
        self.assertIn("steps, 2 examples", out)
        self.assertIn("example 2: ", out)
        self.assertIn("solution 2, example 1: crashed: ZeroDivisionError: division by zero (and 1 more)", out)

    def test_pandas_is_a_clear_error(self):
        code, _, err = self.run_viz(write(self.dir.name, "1.py", "import pandas as pd\n" + TWO_SUM), "--dump")
        self.assertEqual(code, 2)
        self.assertIn("pandas", err)


if __name__ == "__main__":
    unittest.main()
