"""

815. Bus Routes

Hard

You are given an array routes representing bus routes where routes[i] is a bus route that the i^th bus repeats forever.

    For example, if routes[0] = [1, 5, 7], this means that the 0^th bus travels in the sequence 1 -> 5 -> 7 -> 1 -> 5 -> 7 -> 1 -> ... forever.

You will start at the bus stop source (You are not on any bus initially), and you want to go to the bus stop target. You can travel between bus stops by buses only.

Return the least number of buses you must take to travel from source to target. Return -1 if it is not possible.

Example 1:

    Input: routes = [[1,2,7],[3,6,7]], source = 1, target = 6
    Output: 2
    Explanation: The best strategy is take the first bus to the bus stop 7, then take the second bus to the bus stop 6.

Example 2:

    Input: routes = [[7,12],[4,5,15],[6],[15,19],[9,12,13]], source = 15, target = 12
    Output: -1

Constraints:

    1 <= routes.length <= 500.
    1 <= routes[i].length <= 10^5

    All the values of routes[i] are unique.
    sum(routes[i].length) <= 10^5

    0 <= routes[i][j] < 10^6
    0 <= source, target < 10^6

"""

from collections import defaultdict, deque

class Solution:
    def numBusesToDestination(self, routes: list[list[int]], source: int, target: int) -> int:

        if source == target:
            return 0

        stop_to_buses = defaultdict(list)
        for bus, route in enumerate(routes):
            for stop in route:
                stop_to_buses[stop].append(bus)

        queue = deque()
        bus_seen = set()
        for bus in stop_to_buses[source]:
            bus_seen.add(bus)
            queue.append((bus, 1))
        stop_seen = {source}

        while queue:
            bus, rides = queue.popleft()
            for stop in routes[bus]:
                if stop == target:
                    return rides
                if stop in stop_seen:
                    continue
                stop_seen.add(stop)
                for nxt in stop_to_buses[stop]:
                    if nxt not in bus_seen:
                        bus_seen.add(nxt)
                        queue.append((nxt, rides + 1))

        return -1



























    