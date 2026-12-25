# 00h. LeetCode Vocab — Words That Point to Techniques

*Problem statements reuse the same few dozen words. Learn what each word hints at, and "20 possible techniques" shrinks to 2 or 3.*

[← Prev](00g-pattern-recognition.md) · [🗺 Roadmap](../../roadmap.md) · [Next →](01-arrays-hashing.md)

---

[00g](00g-pattern-recognition.md) taught the process. This file is the dictionary: a lookup you scan while reading a problem.

**On this page:** [Chart](#the-one-page-chart) · [Order](#1--order-words) · [Shape](#2--shape-words-what-youre-returning) · [Structure](#3--structure-words-what-youre-given) · [Constraints](#4--constraint-words-rules-that-rule-things-out) · [Small words](#5--small-words-that-change-the-answer) · [False friends](#false-friends-words-that-mislead) · [Glossary](#plain-english-glossary) · [Drills](#drills)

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

A word is a **hint, not a proof**. Every entry has a tiebreaker. If none fits, you're probably looking at a [false friend](#false-friends-words-that-mislead).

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
   palindrome                            ────►   two pointers · expand from center · DP
   pair / triplet that sums to           ────►   two pointers (sorted) · hash map
   top K / kth largest / K closest       ────►   heap · quickselect
   all combinations / permutations       ────►   backtracking
   count the number of ways              ────►   DP
   min / max over choices                ────►   DP · greedy
   is it possible / can you reach        ────►   DP · greedy · BFS/DFS
   both players play optimally           ────►   DP (minimax)

 STRUCTURE
   have I seen this / count / group      ────►   hash map · hash set
   matching / nested / "next greater"    ────►   stack · monotonic stack
   stream / values arrive one by one     ────►   heap · stack · running state
   k sorted lists                        ────►   heap of k heads
   shortest path (unweighted)            ────►   BFS
   shortest path (weighted)              ────►   Dijkstra
   connect everything, lowest cost       ────►   minimum spanning tree
   connected / same group / merge sets   ────►   union-find · DFS
   prerequisite / dependency / order     ────►   topological sort
   cycle in a list                       ────►   fast & slow pointers
   cycle in a graph                      ────►   DFS (colors) · union-find
   prefix / autocomplete / dictionary    ────►   trie
   intervals / overlapping / schedule    ────►   sort, then sweep

 CONSTRAINTS
   n ≤ 12                                ────►   try every ordering, O(n!)
   n ≤ 20                                ────►   try every subset, O(2ⁿ)
   n ≤ 500                               ────►   O(n³) is fine · interval DP
   n ≤ 5,000                             ────►   O(n²) is fine · simple DP
   n ≤ 100,000                           ────►   O(n log n) or better
   n ≤ 10⁹ or more                       ────►   O(log n) · math
   "in-place" / O(1) extra space         ────►   two pointers · swap tricks · bits
   "without extra memory" (linked list)  ────►   pointer rewiring
```

---

## 1 · Order words

| Word | Points to | Tiebreaker | Try it |
|---|---|---|---|
| **sorted**, **ascending**, **non-decreasing** | [Binary search](05-binary-search.md), [two pointers](02-two-pointers.md), [greedy](16-greedy.md) | One target or a boundary → binary search. A pair or triplet → two pointers. | [704 Binary Search](../walkthroughs/704-binary-search.md), [167 Two Sum II](../walkthroughs/167-two-sum-ii-input-array-is-sorted.md) |
| **first / last position**, **insert position** | [Binary search](05-binary-search.md) | Don't stop at a match. Record it and keep searching that side. | [34 Find First and Last Position](../walkthroughs/34-find-first-and-last-position-of-element-in-sorted-array.md), [278 First Bad Version](../walkthroughs/278-first-bad-version.md) |
| **rotated sorted** | [Binary search](05-binary-search.md) | Decide which half is still sorted, then discard the other. | [33 Search in Rotated Sorted Array](../walkthroughs/33-search-in-rotated-sorted-array.md) |
| **peak**, **local maximum**, **mountain** | [Binary search](05-binary-search.md) | Compare `mid` to `mid+1`. Go uphill. No sorting needed. | [162 Find Peak Element](../walkthroughs/162-find-peak-element.md), [1095 Find in Mountain Array](../walkthroughs/1095-find-in-mountain-array.md) |
| **monotonic** (always rising or always falling) | [Binary search on the answer](05-binary-search.md), [monotonic stack](04-stack.md) | Is it a property of the *answer* (search it) or of the *input* (stack it)? | [875 Koko Eating Bananas](../walkthroughs/875-koko-eating-bananas.md), [739 Daily Temperatures](../walkthroughs/739-daily-temperatures.md) |
| **lexicographic**, **dictionary order** | [Sorting](05b-sorting.md), [greedy](16-greedy.md), [trie](08-tries.md) | Smallest or next arrangement → greedy, the leftmost position matters most. "Return them in order" → sort or trie. | [31 Next Permutation](../walkthroughs/31-next-permutation.md), [1268 Search Suggestions System](../walkthroughs/1268-search-suggestions-system.md) |
| **O(log n)** required | [Binary search](05-binary-search.md) | If the input isn't sorted, look for a hidden monotonic property. | [540 Single Element in a Sorted Array](../walkthroughs/540-single-element-in-a-sorted-array.md) |
| **minimize the maximum**, **maximize the minimum**, **smallest X such that…** | [Binary search on the answer](05-binary-search.md) | Can you write a yes/no check "does value X work?" in O(n)? If so, binary search over X. | [410 Split Array Largest Sum](../walkthroughs/410-split-array-largest-sum.md), [1011 Capacity to Ship Packages](../walkthroughs/1011-capacity-to-ship-packages-within-d-days.md) |

## 2 · Shape words (what you're returning)

| Word | Points to | Tiebreaker | Try it |
|---|---|---|---|
| **subarray**, **substring**, **contiguous** | [Sliding window](03-sliding-window.md), [prefix sums](01b-prefix-sums.md) | A condition that only gets worse as the window grows → sliding window. Negatives, or a sum of exactly `k` → prefix sums + hash map. | [3 Longest Substring Without Repeating Characters](../walkthroughs/3-longest-substring-without-repeating-characters.md), [560 Subarray Sum Equals K](../walkthroughs/560-subarray-sum-equals-k.md) |
| **longest … with at most K** | [Sliding window](03-sliding-window.md) | Grow right. Shrink left while the window breaks the rule. | [1004 Max Consecutive Ones III](../walkthroughs/1004-max-consecutive-ones-iii.md), [424 Longest Repeating Character Replacement](../walkthroughs/424-longest-repeating-character-replacement.md) |
| **shortest … with at least K**, **minimum window** | [Sliding window](03-sliding-window.md) | Shrink while the window is *still valid*, and record inside that loop. | [209 Minimum Size Subarray Sum](../walkthroughs/209-minimum-size-subarray-sum.md), [76 Minimum Window Substring](../walkthroughs/76-minimum-window-substring.md) |
| **subsequence** (can skip elements) | [DP](14-dp-1d.md), [2D DP](15-dp-2d.md) | Just *checking* if one is a subsequence of another → two pointers. *Optimizing* a subsequence → DP. | [392 Is Subsequence](../walkthroughs/392-is-subsequence.md), [300 Longest Increasing Subsequence](../walkthroughs/300-longest-increasing-subsequence.md) |
| **palindrome**, **palindromic** | [Two pointers](02-two-pointers.md), [DP](15-dp-2d.md) | Checking one → pointers move inward. Finding a substring → expand from each center. Subsequence → 2D DP. | [125 Valid Palindrome](../walkthroughs/125-valid-palindrome.md), [5 Longest Palindromic Substring](../walkthroughs/5-longest-palindromic-substring.md), [516 Longest Palindromic Subsequence](../walkthroughs/516-longest-palindromic-subsequence.md) |
| **pair**, **two numbers that add to** | [Hash map](01-arrays-hashing.md), [two pointers](02-two-pointers.md) | Unsorted and need indices → hash map. Already sorted → two pointers. | [1 Two Sum](../walkthroughs/1-two-sum.md), [167 Two Sum II](../walkthroughs/167-two-sum-ii-input-array-is-sorted.md) |
| **triplet**, **3Sum**, **4Sum** | [Sort + two pointers](02-two-pointers.md) | Fix one element, then solve the pair problem on the rest. | [15 3Sum](../walkthroughs/15-3sum.md), [18 4Sum](../walkthroughs/18-4sum.md) |
| **top K**, **kth largest/smallest**, **K closest** | [Heap](09-heap-priority-queue.md), [quickselect](../algorithms/quickselect.md) | Streaming data or small K → heap. One-shot and speed matters → quickselect. | [215 Kth Largest Element](../walkthroughs/215-kth-largest-element-in-an-array.md), [973 K Closest Points to Origin](../walkthroughs/973-k-closest-points-to-origin.md) |
| **all**, **every**, **list all** (combinations, permutations, subsets) | [Backtracking](10-backtracking.md) | The output itself is exponential, so you can't beat that. Prune early to go faster. | [78 Subsets](../walkthroughs/78-subsets.md), [46 Permutations](../walkthroughs/46-permutations.md) |
| **number of ways**, **count the ways** | [DP](14-dp-1d.md) | Draw the recursion tree. Repeated subproblems → memoize. | [70 Climbing Stairs](../walkthroughs/70-climbing-stairs.md), [62 Unique Paths](../walkthroughs/62-unique-paths.md) |
| **infinite supply**, **use any number of times** | [DP](14-dp-1d.md) (unbounded knapsack) | Each item once → 0/1 knapsack. The loop direction is what changes. | [322 Coin Change](../walkthroughs/322-coin-change.md), [518 Coin Change II](../walkthroughs/518-coin-change-ii.md) |
| **minimum number of**, **fewest** | [DP](14-dp-1d.md), [BFS](11-graphs.md), [greedy](16-greedy.md) | Moves between states → BFS. A local choice you can prove safe → greedy. Otherwise DP. | [752 Open the Lock](../walkthroughs/752-open-the-lock.md), [45 Jump Game II](../walkthroughs/45-jump-game-ii.md), [322 Coin Change](../walkthroughs/322-coin-change.md) |
| **maximum / minimum sum or value** | [DP](14-dp-1d.md), [greedy](16-greedy.md), [sliding window](03-sliding-window.md) | Best contiguous sum → Kadane. Fixed-size range → window. Choices that block other choices → DP. | [53 Maximum Subarray](../walkthroughs/53-maximum-subarray.md), [198 House Robber](../walkthroughs/198-house-robber.md) |
| **product** of a range | [Prefix products](01b-prefix-sums.md), [DP](14-dp-1d.md) | Everything except one → prefix × suffix. Best subarray → track the max *and* the min, since a negative flips them. | [238 Product of Array Except Self](../walkthroughs/238-product-of-array-except-self.md), [152 Maximum Product Subarray](../walkthroughs/152-maximum-product-subarray.md) |
| **is it possible**, **can you reach** | [DP](14-dp-1d.md), [greedy](16-greedy.md), [BFS/DFS](11-graphs.md) | Yes/no answers are often DP with booleans or a greedy "furthest reach". | [55 Jump Game](../walkthroughs/55-jump-game.md), [139 Word Break](../walkthroughs/139-word-break.md) |
| **partition**, **split into parts** | [Backtracking](10-backtracking.md), [DP](14-dp-1d.md), [binary search](05-binary-search.md) | List every split → backtracking. Two equal sums → subset-sum DP. Make the largest part small → binary search on the answer. | [131 Palindrome Partitioning](../walkthroughs/131-palindrome-partitioning.md), [416 Partition Equal Subset Sum](../walkthroughs/416-partition-equal-subset-sum.md), [410 Split Array Largest Sum](../walkthroughs/410-split-array-largest-sum.md) |
| **median** | [Two heaps](09-heap-priority-queue.md), [binary search](05-binary-search.md) | Streaming → two heaps. Two sorted arrays → binary search on the partition. | [295 Find Median from Data Stream](../walkthroughs/295-find-median-from-data-stream.md), [4 Median of Two Sorted Arrays](../walkthroughs/4-median-of-two-sorted-arrays.md) |
| **majority**, **more than n/2 times** | [Hash map](01-arrays-hashing.md), [Boyer–Moore](../algorithms/boyer-moore-voting.md) | O(n) space allowed → count. O(1) space → voting. | [169 Majority Element](../walkthroughs/169-majority-element.md) |
| **both players play optimally** | [DP](15-dp-2d.md), [minimax](../algorithms/minimax.md) | State = what's left on the table. Your best move is the one that leaves the opponent worst off. | [877 Stone Game](../walkthroughs/877-stone-game.md), [1140 Stone Game II](../walkthroughs/1140-stone-game-ii.md) |

## 3 · Structure words (what you're given)

| Word | Points to | Tiebreaker | Try it |
|---|---|---|---|
| **duplicate**, **frequency**, **anagram**, **group by** | [Hash map / set](01-arrays-hashing.md) | Need counts → map. Only "seen it?" → set. | [217 Contains Duplicate](../walkthroughs/217-contains-duplicate.md), [49 Group Anagrams](../walkthroughs/49-group-anagrams.md) |
| **valid parentheses**, **nested**, **matching**, **undo** | [Stack](04-stack.md) | Last thing opened must be first thing closed. | [20 Valid Parentheses](../walkthroughs/20-valid-parentheses.md), [394 Decode String](../walkthroughs/394-decode-string.md) |
| **evaluate an expression**, **calculator** | [Stack](04-stack.md) | Hold back what you can't compute yet. Brackets → push the current state. | [150 Evaluate Reverse Polish Notation](../walkthroughs/150-evaluate-reverse-polish-notation.md), [227 Basic Calculator II](../walkthroughs/227-basic-calculator-ii.md) |
| **next greater / smaller element**, **how many days until** | [Monotonic stack](04-stack.md) | Keep the stack in sorted order, pop when the order breaks. | [739 Daily Temperatures](../walkthroughs/739-daily-temperatures.md), [496 Next Greater Element I](../walkthroughs/496-next-greater-element-i.md) |
| **stream**, **values arrive one at a time** | [Heap](09-heap-priority-queue.md), [monotonic stack](04-stack.md) | Ask what you'd need to remember to answer again after the next value. Kth largest → heap. Compare with earlier values → stack. | [703 Kth Largest in a Stream](../walkthroughs/703-kth-largest-element-in-a-stream.md), [901 Online Stock Span](../walkthroughs/901-online-stock-span.md) |
| **k sorted lists / arrays** | [Heap](09-heap-priority-queue.md) | Keep one item per list in the heap. Pop the smallest, refill from the same list. | [23 Merge k Sorted Lists](../walkthroughs/23-merge-k-sorted-lists.md), [632 Smallest Range Covering K Lists](../walkthroughs/632-smallest-range-covering-elements-from-k-lists.md) |
| **level**, **layer by layer** | [BFS](07-trees.md) | Needs a queue. Track the queue size per level. | [102 Level Order Traversal](../walkthroughs/102-binary-tree-level-order-traversal.md) |
| **depth**, **height**, **path**, **ancestor**, **subtree**, **balanced** | [DFS / recursion](07-trees.md) | Return something up from the children, and combine at the parent. | [104 Maximum Depth](../walkthroughs/104-maximum-depth-of-binary-tree.md), [543 Diameter of Binary Tree](../walkthroughs/543-diameter-of-binary-tree.md) |
| **BST**, **in-order**, **kth smallest in tree** | [Tree traversal](07-trees.md) | In-order on a BST gives sorted order. | [98 Validate BST](../walkthroughs/98-validate-binary-search-tree.md), [230 Kth Smallest in a BST](../walkthroughs/230-kth-smallest-element-in-a-bst.md) |
| **shortest path**, **fewest moves**, **nearest** (each step costs the same) | [BFS](11-graphs.md) | Many starting points → put them all in the queue at once. | [1730 Shortest Path to Get Food](../walkthroughs/1730-shortest-path-to-get-food.md), [994 Rotting Oranges](../walkthroughs/994-rotting-oranges.md) |
| **cost**, **time**, **weight** on each edge | [Dijkstra](13-advanced-graphs.md) | Weights differ → Dijkstra. Negative weights, or a cap on the number of edges → Bellman-Ford. | [743 Network Delay Time](../walkthroughs/743-network-delay-time.md), [787 Cheapest Flights Within K Stops](../walkthroughs/787-cheapest-flights-within-k-stops.md) |
| **connect all … at minimum cost** | [Minimum spanning tree](13-advanced-graphs.md) | Reaching one target cheaply is a shortest path. Linking *everything* cheaply is an MST. | [1584 Min Cost to Connect All Points](../walkthroughs/1584-min-cost-to-connect-all-points.md) |
| **island**, **region**, **connected cells**, **flood** | [DFS / BFS on a grid](10b-grids-primer.md) | Mark visited, spread to 4 neighbors. | [200 Number of Islands](../walkthroughs/200-number-of-islands.md), [733 Flood Fill](../walkthroughs/733-flood-fill.md) |
| **connected**, **same group**, **redundant edge**, **provinces** | [Union-find](12-union-find.md), [DFS](11-graphs.md) | Edges arrive over time → union-find. Static graph → DFS is simpler. | [684 Redundant Connection](../walkthroughs/684-redundant-connection.md), [547 Number of Provinces](../walkthroughs/547-number-of-provinces.md) |
| **two groups**, **bipartite**, **no two neighbors alike** | [BFS/DFS coloring](11-graphs.md) | Color each neighbor the opposite color. A clash means it's impossible. | [785 Is Graph Bipartite?](../walkthroughs/785-is-graph-bipartite.md) |
| **prerequisite**, **dependency**, **ordering** | [Topological sort](11-graphs.md) | Can't finish → there's a cycle. Need the order → Kahn's or DFS postorder. | [207 Course Schedule](../walkthroughs/207-course-schedule.md), [210 Course Schedule II](../walkthroughs/210-course-schedule-ii.md) |
| **cycle** (linked list) | [Fast & slow pointers](06-linked-list.md) | Floyd's. Slow moves 1, fast moves 2. | [141 Linked List Cycle](../walkthroughs/141-linked-list-cycle.md) |
| **cycle** (graph) | [DFS colors](11-graphs.md), [union-find](12-union-find.md) | Directed → DFS with 3 states, or Kahn's. Undirected → union-find. | [207 Course Schedule](../walkthroughs/207-course-schedule.md), [684 Redundant Connection](../walkthroughs/684-redundant-connection.md) |
| **middle**, **nth from end** | [Fast & slow pointers](06-linked-list.md) | Middle → fast moves 2, slow moves 1. Nth from end → same speed, a gap of n. | [876 Middle of the Linked List](../walkthroughs/876-middle-of-the-linked-list.md), [19 Remove Nth Node From End](../walkthroughs/19-remove-nth-node-from-end-of-list.md) |
| **prefix**, **autocomplete**, **starts with**, **dictionary of words** | [Trie](08-tries.md) | Many words sharing prefixes → trie. Only whole-word lookups → a hash set is enough. | [208 Implement Trie](../walkthroughs/208-implement-trie-prefix-tree.md), [212 Word Search II](../walkthroughs/212-word-search-ii.md) |
| **intervals**, **overlapping**, **meetings** | [Intervals](17-intervals.md) | Merge them → sort by start. Keep as many as possible → sort by **end**. How many at once → sweep or heap. | [56 Merge Intervals](../walkthroughs/56-merge-intervals.md), [435 Non-overlapping Intervals](../walkthroughs/435-non-overlapping-intervals.md), [253 Meeting Rooms II](../walkthroughs/253-meeting-rooms-ii.md) |
| **add to every element in a range**, **passengers on and off** | [Difference array](01b-prefix-sums.md), [line sweep](../algorithms/line-sweep.md) | Record `+` at the start and `−` just past the end, then take a running sum. | [1094 Car Pooling](../walkthroughs/1094-car-pooling.md) |
| **range sum**, **many queries** | [Prefix sums](01b-prefix-sums.md) | Array never changes → prefix sums. Updates between queries → [segment tree](20-segment-trees.md). | [303 Range Sum Query – Immutable](../walkthroughs/303-range-sum-query-immutable.md), [307 Range Sum Query – Mutable](../walkthroughs/307-range-sum-query-mutable.md) |
| **grid**, **matrix** + "paths" | [2D DP](15-dp-2d.md), [BFS](10b-grids-primer.md) | Only right/down moves → DP. All 4 directions, fewest steps → BFS. | [64 Minimum Path Sum](../walkthroughs/64-minimum-path-sum.md), [1730 Shortest Path to Get Food](../walkthroughs/1730-shortest-path-to-get-food.md) |
| **circular**, **wraps around** | Walk it twice with `i % n`, or split it | Next greater → two laps. DP → solve two straight versions and take the better one. | [503 Next Greater Element II](../walkthroughs/503-next-greater-element-ii.md), [213 House Robber II](../walkthroughs/213-house-robber-ii.md) |
| **design a data structure**, **O(1) get and put** | [Hash map](01-arrays-hashing.md) + a second structure | The map finds it. The partner structure handles the part a map can't: order → linked list, random pick → array. | [146 LRU Cache](../walkthroughs/146-lru-cache.md), [380 Insert Delete GetRandom O(1)](../walkthroughs/380-insert-delete-getrandom-o1.md) |
| **after k operations**, **repeat until** | Simulation, often with a [heap](09-heap-priority-queue.md) | Always acting on the largest or smallest → heap. Otherwise do exactly what it says, watching the bounds. | [1046 Last Stone Weight](../walkthroughs/1046-last-stone-weight.md), [54 Spiral Matrix](../walkthroughs/54-spiral-matrix.md) |

## 4 · Constraint words (rules that rule things out)

| Word | Points to | Tiebreaker | Try it |
|---|---|---|---|
| **in-place**, **O(1) extra space** | [Two pointers](02-two-pointers.md), swaps | Overwrite as you read. Write pointer trails read pointer. | [27 Remove Element](../walkthroughs/27-remove-element.md), [283 Move Zeroes](../walkthroughs/283-move-zeroes.md) |
| **without modifying the array** + O(1) space | [Fast & slow pointers](06-linked-list.md), [binary search on values](05-binary-search.md) | Rules out sorting *and* hash sets, so something about the values must help. | [287 Find the Duplicate Number](../walkthroughs/287-find-the-duplicate-number.md) |
| **must run in O(n)** | [Hash map](01-arrays-hashing.md), [bucket sort](../algorithms/bucket-sort.md), [bits](18-bit-manipulation.md) | Sorting is out. Trade space for time. | [128 Longest Consecutive Sequence](../walkthroughs/128-longest-consecutive-sequence.md), [347 Top K Frequent Elements](../walkthroughs/347-top-k-frequent-elements.md) |
| **every element appears twice except one** | [XOR](18-bit-manipulation.md) | `a ^ a = 0`, so pairs cancel. | [136 Single Number](../walkthroughs/136-single-number.md) |
| **modulo 10⁹ + 7** | [DP](14-dp-1d.md), counting | The answer gets huge. It's almost always a "count the ways" problem. | [1976 Number of Ways to Arrive at Destination](../walkthroughs/1976-number-of-ways-to-arrive-at-destination.md) |
| **amortized O(1)** | Any structure with a rare expensive step | One operation may be slow as long as the total stays cheap. | [232 Implement Queue using Stacks](../walkthroughs/232-implement-queue-using-stacks.md) |
| **n ≤ 12**, **n ≤ 20** | [Backtracking](10-backtracking.md), bitmask | Exponential is intended. 12 allows every ordering, 20 allows every subset. | [526 Beautiful Arrangement](../walkthroughs/526-beautiful-arrangement.md), [698 Partition to K Equal Sum Subsets](../walkthroughs/698-partition-to-k-equal-sum-subsets.md) |
| **n ≤ 500** | O(n³), [interval DP](15-dp-2d.md) | Often a DP over every range, trying every split point. | [312 Burst Balloons](../walkthroughs/312-burst-balloons.md) |
| **n ≤ 10⁵** | O(n log n) or O(n) | O(n²) will time out. | see [00g Step 3](00g-pattern-recognition.md) |
| **values up to 10⁹**, small n | [Hash map](01-arrays-hashing.md), [binary search on the answer](05-binary-search.md) | You can't make an array indexed by value, and you can't loop over every value. | [875 Koko Eating Bananas](../walkthroughs/875-koko-eating-bananas.md), [846 Hand of Straights](../walkthroughs/846-hand-of-straights.md) |
| **sum or target is small** (≤ ~10⁴) | [DP over the sum](15-dp-2d.md) | The size of the *total* is the hint, not n. | [416 Partition Equal Subset Sum](../walkthroughs/416-partition-equal-subset-sum.md), [494 Target Sum](../walkthroughs/494-target-sum.md) |

## 5 · Small words that change the answer

These don't point to a technique. They decide whether your code passes.

| Word | What it changes | See it in |
|---|---|---|
| **strictly** increasing | Equal neighbors break the run, so it's `<` and not `<=`. | [300 Longest Increasing Subsequence](../walkthroughs/300-longest-increasing-subsequence.md) |
| **non-decreasing** | Sorted, but repeats are allowed. | [167 Two Sum II](../walkthroughs/167-two-sum-ii-input-array-is-sorted.md) |
| **at most K** | Any window inside a valid window is valid too, so a sliding window works. | [1004 Max Consecutive Ones III](../walkthroughs/1004-max-consecutive-ones-iii.md) |
| **exactly K** | A shrinking window alone fails. For counts, use `atMost(K) − atMost(K−1)`. For sums, use prefix sums + hash map. | [560 Subarray Sum Equals K](../walkthroughs/560-subarray-sum-equals-k.md) |
| **at least K** | Flips when you record: do it while the window is still valid. | [209 Minimum Size Subarray Sum](../walkthroughs/209-minimum-size-subarray-sum.md) |
| **consecutive** | Neighboring *positions* or neighboring *values*? `[100, 4, 200, 1, 3, 2]` has a run of 4 by value. | [128 Longest Consecutive Sequence](../walkthroughs/128-longest-consecutive-sequence.md) |
| **distinct** | On the *input*: no duplicates to handle. On the *output*: you must avoid repeats yourself. | [46 Permutations](../walkthroughs/46-permutations.md) vs [15 3Sum](../walkthroughs/15-3sum.md) |
| **used once** vs **unlimited** | Recurse from `i + 1` or from `i`. In a DP, the direction of the inner loop. | [40 Combination Sum II](../walkthroughs/40-combination-sum-ii.md) vs [39 Combination Sum](../walkthroughs/39-combination-sum.md) |
| **return the indices** | Sorting loses the original positions. Keep `(value, index)` pairs or use a map. | [1 Two Sum](../walkthroughs/1-two-sum.md) |
| **in any order** | Don't spend effort ordering the output. | [347 Top K Frequent Elements](../walkthroughs/347-top-k-frequent-elements.md) |
| **kth largest**, "not the kth distinct" | Duplicates count separately. In `[5, 5, 4]` the 2nd largest is 5. | [215 Kth Largest Element](../walkthroughs/215-kth-largest-element-in-an-array.md) |
| **exactly one solution** | No tie-breaks and no "not found" case. | [1 Two Sum](../walkthroughs/1-two-sum.md) |
| **return 0 / −1 if none** | Start your best value at infinity and check it before returning. | [209 Minimum Size Subarray Sum](../walkthroughs/209-minimum-size-subarray-sum.md), [322 Coin Change](../walkthroughs/322-coin-change.md) |
| **non-empty**, "at least one number" | Don't start the best at 0. All-negative input needs a negative answer. | [53 Maximum Subarray](../walkthroughs/53-maximum-subarray.md) |
| **truncate toward zero** | Python's `//` rounds down, so `-7 // 2` is `-4`. Use `int(a / b)`. | [150 Evaluate Reverse Polish Notation](../walkthroughs/150-evaluate-reverse-polish-notation.md) |
| **edges** vs **nodes** | A path through 3 nodes has 2 edges. Check which one "length" means. | [543 Diameter of Binary Tree](../walkthroughs/543-diameter-of-binary-tree.md) vs [104 Maximum Depth](../walkthroughs/104-maximum-depth-of-binary-tree.md) |

---

## False friends (words that mislead)

| The word | The trap | Example |
|---|---|---|
| **sorted** | Might be sorted in a way that's no use, or rotated. Read the exact sentence. | [33 Search in Rotated Sorted Array](../walkthroughs/33-search-in-rotated-sorted-array.md) |
| **subarray** + negative numbers | Sliding window breaks, because growing the window can lower the sum. Use prefix sums + map. | [560 Subarray Sum Equals K](../walkthroughs/560-subarray-sum-equals-k.md) |
| **subsequence** | Not contiguous. A sliding window won't work. | [1143 Longest Common Subsequence](../walkthroughs/1143-longest-common-subsequence.md) |
| **permutation** *in a string* | You're not generating anything. Compare letter counts in a fixed-size window. | [567 Permutation in String](../walkthroughs/567-permutation-in-string.md) |
| **maximum** / **minimum** | Could be greedy, DP, heap or binary search. Check if a local choice is always safe. | [322 Coin Change](../walkthroughs/322-coin-change.md) |
| **shortest path** | Unweighted → BFS. Weighted → Dijkstra. Negative weights → Bellman-Ford. | [743 Network Delay Time](../walkthroughs/743-network-delay-time.md) |
| **shortest** subarray | Not a graph problem. "Shortest path" is BFS; "shortest subarray" is a window. | [209 Minimum Size Subarray Sum](../walkthroughs/209-minimum-size-subarray-sum.md) |
| **count** (the number of ways) | DP, not backtracking. Backtracking lists them all. DP just counts. | [518 Coin Change II](../walkthroughs/518-coin-change-ii.md) |
| **all** / **every** | "List all" → exponential output, so exponential runtime is expected. "Visit all" or "connect all" is a graph problem. | [78 Subsets](../walkthroughs/78-subsets.md) vs [841 Keys and Rooms](../walkthroughs/841-keys-and-rooms.md) |
| **schedule** | Dependencies → topological sort. Time ranges → intervals. Cooldowns → heap. | [207 Course Schedule](../walkthroughs/207-course-schedule.md), [253 Meeting Rooms II](../walkthroughs/253-meeting-rooms-ii.md), [621 Task Scheduler](../walkthroughs/621-task-scheduler.md) |
| **path** in a binary tree | It may bend at any node and never touch the root. | [124 Binary Tree Maximum Path Sum](../walkthroughs/124-binary-tree-maximum-path-sum.md) |
| **tree** given as an edge list | There's no root and no `.left`. Build an adjacency list and treat it as a graph. | [310 Minimum Height Trees](../walkthroughs/310-minimum-height-trees.md) |

---

## Plain-English glossary

Words that appear in statements without explanation. For terms used in lessons and editorials, see the [guide glossary](../guides/glossary.md).

**Arrays and strings**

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
| **prefix / suffix** | A slice that starts at the beginning / runs to the end. |
| **palindrome** | Reads the same forwards and backwards. |
| **anagram** | Same letters, different order. |
| **adjacent** | Next to each other. In a grid, usually up, down, left and right only. |
| **distinct** | All different. No repeats. |
| **inclusive / exclusive** | Whether the endpoint is counted. `[1, 5]` includes 5. `[1, 5)` doesn't. |
| **0-indexed / 1-indexed** | Whether the first position is called 0 or 1. |

**Trees and graphs**

| Term | Means |
|---|---|
| **root / leaf** | The top node / a node with no children. |
| **depth / height** | Distance down from the root / distance down to the deepest leaf. |
| **balanced** | At every node, the left and right heights differ by at most 1. |
| **complete** (binary tree) | Every level full except maybe the last, which fills from the left. |
| **directed / undirected** | Edges go one way / both ways. |
| **weighted** | Each edge has a cost. |
| **degree** | Number of edges touching a node. In a directed graph, **in-degree** counts arrows in and **out-degree** counts arrows out. |
| **connected component** | A group of nodes that can all reach each other, cut off from the rest. |
| **DAG** | Directed acyclic graph: arrows, no cycles. Topological sort works on these. |
| **bipartite** | Nodes can be split into two groups where every edge crosses between groups. |
| **spanning tree** | Edges that connect every node with no cycles. |
| **sentinel / dummy node** | A fake head node that removes edge cases in linked-list code. |

**Numbers and cost**

| Term | Means |
|---|---|
| **amortized** | Average cost per operation across a whole sequence. |
| **modulo** | Remainder after division. `17 % 5` is 2. |
| **parity** | Whether a number is even or odd. |
| **set bit** | A 1 in the binary form. 6 is `110`, so it has two. |
| **32-bit integer** | Holds −2³¹ to 2³¹ − 1. Python won't overflow, so you check the range yourself. |

---

## Using it in practice

1. Read the statement and **underline** every word from the tables above.
2. Write down the shortlist each word gives you.
3. Where shortlists **overlap**, start there.
4. Use the tiebreaker to pick one.
5. Check against [00g Step 3](00g-pattern-recognition.md) (does the complexity fit the constraints?) before coding.

If a problem uses words you can't place, that's a new entry. Add it to this file.

## Drills

Name the words that matter, the shortlist, and your pick. No coding. Then open the answer.

**1.** Given an array of positive integers and a target, return the length of the shortest subarray whose sum is at least the target, or 0 if there isn't one.

<details>
<summary><strong>Answer</strong></summary>

- **Words:** *subarray*, *shortest*, *at least*, *positive*.
- **Shortlist:** sliding window, prefix sums.
- **Pick:** sliding window. Every value is positive, so growing the window only raises the sum. Shrink while it's still valid and record inside that loop. → [209 Minimum Size Subarray Sum](../walkthroughs/209-minimum-size-subarray-sum.md)
</details>

**2.** Given an array of integers, some negative, count the subarrays whose sum is exactly `k`.

<details>
<summary><strong>Answer</strong></summary>

- **Words:** *subarray*, *exactly*, *negative*.
- **Shortlist:** sliding window, prefix sums.
- **Pick:** prefix sums + hash map. One word, *negative*, is the whole difference from drill 1. → [560 Subarray Sum Equals K](../walkthroughs/560-subarray-sum-equals-k.md)
</details>

**3.** Packages must be shipped in the given order within `D` days. Find the smallest ship capacity that makes this possible.

<details>
<summary><strong>Answer</strong></summary>

- **Words:** *smallest X that makes this possible*.
- **Shortlist:** binary search on the answer, DP.
- **Pick:** binary search on the answer. If a capacity works, every bigger one works too, and checking one capacity takes O(n). → [1011 Capacity to Ship Packages](../walkthroughs/1011-capacity-to-ship-packages-within-d-days.md)
</details>

**4.** Stock prices arrive one per day. For each new price, return how many days in a row, ending today, the price was at or below today's.

<details>
<summary><strong>Answer</strong></summary>

- **Words:** *arrive one per day*, *in a row, ending today*.
- **Shortlist:** heap, monotonic stack.
- **Pick:** monotonic stack. You're comparing with earlier values, and any earlier price at or below today's never matters again. → [901 Online Stock Span](../walkthroughs/901-online-stock-span.md)
</details>

**5.** Given at most 16 numbers and an integer `k`, decide whether they can be split into `k` groups with equal sums.

<details>
<summary><strong>Answer</strong></summary>

- **Words:** *at most 16*, *split into groups*, *decide whether*.
- **Shortlist:** backtracking, DP, greedy.
- **Pick:** backtracking or a bitmask. The tiny limit says exponential is intended. → [698 Partition to K Equal Sum Subsets](../walkthroughs/698-partition-to-k-equal-sum-subsets.md)
</details>

**6.** Given a grid of 0s and 1s, return the distance from every cell to its nearest 0.

<details>
<summary><strong>Answer</strong></summary>

- **Words:** *grid*, *distance*, *nearest*.
- **Shortlist:** BFS, DP.
- **Pick:** BFS from every 0 at once. Starting from each 1 separately repeats almost all the work. → [542 01 Matrix](../walkthroughs/542-01-matrix.md)
</details>

**7.** Given a string, return the length of its longest palindromic subsequence.

<details>
<summary><strong>Answer</strong></summary>

- **Words:** *palindromic*, *subsequence*, *longest*.
- **Shortlist:** expand from center, 2D DP.
- **Pick:** 2D DP. *Subsequence* means you can skip letters, so expanding from a center doesn't work. → [516 Longest Palindromic Subsequence](../walkthroughs/516-longest-palindromic-subsequence.md)
</details>

**8.** Given a list of intervals, return the fewest you must remove so that none overlap.

<details>
<summary><strong>Answer</strong></summary>

- **Words:** *intervals*, *overlap*, *fewest*.
- **Shortlist:** intervals, greedy, DP.
- **Pick:** greedy, sorted by **end**. The interval that finishes first leaves the most room for the others. → [435 Non-overlapping Intervals](../walkthroughs/435-non-overlapping-intervals.md)
</details>

**9.** Given strings `s` and `p`, return every index in `s` where a permutation of `p` starts.

<details>
<summary><strong>Answer</strong></summary>

- **Words:** *permutation* (a false friend here), *every index*.
- **Shortlist:** backtracking, sliding window.
- **Pick:** a window of fixed size `len(p)` that compares letter counts. → [438 Find All Anagrams in a String](../walkthroughs/438-find-all-anagrams-in-a-string.md)
</details>

**10.** Given points on a plane, return the minimum cost to connect them all, where linking two points costs the distance between them.

<details>
<summary><strong>Answer</strong></summary>

- **Words:** *minimum cost*, *connect them all*.
- **Shortlist:** Dijkstra, minimum spanning tree.
- **Pick:** minimum spanning tree. There's no start and no destination, only everything joined up. → [1584 Min Cost to Connect All Points](../walkthroughs/1584-min-cost-to-connect-all-points.md)
</details>

**11.** Each account lists a name and some emails. Two accounts that share an email belong to the same person. Merge them.

<details>
<summary><strong>Answer</strong></summary>

- **Words:** *belong to the same*, *merge*.
- **Shortlist:** union-find, DFS, hash map.
- **Pick:** union-find, with a hash map from email to account. DFS over a graph of emails works too. → [721 Accounts Merge](../walkthroughs/721-accounts-merge.md)
</details>

**12.** Given `n` tasks and a list of pairs `[a, b]` meaning `b` must finish before `a` starts, return any valid order, or an empty list if there isn't one.

<details>
<summary><strong>Answer</strong></summary>

- **Words:** *must finish before*, *order*, *any valid*.
- **Shortlist:** topological sort.
- **Pick:** topological sort. No valid order means the graph has a cycle. → [210 Course Schedule II](../walkthroughs/210-course-schedule-ii.md)
</details>

## Check Yourself

- [ ] I can say what "subarray", "subsequence" and "subset" each allow, without looking.
- [ ] I can explain why "at most K", "at least K" and "exactly K" need different window code.
- [ ] Given n ≤ 20, n ≤ 5,000 and n ≤ 10⁵, I can name the time complexity each one allows.
- [ ] I can name three false friends and the technique each one really wants.
- [ ] I got at least 9 of the 12 drills right on the first try.

---

**Up next:** [Arrays & Hashing](01-arrays-hashing.md) — the first pattern in depth.

[← Prev](00g-pattern-recognition.md) · [🗺 Roadmap](../../roadmap.md) · [Next →](01-arrays-hashing.md)
