"""

4055. Count Shadow Pairs II

Hard

You are given an integer array nums of length n.

A pair of indices (i, j) is called a shadow pair if all of the following conditions are satisfied:

    0 <= i < j < n
    nums[i] < nums[j]
    There does not exist an index k such that i < k < j and nums[i] < nums[k] < nums[j].

Return the total number of shadow pairs.

Example 1:

    Input: nums = [3, 1, 4, 2, 5]

    Output: 5

    Explanation:
    (i, j)	nums[i]	nums[j]	Shadow Pair
    (0, 2)	3	4	nums[1] = 1 is not strictly between 3 and 4
    (1, 2)	1	4	No index k exists such that 1 < k < 2
    (1, 3)	1	2	nums[2] = 4 is not strictly between 1 and 2
    (2, 4)	4	5	nums[3] = 2 is not strictly between 4 and 5
    (3, 4)	2	5	No index k exists such that 3 < k < 4

    Thus, the answer is 5.

Example 2:

    Input: nums = [6, 7, 8, 9]

    Output: 3

    Explanation:
    (i, j)	nums[i]	nums[j]	Shadow Pair
    (0, 1)	6	7	No index k exists such that 0 < k < 1
    (1, 2)	7	8	No index k exists such that 1 < k < 2
    (2, 3)	8	9	No index k exists such that 2 < k < 3

    Thus, the answer is 3.

Constraints:

    3 <= n == nums.length <= 5 * 104
    1 <= nums[i] <= 109

"""

class Solution:
    def shadowPairs(self, nums: list[int]) -> int:

        n = len(nums)
        sorted_vals = sorted(set(nums))
        m = len(sorted_vals)
        rank = [bisect.bisect_left(sorted_vals, x) + 1 for x in nums]
        tree = [0] * (m + 1)


        def update(pos, delta):
            while pos <= m:
                tree[pos] += delta
                pos += pos & -pos


        def query(pos):
            total = 0
            while pos > 0:
                total += tree[pos]
                pos -= pos & -pos
            return total


        def solve(lo, hi):
            if lo >= hi:
                return 0
            mid = (lo + hi) // 2
            count = solve(lo, mid) + solve(mid + 1, hi)

            left_items = []
            seen = []
            for i in range(mid, lo - 1, -1):
                r = rank[i]
                pos = bisect.bisect_right(seen, r)
                if pos < len(seen):
                    up = seen[pos]
                else:
                    up = m
                left_items.append((r, up))
                bisect.insort(seen, r)


            right_items = []
            seen = []
            for j in range(mid + 1, hi + 1):
                r = rank[j]
                pos = bisect.bisect_left(seen, r)
                if pos > 0:
                    low = seen[pos - 1]
                else:
                    low = 0
                right_items.append((low, r))
                bisect.insort(seen, r)

            left_items.sort()
            right_items.sort()
            p = 0
            added = []
            for item in left_items:
                r_i = item[0]
                up = item[1]
                while p < len(right_items) and right_items[p][0] <= r_i:
                    update(right_items[p][1], 1)
                    added.append(right_items[p][1])
                    p += 1
                if up > r_i:
                    count += query(up) - query(r_i)

            for r_j in added:
                update(r_j, -1)
            return count


        return solve(0, n - 1)





















    