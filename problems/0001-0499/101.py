"""

101. Symmetric Tree

Easy

Given the root of a binary tree, check whether it is a mirror of itself (i.e., symmetric around its center).

Example 1:

          (1)
        _/ | \_
       /   |   \ 
    (2)    |    (2)
    /  \   |   /   \
 (3)   (4) | (4)  (3)

    Input: root = [1,2,2,3,4,4,3]
    Output: true

Example 2:

          (1)
         /   \
       (2)   (2)
         \     \
         (3)   (3)

    Input: root = [1,2,2,null,3,null,3]
    Output: false

Constraints:

    The number of nodes in the tree is in the range [1, 1000].
    -100 <= Node.val <= 100

Follow up: Could you solve it both recursively and iteratively?

"""

from typing import Optional

# Definition for a binary tree node.
# class TreeNode:
#     def __init__(self, val=0, left=None, right=None):
#         self.val = val
#         self.left = left
#         self.right = right

class Solution:
    def isSymmetric(self, root: Optional[TreeNode]) -> bool:

        if not root:
            return True
        return self.isMirror(root.left, root.right)

    def isMirror(self, a: Optional[TreeNode], b: Optional[TreeNode]) -> bool:

        if not a and not b:
            return True
        if not a or not b:
            return False
        return (a.val == b.val
                and self.isMirror(a.left, b.right)
                and self.isMirror(a.right, b.left))


































    