"""

414. Third Maximum Number

Easy

You are given an integer array nums.
Return the third distinct maximum number in this array. If the third maximum does not exist, return the maximum number.

Example 1:

    Input:nums = [3, 2, 1]
    Output: 1
    Explanation:
    The first distinct maximum is 3.
    The second distinct maximum is 2.
    The third distinct maximum is 1.

Example 2:

    Input:nums = [1, 2]
    Output: 2
    Explanation:
    The first distinct maximum is 2.
    The second distinct maximum is 1.
    The third distinct maximum does not exist, so the maximum (2) is returned instead.

Example 3:

    Input:nums = [2, 2, 3, 1]
    Output: 1
    Explanation:
    The first distinct maximum is 3.
    The second distinct maximum is 2 (both 2's are counted together since they have the same value).
    The third distinct maximum is 1.

Constraints:

    1 <= nums.length <= 104
    -231 <= nums[i] <= 231 - 1

Follow up: Can you find an O(n) solution?
 
"""

class Solution:
    def thirdMax(self, nums: list[int]) -> int:

        first = None
        second = None
        third = None

        for n in nums:
            if n in (first, second, third):
                continue

            if first is None or n > first:
                third = second
                second = first
                first = n
            elif second is None or n > second:
                third = second
                second = n
            elif third is None or n > third:
                third = n

        return third if third is not None else first












        