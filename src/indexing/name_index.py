"""名称索引：模块名推导、import 别名表与模块内函数/类定义表（D4）。"""

from dataclasses import dataclass
from pathlib import Path

import tree_sitter_python
from tree_sitter import Language, Node, Parser

from src.indexing.ast_parser import FunctionInfo, parse_file


_LANGUAGE = tree_sitter_python.language()
_PARSER = Parser(Language(_LANGUAGE))


@dataclass
class ClassInfo:
    """一个类定义的元信息（行号 1 起始，闭区间）。"""

    name: str
    qualified_name: str
    file_path: str
    start_line: int
    end_line: int


@dataclass
class ImportBinding:
    """当前模块中一个本地名绑定的 import 目标。

    `target_symbol is None` 表示本地名绑定整个模块（如 `import x as y`）；
    否则表示绑定目标模块中的某个符号（如 `from a import b as c`）。
    """

    local_name: str
    target_module: str
    target_symbol: str | None


@dataclass
class ModuleEntry:
    """单个模块的名称目录：文件路径、函数表、类表与 import 别名表。"""

    module_name: str
    file_path: str
    functions: dict[str, FunctionInfo]
    classes: dict[str, ClassInfo]
    imports: dict[str, ImportBinding]


@dataclass
class NameIndex:
    """所有模块的索引容器，key 为模块名（如 `flask.app`）。"""

    modules: dict[str, ModuleEntry]


def module_name_from_path(file_path: str, root: str) -> str:
    """把文件路径转换为模块名。

    规则：相对 `root` 去掉 `.py`，路径分隔符转 `.`，`__init__.py` 省略 `__init__`。
    例：`<root>/flask/app.py -> flask.app`；`<root>/flask/__init__.py -> flask`。
    """
    p = Path(file_path)
    r = Path(root)
    if not is_within_root(file_path, root):
        raise ValueError(f"{file_path} is outside root {root}")
    rel = p.relative_to(r).with_suffix("").parts
    if rel[-1] == "__init__":
        rel = rel[:-1]
    return ".".join(rel)


def parse_imports(source: bytes, module_name: str, is_package: bool) -> dict[str, ImportBinding]:
    """解析模块顶层 import 语句，返回 `本地名 -> ImportBinding`。

    支持：
    - `import x` / `import x as y` / `import a.b`（只绑定顶层 a）/ `import a.b as ab`；
    - `from x import y [as z]`，含多名字与相对导入（`.` / `..`）。
    第一版不处理 `from x import *`、`from __future__ import ...` 与函数/类体内的 import。
    """
    parts = module_name.split(".")
    # 相对导入的“当前包”：普通模块取其父包；包自身（__init__.py）就是当前包。
    packages_parts = parts if is_package else parts[:-1]
    bindings: dict[str, ImportBinding] = {}
    root_node = _PARSER.parse(source).root_node
    if root_node.child_count > 0:
        for node in root_node.named_children:
            if node.type == "import_statement":
                for child in node.named_children:
                    if child.type == "dotted_name":
                        full_text = child.text.decode() if child.text else ""
                        local_name = full_text.split(".")[0]
                        target_module = local_name
                        target_symbol = None
                        bindings[local_name] = ImportBinding(
                            local_name=local_name,
                            target_module=target_module,
                            target_symbol=target_symbol,
                        )
                    elif child.type == "aliased_import":
                        name = child.child_by_field_name("name")
                        alias = child.child_by_field_name("alias")
                        target_module = (
                            name.text.decode()
                            if name is not None and name.text is not None
                            else ""
                        )
                        local_name = (
                            alias.text.decode()
                            if alias is not None and alias.text is not None
                            else ""
                        )
                        target_symbol = None
                        bindings[local_name] = ImportBinding(
                            local_name=local_name,
                            target_module=target_module,
                            target_symbol=target_symbol,
                        )
            elif node.type == "import_from_statement":
                module_node = node.child_by_field_name("module_name")
                if module_node is None:
                    continue
                elif module_node and module_node.type == "dotted_name":
                    target_module = module_node.text.decode() if module_node.text else ""
                elif module_node and module_node.type == "relative_import":
                    text = source[module_node.start_byte : module_node.end_byte].decode()
                    level = 0
                    for ch in text:
                        if ch == ".":
                            level += 1
                        else:
                            break
                    suffix = text[level:]
                    if level > len(packages_parts):
                        continue
                    # 向上退 level-1 级包，再拼上 `relative_import` 的点分后缀。
                    base_parent = packages_parts[: len(packages_parts) - (level - 1)]
                    suffix = suffix.split(".") if suffix else []
                    target_module = ".".join([*base_parent, *suffix])
                else:
                    continue

                # named_children[0] 是 module_name，后面才是导入的符号/别名。
                for child in node.named_children[1:]:
                    if child.type == "dotted_name":
                        target_symbol = child.text.decode() if child.text else ""
                        local_name = target_symbol
                        bindings[local_name] = ImportBinding(
                            local_name=local_name,
                            target_module=target_module,
                            target_symbol=target_symbol,
                        )
                    elif child.type == "aliased_import":
                        name_node = child.child_by_field_name("name")
                        alias_node = child.child_by_field_name("alias")
                        target_symbol = (
                            name_node.text.decode()
                            if name_node and name_node.text
                            else ""
                        )
                        local_name = (
                            alias_node.text.decode()
                            if alias_node and alias_node.text
                            else ""
                        )
                        bindings[local_name] = ImportBinding(
                            local_name=local_name,
                            target_module=target_module,
                            target_symbol=target_symbol,
                        )
                    elif child.type == "wildcard_import":
                        continue
            else:
                continue
    return bindings


def build_name_index(root: str, files: list[str]) -> NameIndex:
    """为给定文件列表构建名称索引（函数、类、import 别名）。"""
    modules: dict[str, ModuleEntry] = {}
    for file_path in files:
        path = Path(file_path)
        source = path.read_bytes()
        module_name = module_name_from_path(file_path, root)
        is_package = path.name == "__init__.py"
        functions = {fn.qualified_name: fn for fn in parse_file(file_path, source)}
        imports = parse_imports(source, module_name, is_package)
        classes = {cls.qualified_name: cls for cls in parse_file_classes(file_path, source)}
        entry = ModuleEntry(
            module_name=module_name,
            file_path=file_path,
            functions=functions,
            classes=classes,
            imports=imports,
        )
        modules[module_name] = entry

    return NameIndex(modules=modules)


def parse_file_classes(file_path: str, source: bytes) -> list[ClassInfo]:
    """解析源码并返回所有类定义的 `ClassInfo` 列表。"""
    root_node = _PARSER.parse(source).root_node
    results = []
    parse_node(root_node, stack=[], results=results, file_path=file_path)
    return results


def parse_node(node: Node, stack: list, results: list[ClassInfo], file_path: str):
    """递归 CST 收集 `class_definition`，用栈维护嵌套类/函数的限定名。"""
    if node.type == "class_definition":
        name_node = node.child_by_field_name("name")
        if name_node and name_node.text is not None:
            name = name_node.text.decode()
            qname = ".".join([*stack, name])
            results.append(
                ClassInfo(
                    name=name,
                    qualified_name=qname,
                    file_path=file_path,
                    start_line=node.start_point.row + 1,
                    end_line=node.end_point.row + 1,
                )
            )
            stack.append(name)
            for child in node.named_children:
                parse_node(child, stack=stack, results=results, file_path=file_path)
            stack.pop()
        else:
            for child in node.named_children:
                parse_node(child, stack=stack, results=results, file_path=file_path)
    elif node.type == "function_definition":
        # 函数不产生 ClassInfo，但需要入栈，保证函数内部定义的类得到正确限定名。
        name_node = node.child_by_field_name("name")
        if name_node and name_node.text is not None:
            stack.append(name_node.text.decode())
            for child in node.named_children:
                parse_node(child, stack=stack, results=results, file_path=file_path)
            stack.pop()
        else:
            for child in node.named_children:
                parse_node(child, stack=stack, results=results, file_path=file_path)
    else:
        for child in node.named_children:
            parse_node(child, stack=stack, results=results, file_path=file_path)


def is_within_root(file_path: str, root: str) -> bool:
    """判断 file_path 是否位于 root 目录之内（用于过滤包外文件）。

    Args:
        file_path: 待判断的文件路径（可为相对路径）。
        root: 根目录路径。

    Returns:
        True 表示 file_path 在 root 目录内，否则 False。
    """
    p = Path(file_path).resolve()
    r = Path(root).resolve()
    return p.is_relative_to(r)


def indexed_top_packages(index: NameIndex) -> set[str]:
    """返回索引中出现的所有顶层包名。

    Args:
        index: 名称索引。

    Returns:
        顶层包名集合，如 {"flask"}。
    """
    res = set()
    for module in index.modules.keys():
        res.add(module.split(".")[0])
    return res
