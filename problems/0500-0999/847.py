"""

847. Shortest Path Visiting All Nodes

Hard

You have an undirected, connected graph of n nodes labeled from 0 to n - 1. You are given an array graph where graph[i] is a list of all the nodes connected with node i by an edge.

Return the length of the shortest path that visits every node. You may start and stop at any node, you may revisit nodes multiple times, and you may reuse edges.

Example 1:

    Input: graph = [[1,2,3],[0],[0],[0]]
    Output: 4
    Explanation: One possible path is [1,0,2,0,3]

Example 2:

    Input: graph = [[1],[0,2,4],[1,3,4],[2],[1,2]]
    Output: 4
    Explanation: One possible path is [0,1,4,2,3]

Constraints:

    n == graph.length
    1 <= n <= 12
    0 <= graph[i].length < n
    graph[i] does not contain i.
    If graph[a] contains b, then graph[b] contains a.
    The input graph is always connected.

"""

from collections import deque

class Solution:
    def shortestPathLength(self, graph: List[List[int]]) -> int:

        n = len(graph)
        full_mask = (1 << n) - 1

        queue = deque()
        visited = set()

        for node in range(n):
            mask = 1 << node
            queue.append((node, mask))
            visited.add((node, mask))

        steps = 0

        while queue:
            for _ in range(len(queue)):
                state = queue.popleft()
                node = state[0]
                mask = state[1]

                if mask == full_mask:
                    return steps

                for neighbor in graph[node]:
                    next_mask = mask | (1 << neighbor)
                    next_state = (neighbor, next_mask)

                    if next_state not in visited:
                        visited.add(next_state)
                        queue.append(next_state)

            steps += 1






























            