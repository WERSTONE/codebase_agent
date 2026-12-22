import ast
import tree_sitter_python
from tree_sitter import Language, Parser, Node
from dataclasses import dataclass


_LANGUAGE = Language(tree_sitter_python.language())
_PARSER = Parser(_LANGUAGE)

@dataclass
class FunctionInfo:
    name: str
    qualified_name: str
    file_path: str
    start_line: int
    end_line: int
    parameters: str
    docstring: str | None

def parse_file(file_path: str, source: bytes) -> list[FunctionInfo]:
    root = _PARSER.parse(source).root_node
    results = []
    walk(root, stack=[], results=results, file_path=file_path)

    return results

def walk(node: Node, stack: list, results: list[FunctionInfo], file_path):
    if node.type == "class_definition":
        name_node = node.child_by_field_name('name')
        if name_node is not None and name_node.text is not None:
            stack.append(name_node.text.decode())
            for child in node.named_children:
                walk(child, results=results, stack = stack, file_path=file_path)
            stack.pop()
        else:
            for child in node.named_children:
                walk(child, results=results, stack = stack, file_path=file_path)
    elif node.type == "function_definition":
        name_node = node.child_by_field_name('name')
        if name_node is not None and name_node.text is not None:
            params_node = node.child_by_field_name("parameters")
            params_text = params_node.text if params_node is not None else None
            parameters = params_text.decode() if params_text is not None else "()"
            body = node.child_by_field_name('body')
            docstring = None
            if body is not None and body.named_child_count > 0:
                first_statement = body.named_children[0]
                if first_statement.type == "expression_statement":
                    if first_statement.named_child_count > 0:
                        string_node = first_statement.named_children[0]
                        if string_node.type == "string":
                            docstring = extract_docstring(string_node)
            name = name_node.text.decode()
            results.append(
                FunctionInfo(
                    name=name,
                    qualified_name=".".join([*stack, name]),
                    file_path=file_path,
                    start_line=node.start_point.row + 1,
                    end_line=node.end_point.row + 1,
                    parameters=parameters,
                    docstring=docstring
                )
            )
            stack.append(name)
            for child in node.named_children:
                walk(child, results=results, stack = stack, file_path=file_path)
            stack.pop()
        else:
            return
    else:
        for child in node.named_children:
            walk(child, results=results, stack = stack, file_path=file_path)

    

def extract_docstring(string_node: Node) -> str | None:
    text = string_node.text
    if text is None:
        return None
    raw = text.decode()
    try:
        value = ast.literal_eval(raw)
    except (ValueError, SyntaxError):
        return None
    if not isinstance(value, str): 
        return None
    return value