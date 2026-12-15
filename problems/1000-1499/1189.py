"""

1189. Maximum Number of Balloons

Easy

Given a string text, you want to use the characters of text to form as many instances of the word "balloon" as possible.

You can use each character in text at most once. Return the maximum number of instances that can be formed.

Example 1:

    Input:text = "nlaebolko"
    Output: 1

Example 2:

    Input:text = "loonbalxballpoon"
    Output: 2

Example 3:

    Input:text = "leetcode"
    Output: 0

Constraints:

    1 <= text.length <= 104
    text consists of lower case English letters only.

Note: This question is the same as 2287: Rearrange Characters to Make Target String.

"""

class Solution:
    def maxNumberOfBalloons(self, text: str) -> int:
        
        hashmap = {}
        ballon = ['b', 'a', 'l','o','n']
        result = len(text)

        for char in text:
            hashmap[char] = hashmap.get(char, 0) + 1

        for char in ballon:
            if char == 'l' or char == 'o':
                count = hashmap.get(char, 0) // 2
            else:
                count = hashmap.get(char, 0)

            result = min(result, count)

        return result 





















    