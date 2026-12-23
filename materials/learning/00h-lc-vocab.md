# 00h. LeetCode Vocab — Words That Point to Techniques

*Problem statements reuse the same few dozen words. Learn what each word hints at, and "20 possible techniques" shrinks to 2 or 3.*

[← Prev](00g-pattern-recognition.md) · [🗺 Roadmap](../../roadmap.md) · [Next →](01-arrays-hashing.md)

---

[00g](00g-pattern-recognition.md) taught the process. This file is the dictionary: a lookup you scan while reading a problem.

## How to read an entry

```
 ┌─ word you see in the problem
 │                    ┌─ the 2-3 techniques it points to
 │                    │                      ┌─ how to pick between them
 ▼                    ▼                      ▼
 "sorted"   →   binary search · two pointers · greedy   |   one target? binary search. pair? two pointers.
                                                              ▲
                                                              └─ the tiebreaker is the real lesson
```

A word is a **hint, not a proof**. Every entry has a tiebreaker. If none fits, you're probably looking at a trap (see the end).

---

## The one-page chart

Scan this when you just want the shape. The tables below have the detail.

```
 WHAT THE PROBLEM SAYS                           WHAT IT USUALLY WANTS
 ─────────────────────────────────────────────────────────────────────────────

 ORDER
   sorted / ascending / non-decreasing   ────►   binary search · two pointers
   rotated sorted                        ────►   binary search (modified)
   "O(log n)" required                   ────►   binary search
   "minimize the maximum" / "smallest    ────►   binary search ON THE ANSWER
    X such that it works"

 SHAPE OF THE ANSWER
   contiguous subarray / substring       ────►   sliding window · prefix sums
   subsequence                           ────►   DP · two pointers (if just checking)
   pair / triplet that sums to           ────►   two pointers (sorted) · hash map
   top K / kth largest / K closest       ────►   heap · quickselect
   all combinations / permutations       ────►   backtracking
   count the number of ways              ────►   DP
   min / max over choices                ────►   DP · greedy
   is it possible / can you reach        ────►   DP · greedy · BFS/DFS

 STRUCTURE
   have I seen this / count / group      ────►   hash map · hash set
   matching / nested / "next greater"    ────►   stack · monotonic stack
   shortest path (unweighted)            ────►   BFS
   shortest path (weighted)              ────►   Dijkstra
   connected / same group / merge sets   ────►   union-find · DFS
   prerequisite / dependency / order     ────►   topological sort
   cycle in a list                       ────►   fast & slow pointers
   cycle in a graph                      ────►   DFS (colors) · union-find
   prefix / autocomplete / dictionary    ────►   trie
   intervals / overlapping / schedule    ────►   sort by start, then sweep

 CONSTRAINTS
   n ≤ 20                                ────►   backtracking · bitmask
   n ≤ 5,000                             ────►   O(n²) is fine · simple DP
   n ≤ 100,000                           ────►   O(n log n) or better
   "in-place" / O(1) extra space         ────►   two pointers · swap tricks · bits
   "without extra memory" (linked list)  ────►   pointer rewiring
```

---

## 1 · Order words

| Word | Points to | Tiebreaker | Try it |
|---|---|---|---|
| **sorted**, **ascending**, **non-decreasing** | [Binary search](05-binary-search.md), [two pointers](02-two-pointers.md), [greedy](16-greedy.md) | One target or a boundary → binary search. A pair or triplet → two pointers. | 704 Binary Search, 167 Two Sum II |
| **rotated sorted** | [Binary search](05-binary-search.md) | Decide which half is still sorted, then discard the other. | 33 Search in Rotated Sorted Array |
| **peak**, **local maximum** | [Binary search](05-binary-search.md) | Compare `mid` to `mid+1`. Go uphill. No sorting needed. | 162 Find Peak Element |
| **monotonic** (always rising or always falling) | [Binary search on answer](05-binary-search.md), [monotonic stack](04-stack.md) | Is it a property of the *answer* (search it) or of the *input* (stack it)? | 875 Koko Eating Bananas, 739 Daily Temperatures |
| **lexicographic**, **dictionary order** | [Sorting](05b-sorting.md), [greedy](16-greedy.md), [backtracking](10-backtracking.md) | Build the answer character by character, always picking the smallest choice that still works. | 767 Reorganize String |
| **O(log n)** required | [Binary search](05-binary-search.md) | If the input isn't sorted, look for a hidden monotonic property. | 540 Single Element in a Sorted Array |
| **minimize the maximum**, **maximize the minimum**, **smallest X such that…** | [Binary search on the answer](05-binary-search.md) | Can you write a yes/no check "does value X work?" in O(n)? If so, binary search over X. | 410 Split Array Largest Sum, 1011 Capacity to Ship Packages |

## 2 · Shape words (what you're returning)

| Word | Points to | Tiebreaker | Try it |
|---|---|---|---|
| **subarray**, **substring**, **contiguous** | [Sliding window](03-sliding-window.md), [prefix sums](01b-prefix-sums.md) | All values positive (or it's a window with a condition) → sliding window. Negatives, or exact sum `k` → prefix sums + hash map. | 3 Longest Substring…, 560 Subarray Sum Equals K |
| **subsequence** (can skip elements) | [DP](14-dp-1d.md), [2D DP](15-dp-2d.md) | Just *checking* if one is a subsequence of another → two pointers. *Optimizing* a subsequence → DP. | 392 Is Subsequence, 300 Longest Increasing Subsequence |
| **pair**, **two numbers that add to** | [Hash map](01-arrays-hashing.md), [two pointers](02-two-pointers.md) | Unsorted and need indices → hash map. Sorted, or indices don't matter → two pointers. | 1 Two Sum, 167 Two Sum II |
| **triplet**, **3Sum**, **4Sum** | [Sort + two pointers](02-two-pointers.md) | Fix one element, then solve the pair problem on the rest. | 15 3Sum, 18 4Sum |
| **top K**, **kth largest/smallest**, **K closest** | [Heap](09-heap-priority-queue.md), quickselect | Streaming data or small K → heap. One-shot and speed matters → quickselect. | 215 Kth Largest Element, 973 K Closest Points |
| **all**, **every**, **list all** (combinations, permutations, subsets) | [Backtracking](10-backtracking.md) | The output itself is exponential, so you can't beat that. Prune early to go faster. | 78 Subsets, 46 Permutations |
| **number of ways**, **count the ways** | [DP](14-dp-1d.md) | Draw the recursion tree. Repeated subproblems → memoize. | 70 Climbing Stairs, 62 Unique Paths |
| **minimum number of**, **fewest** | [DP](14-dp-1d.md), [BFS](11-graphs.md), [greedy](16-greedy.md) | Steps on a graph → BFS. Local choice is provably safe → greedy. Otherwise DP. | 322 Coin Change, 45 Jump Game II |
| **maximum / minimum value** | [DP](14-dp-1d.md), [greedy](16-greedy.md), [sliding window](03-sliding-window.md) | Over a contiguous range → window. Over choices with dependencies → DP. | 53 Maximum Subarray, 198 House Robber |
| **is it possible**, **can you reach**, **can you partition** | [DP](14-dp-1d.md), [greedy](16-greedy.md), [BFS/DFS](11-graphs.md) | Yes/no answers are often DP with booleans or a greedy "furthest reach". | 55 Jump Game, 416 Partition Equal Subset Sum |
| **median** | [Two heaps](09-heap-priority-queue.md), [binary search](05-binary-search.md) | Streaming → two heaps. Two sorted arrays → binary search on the partition. | 295 Find Median from Data Stream, 4 Median of Two Sorted Arrays |
| **longest** / **shortest** … **with at most / exactly K** | [Sliding window](03-sliding-window.md) | "At most K" is easy. "Exactly K" = `atMost(K) − atMost(K−1)`. | 1004 Max Consecutive Ones III |

## 3 · Structure words (what you're given)

| Word | Points to | Tiebreaker | Try it |
|---|---|---|---|
| **duplicate**, **frequency**, **anagram**, **group by** | [Hash map / set](01-arrays-hashing.md) | Need counts → map. Only "seen it?" → set. | 217 Contains Duplicate, 49 Group Anagrams |
| **valid parentheses**, **nested**, **matching**, **undo** | [Stack](04-stack.md) | Last thing opened must be first thing closed. | 20 Valid Parentheses, 394 Decode String |
| **next greater / smaller element**, **how many days until** | [Monotonic stack](04-stack.md) | Keep the stack in sorted order, pop when the order breaks. | 739 Daily Temperatures, 496 Next Greater Element I |
| **level**, **depth**, **layer by layer** | [BFS](07-trees.md) | Needs a queue. Track the queue size per level. | 102 Level Order Traversal |
| **path**, **ancestor**, **subtree**, **height**, **balanced** | [DFS / recursion](07-trees.md) | Return something up from the children, and combine at the parent. | 104 Maximum Depth, 543 Diameter of Binary Tree |
| **BST**, **in-order**, **kth smallest in tree** | [Tree traversal](07-trees.md) | In-order on a BST gives sorted order. | 98 Validate BST, 230 Kth Smallest in BST |
| **shortest path** (unweighted / grid) | [BFS](11-graphs.md) | Every edge costs the same → BFS. Edges have weights → Dijkstra. | 994 Rotting Oranges, 743 Network Delay Time |
| **island**, **region**, **connected cells**, **flood** | [DFS / BFS on a grid](10b-grids-primer.md) | Mark visited, spread to 4 neighbors. | 200 Number of Islands, 733 Flood Fill |
| **connected**, **same group**, **redundant edge**, **provinces** | [Union-find](12-union-find.md), [DFS](11-graphs.md) | Edges arrive over time → union-find. Static graph → DFS is simpler. | 684 Redundant Connection, 547 Number of Provinces |
| **prerequisite**, **dependency**, **ordering**, **schedule courses** | [Topological sort](11-graphs.md) | Can't finish → there's a cycle. Need the order → Kahn's or DFS postorder. | 207 Course Schedule, 210 Course Schedule II |
| **cycle** (linked list) | [Fast & slow pointers](06-linked-list.md) | Floyd's. Slow moves 1, fast moves 2. | 141 Linked List Cycle |
| **cycle** (graph) | [DFS colors](11-graphs.md), [union-find](12-union-find.md) | Directed → DFS with 3 states. Undirected → union-find. | 207 Course Schedule |
| **middle**, **nth from end** | [Fast & slow pointers](06-linked-list.md) | When fast hits the end, slow is in the middle. | 876 Middle of the Linked List |
| **prefix**, **autocomplete**, **starts with**, **dictionary of words** | [Trie](08-tries.md) | Many words sharing prefixes → trie. | 208 Implement Trie |
| **intervals**, **overlapping**, **meetings**, **schedule** | [Intervals](17-intervals.md) | Sort by start. Then merge, or sweep with a heap for "how many at once." | 56 Merge Intervals, 253 Meeting Rooms II |
| **grid**, **matrix** + "paths" | [2D DP](15-dp-2d.md), [BFS](10b-grids-primer.md) | Counting or min-cost paths with only right/down → DP. Shortest steps with all 4 directions → BFS. | 62 Unique Paths, 200 Number of Islands |
| **range sum**, **many queries on a fixed array** | [Prefix sums](01b-prefix-sums.md) | Immutable → prefix sums. Updates between queries → [segment tree](20-segment-trees.md). | 303 Range Sum Query – Immutable |
| **LRU**, **cache**, **O(1) get and put**, **design a data structure** | [Hash map + linked list](06-linked-list.md) | Hash map for lookup, list for ordering. | 146 LRU Cache, 380 Insert Delete GetRandom O(1) |

## 4 · Constraint words (rules that rule things out)

| Word | Points to | Tiebreaker | Try it |
|---|---|---|---|
| **in-place**, **O(1) extra space** | [Two pointers](02-two-pointers.md), swaps | Overwrite as you read. Write pointer trails read pointer. | 27 Remove Element, 283 Move Zeroes |
| **without sorting**, **O(n) time** | [Hash map](01-arrays-hashing.md), [prefix sums](01b-prefix-sums.md), [bits](18-bit-manipulation.md) | Trade space for time, or use math/XOR tricks. | 128 Longest Consecutive Sequence |
| **exactly one appears once** / **find the single** | [XOR / bit tricks](18-bit-manipulation.md) | `a ^ a = 0`, so pairs cancel. | 136 Single Number |
| **modulo 10⁹ + 7** | [DP](14-dp-1d.md), counting | The answer gets huge. It's almost always a "count the ways" problem. | 1976 Number of Ways to Arrive at Destination |
| **amortized** | any | Cost averaged over many operations. One op may be slow, the total is fast. | 155 Min Stack |
| **n ≤ 20** | [Backtracking](10-backtracking.md), bitmask | Exponential is intended. | 78 Subsets |
| **n ≤ 10⁵** | O(n log n) or O(n) | O(n²) will time out. | see [00g Step 3](00g-pattern-recognition.md) |

---

## Plain-English glossary

Words that appear in statements without explanation.

| Term | Means |
|---|---|
| **in-place** | Modify the input itself. No new array of the same size. |
| **stable** (sort) | Equal elements keep their original relative order. |
| **monotonic** | Only ever goes up, or only ever goes down. Never both. |
| **lexicographic** | Dictionary order. `"apple" < "banana"`, `"ab" < "abc"`. |
| **permutation** | Same items, different **order**. `[1,2,3]` and `[3,2,1]` are different permutations. |
| **combination** | Same items, **order doesn't matter**. `[1,2]` and `[2,1]` are the same combination. |
| **subset** | Any selection of items, including empty and full. |
| **subarray / substring** | Contiguous slice. |
| **subsequence** | Same order, but may skip items. Not necessarily contiguous. |
| **palindrome** | Reads the same forwards and backwards. |
| **anagram** | Same letters, different order. |
| **adjacent** | Next to each other. |
| **distinct** | All different. No repeats. |
| **inclusive / exclusive** | Whether the endpoint is counted. `[1, 5]` includes 5. `[1, 5)` doesn't. |
| **degree** (graph) | Number of edges touching a node. |
| **DAG** | Directed acyclic graph: arrows, no cycles. Topological sort works on these. |
| **bipartite** | Nodes can be split into two groups where every edge crosses between groups. |
| **spanning tree** | Edges that connect every node with no cycles. |
| **amortized** | Average cost per operation across a whole sequence. |
| **sentinel / dummy node** | A fake head node that removes edge cases in linked-list code. |

---

## False friends (words that mislead)

```
 ┌───────────────────────────────┬───────────────────────────────────────────────┐
 │ THE WORD                      │ THE TRAP                                      │
 ├───────────────────────────────┼───────────────────────────────────────────────┤
 │ "sorted"                      │ Might be sorted in a way that's no use, or    │
 │                               │ rotated. Read the exact sentence.             │
 ├───────────────────────────────┼───────────────────────────────────────────────┤
 │ "subarray" + negative numbers │ Sliding window breaks. Use prefix sums + map. │
 ├───────────────────────────────┼───────────────────────────────────────────────┤
 │ "subsequence"                 │ Not contiguous. A sliding window won't work.  │
 ├───────────────────────────────┼───────────────────────────────────────────────┤
 │ "maximum" / "minimum"         │ Could be greedy, DP, heap or binary search.   │
 │                               │ Check if a local choice is always safe.       │
 ├───────────────────────────────┼───────────────────────────────────────────────┤
 │ "shortest path"               │ Unweighted → BFS. Weighted → Dijkstra.        │
 │                               │ Negative weights → Bellman-Ford.              │
 ├───────────────────────────────┼───────────────────────────────────────────────┤
 │ "count" (the number of ways)  │ DP, not backtracking. Backtracking lists      │
 │                               │ them all. DP just counts.                     │
 ├───────────────────────────────┼───────────────────────────────────────────────┤
 │ "all" / "every"               │ If the output is exponential, so is your      │
 │                               │ runtime. That's expected.                     │
 └───────────────────────────────┴───────────────────────────────────────────────┘
```

---

## Using it in practice

1. Read the statement and **underline** every word from the tables above.
2. Write down the shortlist each word gives you.
3. Where shortlists **overlap**, start there.
4. Use the tiebreaker to pick one.
5. Check against [00g Step 3](00g-pattern-recognition.md) (does the complexity fit the constraints?) before coding.

If a problem uses words you can't place, that's a new entry. Add it to this file.

---

**Up next:** [Arrays & Hashing](01-arrays-hashing.md) — the first pattern in depth.

[← Prev](00g-pattern-recognition.md) · [🗺 Roadmap](../../roadmap.md) · [Next →](01-arrays-hashing.md)
