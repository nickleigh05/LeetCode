# viz

Watch a Python solution run, line by line, in the terminal: the code on one side, pictures of its variables on
the other, and for every step a sentence that says what happened and what comes next. It runs the solution on
an example from the file's own docstring. Nothing in the solution has to change.

```
pip install -r tools/viz/requirements.txt
python tools/viz/viz.py 1                        # problem number, found under ./problems/*/1.py
python tools/viz/viz.py path/to/solution.py      # or any file
python tools/viz/viz.py 3 -e 2                   # second example in the docstring
python tools/viz/viz.py 104 -s 2                 # second solution in the file
python tools/viz/viz.py 1 -i "nums = [3,3], target = 6"     # your own input
python tools/viz/viz.py 155 -i '["MinStack","push","top"], [[],[5],[]]'
python tools/viz/viz.py 1 --step                 # start paused
python tools/viz/viz.py 1 --dump                 # print every step instead of playing
python tools/viz/viz.py --check roadmap.md       # run every example of every solution a markdown file links to
```

`-i` also takes the values without their names, separated by commas or one on each line like LeetCode's test cases.

| Key | |
|---|---|
| space | play / pause |
| ← → | one step back / forward |
| ↑ ↓ | the same line of code, earlier / later |
| + - | speed |
| x / s | next example / next solution |
| r / e / q | restart / end / quit |

## What it draws

What a variable is gets worked out from how the code uses it, so names don't matter. Two pictures need a hint
in the words as well: bars (a list called `height`, `prices`, `walls`, ...) and intervals (the problem says so).

| In the code | On the screen |
|---|---|
| list or string | a row of boxes; every variable used as a position in it is an arrow with its name |
| two positions compared with each other | the part between them is shaded |
| list of heights or prices | bars |
| list of lists | a grid, with the row and column the code is at |
| list of intervals | bars on a number line |
| `dict`, `set` | a table, a row of items |
| `deque`, `heapq`, a list that is pushed to and popped from | a queue with its front and back, the next items out, a pile |
| `ListNode`, `TreeNode`, graph nodes, tries (also ones made of dictionaries) | linked boxes, a tree, a list of neighbours |
| a middle between two numbers that aren't positions | the range that is still possible |
| numbers used with `&`, `\|`, `^`, `<<`, `>>` | their bits |
| anything else | its name and value |

## What it needs from a file

- A docstring with `Input: name = value, ...` and `Output: ...` lines as on LeetCode, or `--input`. For
  class-design problems: the two lists (method names, arguments) and the output.
- A `class Solution`, a design class or a top-level function. `List`, `ListNode`, `TreeNode`, `deque`, `heapq`
  and the like don't need to be imported.

With `--root DIR` and `--pattern "src/*/{n:04d}.py"` (or `$VIZ_PATTERN`) problem numbers work in other layouts.

## Limits

- Recording stops after 3000 steps or 10 seconds. A single call into C, like `sum(range(10**10))`, can't be
  interrupted, and on Windows neither can a single statement.
- `input()` in a solution is an error, and pandas problems can't be shown.
- A terminal of at least 50 × 16; from 96 columns on, the code and the pictures are side by side.
- Colours are mixed to fit the terminal's background. `--theme light` or `--theme dark` overrides what it detects.
  With 256 colours it looks almost the same; with 16 it is readable, but the meaning of some colours is lost.
- The keys on Windows are only tested with a stand-in for its keyboard module.

## Files

| `vizlib/` | |
|---|---|
| `loader.py`, `given.py` | find the file, read the example, build the arguments |
| `code.py` | add recorders to the source; work out what each variable is for |
| `recorder.py`, `values.py` | run it and keep an unchangeable copy of every variable after every statement |
| `moment.py`, `story.py` | what one step read and changed, and the sentence about it |
| `stage.py` | choose a picture for each variable and what to mark in it |
| `widgets.py`, `strips.py`, `linked.py` | the pictures |
| `scene.py`, `canvas.py`, `theme.py` | the page, the characters on it, the colours |
| `player.py`, `check.py` | keys and animation; `--check` |

Tests: `python -B -m unittest discover tools/viz/tests`
