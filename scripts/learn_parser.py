"""D3 学习脚本：解析 `test_cst_assets.py` 并打印 function_definition 的元信息与父链。"""

from pathlib import Path

import tree_sitter_python
from tree_sitter import Language, Node, Parser

file_path = Path(__file__).parent / "test_cst_assets.py"
source_bytes = file_path.read_bytes()

language = Language(tree_sitter_python.language())
parser = Parser(language=language)

tree = parser.parse(source_bytes)
root = tree.root_node


def walk(node: Node, depth=0):
    """递归遍历 CST，打印每个函数定义的名称、起止行、参数和父节点类型链。"""
    if node.type == "function_definition":
        parent_types = []
        p = node.parent
        while p is not None:
            parent_types.append(p.type)
            p = p.parent
        name_node = node.child_by_field_name("name")
        params_node = node.child_by_field_name("parameters")
        print(
            "  " * depth
            + f"节点名称：{name_node.text.decode() if name_node else None}\n"
            + "  " * depth
            + f"起始行{node.start_point.row + 1}\n"
            + "  " * depth
            + f"终止行{node.end_point.row + 1}\n"
            + "  " * depth
            + f"参数{params_node.text.decode() if params_node else None}\n"
            + "  " * depth
            + "父链"
            + " -> ".join(parent_types)
        )
    for child in node.named_children:
        walk(child, depth + 1)


walk(root)
