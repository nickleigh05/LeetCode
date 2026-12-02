"""

767. Reorganize String

Medium

Given a string s, rearrange the characters of s so that any two adjacent characters are
not the same.

Return any possible rearrangement of s or return "" if not possible.

Example 1:

    Input: s = "aab"
    Output: "aba"

Example 2:

    Input: s = "aaab"
    Output: ""

Constraints:

    1 <= s.length <= 500
    s consists of lowercase English letters.

"""

import heapq
from collections import Counter

class Solution:
    def reorganizeString(self, s: str) -> str:

        count = Counter(s)
        heap = [(-count[char], char) for char in count]
        heapq.heapify(heap)

        result = []
        held = None

        while heap:
            entry = heapq.heappop(heap)
            freq = entry[0]
            char = entry[1]
            result.append(char)

            if held:
                heapq.heappush(heap, held)
                held = None

            if freq + 1 < 0:
                held = (freq + 1, char)

        if held:
            return ""

        return "".join(result)
















    