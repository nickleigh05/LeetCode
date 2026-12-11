# Foolproof DSA Plan

[Finish line](#finish-line) · [Rules](#rules) · [Phase 0](#phase-0-foundations) · [Pass 1](#pass-1-core-patterns) · [Pass 2](#pass-2-neetcode-150-and-new-topics) · [Pass 3](#pass-3-interview-performance) · [Early interview](#if-an-interview-comes-early) · [Timeline](#timeline)

From beginner to ready for nearly any intern technical round. Assumes about 1.5–2 hours a day, 6 days a week, in Python. You move on when you pass a stage's test, not when a date arrives.

## Finish line

You're ready for nearly any intern technical round when all of these are true:

- **Easy:** solved cold in 10–15 minutes while talking.
- **Medium in a pattern you know:** about 20 minutes. Some companies ask two in one 45-minute round.
- **Unseen Medium:** you solve about 7 out of 10 within 35 minutes, with no hints.
- **Weekly contest:** Q1 and Q2 every time, Q3 about half the time.
- **Mock interviews:** three in a row that the interviewer would pass.
- **Online assessment (OA):** a full timed practice test with nearly all hidden tests passing.

## Rules

Each rule guards against a common way study plans fail.

1. **A problem only counts when you solve it cold:** blank file, no hints, no walkthrough. If you needed help, redo it from a blank file after 2–3 days and again a week later (the [burnout.md](burnout.md) rule). Don't open your old `problems/` file for a problem until you've solved it again.
2. **Do the re-solves that are due before any new problem.** This is what stops you from forgetting.
3. **At most 3 new problems per session.** One re-solve still counts as a good day. Take one day off a week, and don't keep streaks.
4. **When you're stuck:** put in 20–30 minutes of real effort first. Then go one step at a time: a hint phrased as a question → the idea → the approach in words → a video, stopped before the code. You still write the code yourself, and the problem goes on the re-solve list.
5. **After every problem (2 minutes):** write down the pattern, the time and space complexity, and the one insight that unlocked it. Then compare with the walkthrough.
6. **Practice the way you'll be tested:** turn AI autocomplete off, use LeetCode's editor or a plain file, and trace the code by hand before you press Run. Do at least one problem per session out loud.
7. **No Hards until Pass 2.** Intern interviews screen on clean Mediums, and a Hard done with help teaches less than an Easy done cold.
8. **A topic is finished only when all three are true:**
   - Every **Check Yourself** box in its lesson is honestly true. Skip the "solved a Hard" box until Pass 2.
   - You can type its [template](../../materials/appendix/templates/README.md) from memory, and it runs.
   - Each cluster ends with two Mediums solved without help (the [burnout.md](burnout.md) rule).

## Phase 0: Foundations

Week 1, or one sitting if you already know this.

1. Read [roadmap](../../roadmap.md) unit `00 · Foundations` (lessons 00a–00g).
2. Do [00f](../../materials/learning/00f-foundations-practice.md)'s drills on loops and built-in costs.
3. Read [how-to-approach-a-problem](../../materials/guides/how-to-approach-a-problem.md) and [constraints-cheatsheet](../../materials/guides/constraints-cheatsheet.md).

**Test:** in a blank file, with no lookups, in 20 minutes, write and run:

- character counts two ways: [`Counter`](../../materials/syntax/counter.md), and a dict with [`.get`](../../materials/syntax/dict-methods.md)
- grouping with [`defaultdict(list)`](../../materials/syntax/defaultdict.md)
- a [sort](../../materials/syntax/sorting-key.md) by the 2nd field descending, then by the 1st ascending
- a BFS loop using a [`deque`](../../materials/syntax/deque-basics.md)
- [heap](../../materials/syntax/heapq-module.md) push and pop, a max-heap made by negating values, and `(priority, item)` tuples
- [`bisect_left` vs `bisect_right`](../../materials/syntax/bisect-module.md)
- `ListNode` and `TreeNode` [classes](../../materials/syntax/class-basics.md), then build a 3-node list and print it
- a recursive function memoized with [`@cache`](../../materials/syntax/functools-cache.md)
- an r×c [grid](../../materials/syntax/nested-lists.md) built correctly, and why `[[0]*c]*r` breaks
- a string built with [`''.join`](../../materials/syntax/string-join-slice.md); [`float('inf')`](../../materials/syntax/float-inf.md); [`//` and `%`](../../materials/syntax/integer-division-modulo.md) on negative numbers

Then say out loud what each of these [costs](../../materials/guides/python-operation-costs.md): `x in list` vs `x in set`, `list.pop(0)`, slicing, `sorted`. For anything you miss, read its linked page and take the test again.

## Pass 1: Core patterns

[burnout.md](burnout.md), 139 problems, ~10–12 weeks. Work through its clusters in order, under its coaching rules. Before each topic, read the matching lessons:

| burnout.md topic | Lessons to read first |
|---|---|
| 1 Arrays & hashing | [01](../../materials/learning/01-arrays-hashing.md); [01b](../../materials/learning/01b-prefix-sums.md) before cluster 1.4 |
| 2 Two pointers · 3 Sliding window · 4 Stack | [02](../../materials/learning/02-two-pointers.md) · [03](../../materials/learning/03-sliding-window.md) · [04](../../materials/learning/04-stack.md) |
| 5 Binary search | [05](../../materials/learning/05-binary-search.md), [05b](../../materials/learning/05b-sorting.md) |
| 6 Linked list | [04b](../../materials/learning/04b-recursion.md) recursion first (trees, backtracking and DP build on it), then [06](../../materials/learning/06-linked-list.md) |
| 7 Trees · 8 Heap · 9 Backtracking | [07](../../materials/learning/07-trees.md) · [09](../../materials/learning/09-heap-priority-queue.md) · [10](../../materials/learning/10-backtracking.md) |
| 10 Graphs | [10b](../../materials/learning/10b-grids-primer.md), [11](../../materials/learning/11-graphs.md) |
| 11 Intervals | [17](../../materials/learning/17-intervals.md) |
| 12 DP | [14](../../materials/learning/14-dp-1d.md); [15](../../materials/learning/15-dp-2d.md) before cluster 12.2 |

- **Saturdays are mixed days:** do 3 re-solves picked at random from earlier clusters, without being told which cluster each is from. This trains the skill interviews test most: spotting the pattern when nobody tells you the topic.
- **After topic 5:** do an unrated [virtual contest](https://leetcode.com/contest/) every other week. The only goal is Q1.
- **Checkpoint:** solve 10 random Pass 1 problems you haven't touched in 2+ weeks, cold and timed (15 minutes for an Easy, 30 for a Medium). You need 8/10. For each miss, redo that cluster's Mediums before moving on.

## Pass 2: NeetCode 150 and new topics

~7–8 weeks. These are the [roadmap](../../roadmap.md)'s NeetCode 150 rows (▰▱▱▱/▰▰▱▱) that burnout.md doesn't have: 65 core problems, grouped by roadmap unit below, plus 12 optional Hards. Use the same topic rules (rule 8). The new lessons are [08-tries](../../materials/learning/08-tries.md), [12-union-find](../../materials/learning/12-union-find.md), [13-advanced-graphs](../../materials/learning/13-advanced-graphs.md), [16-greedy](../../materials/learning/16-greedy.md), [18-bit-manipulation](../../materials/learning/18-bit-manipulation.md) and [19-math-geometry](../../materials/learning/19-math-geometry.md).

- **01** Arrays 66, 268, 271 · **02** Two Pointers 42 · **03** Sliding Window 76, 239 · **05** Binary Search 981
- **06** Linked List 23, 138, 143, 146, 287 · **07** Trees 105, 124, 297
- **08** Tries 208, 211 · **09** Heap 295, 355 · **10** Backtracking 79, 131
- **11** Graphs 127, 130, 261, 286, 323, 417, 684 · **12** Adv. Graphs 743, 787, 1584
- **13** 1-D DP 5, 91, 139, 152, 309, 416, 518, 647 · **14** 2-D DP 72, 97, 329, 494
- **15** Greedy 45, 53, 55, 134, 678, 763, 846, 1899 · **16** Intervals 252, 253
- **17** Math 7, 43, 48, 50, 54, 73, 2013 · **18** Bit 136, 190, 191, 338, 371

**Hards:** the list includes 23, 42, 76, 124, 127, 239, 295, 297 and 329 because interviewers really do ask them. The 12 rare ones are optional extras: 4, 10, 25, 51, 84, 115, 212, 269, 312, 332, 778, 1851.

**Premium problems (252, 253, 261, 271, 286, 323):** the full statement is in the docstring at the top of each problem's `problems/` file. Copy only the docstring into a blank file.

**From the halfway point:** do a contest every week (goal: Q1 and Q2) and a mock interview every 1–2 weeks, and solve every problem out loud.

**Checkpoint:** 10 random problems from all 18 units, cold and timed. You need 8/10.

## Pass 3: Interview performance

4–6 weeks, then keep it up until you sign an offer.

Every week:

- 1 contest: Q1 and Q2 every time, and keep trying for Q3.
- 2 mock interviews, with real people where possible (classmates, a CS club, interviewing.io). An AI interviewer is fine for extra reps but doesn't replace a person watching you.
- 1 timed practice OA on CodeSignal or HackerRank, which is where most intern OAs run.
- 1 problem on paper, or in an editor with no Run button.

Every day: the re-solves that are due, plus 2 new problems from the 108 [roadmap](../../roadmap.md) rows marked ▰▰▰▱/▰▰▰▰ that weren't in Pass 1. Have them picked at random, without being told the unit.

OA tactics to practice:

- Skim every question first, and solve the easy ones before anything else.
- Hidden tests decide your score. If you're stuck, submit a brute force for partial credit, then optimize.
- Work out the target complexity from the input limits before you write code.
- Practice Design problems (146, 155, 355, 380, 706, 981). Some OAs are one long task where you build a system in stages.

Once a company schedules you, spend 1–2 weeks on the problems it has asked recently (LeetCode Premium's company tags, sorted by frequency). Ask the recruiter what each round looks like; the questions to ask are in [interview-loop](../../materials/guides/interview-loop.md).

**Skip** the system-design track, since intern interviews rarely include it. SQL (roadmap unit 19) only matters if a job posting mentions it. Behavioral isn't DSA, but most intern interview loops include a behavioral round, so give [behavioral-interviews](../../materials/guides/behavioral-interviews.md) a few hours during Pass 3.

## If an interview comes early

Apply anyway. The plan teaches first what OAs test most: arrays, strings, hashing and sliding windows. For the 1–2 weeks before the interview:

- Swap new problems for timed re-solves.
- Do the problems in [rushed40.md](rushed40.md) for any topics you haven't reached, so you've seen each pattern at least once.

## Timeline

| Stage | Length | Done by |
|---|---|---|
| Phase 0 | 1 week | week 1 |
| Pass 1 | 10–12 weeks | week 11–13 |
| Pass 2 | 7–8 weeks | week 18–21 |
| Pass 3 | 4–6 weeks | week 22–27 |

That's about 6 months at 2 hours a day, or about 4 months at 3 hours a day.
