"""

588. Design In-Memory File System

Hard

Design a data structure that simulates an in-memory file system.

Implement the FileSystem class:

    FileSystem() Initializes the object of the system.
    List[str] ls(String path) If path is a file path, return a list that only contains this file's name. If path is a directory path, return the list of file and directory names in this directory. The answer should be in lexicographic order.
    void mkdir(String path) Makes a new directory according to the given path. The given directory path does not exist. If the middle directories in the path do not exist, you should create them as well.
    void addContentToFile(String filePath, String content) If filePath does not exist, creates that file containing the given content. If filePath already exists, appends the given content to the original content.
    String readContentFromFile(String filePath) Returns the content in the file at filePath.

Example 1:

    Input
    ["FileSystem", "ls", "mkdir", "addContentToFile", "ls", "readContentFromFile"]
    [[], ["/"], ["/a/b/c"], ["/a/b/c/d", "hello"], ["/"], ["/a/b/c/d"]]
    Output
    [null, [], null, null, ["a"], "hello"]

Explanation

    FileSystem fileSystem = new FileSystem();
    fileSystem.ls("/");                                   // return []
    fileSystem.mkdir("/a/b/c");
    fileSystem.addContentToFile("/a/b/c/d", "hello");
    fileSystem.ls("/");                                   // return ["a"]
    fileSystem.readContentFromFile("/a/b/c/d");           // return "hello"

Constraints:

    1 <= path.length, filePath.length <= 100
    path and filePath are absolute paths which begin with '/' and do not end with '/' except that the path is just "/".
    You can assume that all directory names and file names only contain lowercase letters, and the same names will not exist in the same directory.
    You can assume that all operations will be passed valid parameters, and users will not attempt to retrieve file content or list a directory or file that does not exist.
    You can assume that the parent directory for the file in addContentToFile will exist.
    1 <= content.length <= 50
    At most 300 calls will be made to ls, mkdir, addContentToFile, and readContentFromFile.

"""

from typing import List

class FileSystem:
    def __init__(self):

        self.root = {'children': {}, 'content': None}

    def _walk(self, path):

        node = self.root

        for part in path.split('/'):
            if part == '':
                continue
            if part not in node['children']:
                node['children'][part] = {'children': {}, 'content': None}
            node = node['children'][part]
        return node

    def ls(self, path: str) -> List[str]:

        node = self._walk(path)

        if node['content'] is not None:
            return [path.split('/')[-1]]
        return sorted(node['children'])

    def mkdir(self, path: str) -> None:

        self._walk(path)

    def addContentToFile(self, filePath: str, content: str) -> None:

        node = self._walk(filePath)

        if node['content'] is None:
            node['content'] = ''
        node['content'] += content

    def readContentFromFile(self, filePath: str) -> str:

        return self._walk(filePath)['content']














