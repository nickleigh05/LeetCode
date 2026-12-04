"""

632. Smallest Range Covering Elements from K Lists

Hard

You have k lists of sorted integers in non-decreasing order. Find the smallest range that includes at least one number from each of the k lists.

We define the range [a, b] is smaller than range [c, d] if b - a < d - c or a < c if b - a == d - c.

Example 1:

    Input: nums = [[4,10,15,24,26],[0,9,12,20],[5,18,22,30]]
    Output: [20,24]
    Explanation:
    List 1: [4, 10, 15, 24,26], 24 is in range [20,24].
    List 2: [0, 9, 12, 20], 20 is in range [20,24].
    List 3: [5, 18, 22, 30], 22 is in range [20,24].

Example 2:

    Input: nums = [[1,2,3],[1,2,3],[1,2,3]]
    Output: [1,1]

Constraints:

    nums.length == k
    1 <= k <= 3500

    1 <= nums[i].length <= 50
    -10^5 <= nums[i][j] <= 10^5

    nums[i] is sorted in non-decreasing order.

"""

import heapq

class Solution:
    def smallestRange(self, nums: list[list[int]]) -> list[int]:

        heap = []
        current_max = float('-inf')
        for i, lst in enumerate(nums):
            heapq.heappush(heap, (lst[0], i, 0))
            current_max = max(current_max, lst[0])

        best = [heap[0][0], current_max]

        while True:
            val, i, j = heapq.heappop(heap)
            if current_max - val < best[1] - best[0]:
                best = [val, current_max]

            if j + 1 == len(nums[i]):
                return best

            nxt = nums[i][j + 1]
            heapq.heappush(heap, (nxt, i, j + 1))
            current_max = max(current_max, nxt)



















    