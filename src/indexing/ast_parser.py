"""基于 tree-sitter 的 Python CST 解析：函数元信息与调用点提取（D3/D4）。"""

import ast
import builtins
from dataclasses import dataclass

import tree_sitter_python
from tree_sitter import Language, Node, Parser


# 内置函数/异常名集合：用于过滤 `print()`、`len()` 这类裸内置调用。
BUILTIN_NAMES = set(dir(builtins))
_LANGUAGE = Language(tree_sitter_python.language())
_PARSER = Parser(_LANGUAGE)


@dataclass
class FunctionInfo:
    """一个函数定义的结构化元信息（行号 1 起始，闭区间）。"""

    name: str
    qualified_name: str
    file_path: str
    start_line: int
    end_line: int
    parameters: str
    docstring: str | None


@dataclass
class CallSite:
    """函数体内的一个原始调用点；`callee_raw` 只是源码表面文本，尚未解析。"""

    caller: str
    callee_raw: str
    file_path: str
    line: int


def parse_file(file_path: str, source: bytes) -> list[FunctionInfo]:
    """解析源码，按先序返回所有函数（含方法、嵌套函数）的元信息。"""
    root = _PARSER.parse(source).root_node
    results = []
    walk(root, stack=[], results=results, file_path=file_path)
    return results


def walk(node: Node, stack: list, results: list[FunctionInfo], file_path):
    """递归遍历 CST，用类/函数名栈维护 `qualified_name`。"""
    if node.type == "class_definition":
        name_node = node.child_by_field_name("name")
        if name_node is not None and name_node.text is not None:
            stack.append(name_node.text.decode())
            for child in node.named_children:
                walk(child, results=results, stack=stack, file_path=file_path)
            stack.pop()
        else:
            for child in node.named_children:
                walk(child, results=results, stack=stack, file_path=file_path)
    elif node.type == "function_definition":
        name_node = node.child_by_field_name("name")
        if name_node is not None and name_node.text is not None:
            params_node = node.child_by_field_name("parameters")
            params_text = params_node.text if params_node is not None else None
            parameters = params_text.decode() if params_text is not None else "()"
            body = node.child_by_field_name("body")
            docstring = None
            # docstring 约定：函数体第一条语句且为字符串字面量。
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
                    docstring=docstring,
                )
            )
            stack.append(name)
            for child in node.named_children:
                walk(child, results=results, stack=stack, file_path=file_path)
            stack.pop()
        else:
            return
    else:
        for child in node.named_children:
            walk(child, results=results, stack=stack, file_path=file_path)


def extract_docstring(string_node: Node) -> str | None:
    """用 `ast.literal_eval` 去掉字符串字面量的引号/前缀，得到 docstring。"""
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


def extract_calls(file_path: str, source: bytes) -> list[CallSite]:
    """提取函数体内的调用点，并过滤常见内置函数与简化版自调用。"""
    root = _PARSER.parse(source).root_node
    results = []
    parse_calls(node=root, stack=[], results=results, file_path=file_path)
    return results


def parse_calls(node: Node, stack: list, results: list[CallSite], file_path: str):
    """递归遍历 CST 收集调用点。

    作用域栈元素为 `(kind, name)`，`kind` 是 `"class"` 或 `"function"`；
    只有位于函数 `body` 内的调用才会记录，caller 由栈中名字拼接成限定名。
    """
    if node.type == "function_definition":
        node_name = node.child_by_field_name("name")
        node_body = node.child_by_field_name("body")
        if node_name is not None and node_name.text is not None:
            stack.append(("function", node_name.text.decode()))
            # 只遍历 body：默认参数/注解里的 call 在定义时执行，第一版跳过。
            if node_body is not None and node_body.child_count > 0:
                for child in node_body.named_children:
                    parse_calls(node=child, stack=stack, results=results, file_path=file_path)
            stack.pop()

    elif node.type == "class_definition":
        node_name = node.child_by_field_name("name")
        if node_name is not None and node_name.text is not None:
            stack.append(("class", node_name.text.decode()))
            if node.child_count > 0:
                for child in node.named_children:
                    parse_calls(node=child, stack=stack, results=results, file_path=file_path)
            stack.pop()

    elif node.type == "decorated_definition":
        # 装饰器节点本身不改变作用域，继续向下递归即可。
        if node.child_count > 0:
            for child in node.named_children:
                parse_calls(node=child, stack=stack, results=results, file_path=file_path)

    elif node.type == "call":
        if not stack:
            return

        # 第一版只收集函数体内部的调用（类体/模块顶层 caller 不是函数）。
        if stack[-1][0] != "function":
            return

        else:
            node_func = node.child_by_field_name("function")
            callee_raw = (
                node_func.text.decode()
                if (node_func is not None and node_func.text is not None)
                else ""
            )
            if node_func is not None and node_func.text is not None:
                if not is_builtin_call(callee_raw) and not is_self_call(callee_raw, stack):
                    results.append(
                        CallSite(
                            caller=".".join(i[-1] for i in stack),
                            callee_raw=callee_raw,
                            file_path=file_path,
                            line=node.start_point.row + 1,
                        )
                    )

                # call 是表达式，不创建作用域；记录后仍递归子节点以发现嵌套调用。
                if node.child_count > 0:
                    for child in node.named_children:
                        parse_calls(node=child, stack=stack, results=results, file_path=file_path)

    else:
        if node.child_count > 0:
            for child in node.named_children:
                parse_calls(node=child, stack=stack, results=results, file_path=file_path)


def is_builtin_call(callee_raw: str) -> bool:
    """判断裸调用名是否为 Python 内置函数/异常名。"""
    return callee_raw in BUILTIN_NAMES


def is_self_call(callee_raw: str, stack: list[tuple[str, str]]) -> bool:
    """按简化规则判断是否为自调用（递归或当前类的 self/cls 方法）。"""
    func_name = stack[-1][1]
    if callee_raw == func_name:
        return True
    elif callee_raw == "self." + func_name:
        return True
    elif callee_raw == "cls." + func_name:
        return True
    else:
        return False
