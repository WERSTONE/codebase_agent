import tree_sitter_python
from pathlib import Path
from tree_sitter import Language, Parser, Node

file_path = Path(__file__).parent / "test_cst_assets.py"
source_bytes = file_path.read_bytes()

language = Language(tree_sitter_python.language())
parser = Parser(language=language)

tree = parser.parse(source_bytes)
root = tree.root_node
# print(root.type)
# print(root.has_error)
# print(str(root))

def walk(node: Node, depth=0):
    # print("  " * depth + node.type)
    if node.type == "function_definition":
            parent_types = []
            p = node.parent
            while p is not None:
                 parent_types.append(p.type)
                 p = p.parent
            print("  " * depth + f"节点名称：{node.child_by_field_name('name').text.decode() if node.child_by_field_name('name') else None}\n" +  
                  "  " * depth + f"起始行{node.start_point.row + 1}\n" +
                  "  " * depth + f"终止行{node.end_point.row + 1}\n" + 
                  "  " * depth + f"参数{node.child_by_field_name('parameters').text.decode() if node.child_by_field_name('parameters') else None}\n" +
                  "  " * depth + f"父链" + " -> ".join(parent_types))
    for child in node.named_children:
        walk(child, depth + 1)
    

walk(root)
