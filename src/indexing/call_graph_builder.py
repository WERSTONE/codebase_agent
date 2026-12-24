"""D4 同文件调用解析：把调用点查名称索引解析成调用边，并输出 JSONL。"""

import json
from pathlib import Path

from src.indexing.ast_parser import CallSite, extract_calls
from src.indexing.name_index import (
    ClassInfo,
    ModuleEntry,
    build_name_index,
    module_name_from_path,
)


def resolve_call(
    call: CallSite,
    entry: ModuleEntry,
) -> tuple[str | None, str, str | None]:
    """尝试把单个调用点解析为同文件函数。

    Args:
        call: 待解析调用点（caller / callee_raw / file_path / line）。
        entry: 当前模块的函数、类与 import 别名表。

    Returns:
        `(callee, resolution, callee_file)`：
        - `callee`: 解析出的目标函数 `qualified_name`，未解析时为 `None`；
        - `resolution`: `same_file` 或某一类 `unresolved_*` 原因；
        - `callee_file`: 同文件解析成功时为 `call.file_path`，否则为 `None`。
    """
    caller = call.caller
    callee_raw = call.callee_raw
    functions = entry.functions
    classes = entry.classes
    imports = entry.imports
    callee_raw_parts = callee_raw.split(".")
    # 复杂表达式（如 items[0]、foo().bar）不做类型/求值推导。
    if "(" in callee_raw or "[" in callee_raw:
        return (None, "unresolved_dynamic", None)
    elif callee_raw_parts[0] in ["self", "cls"]:
        caller_parts = caller.split(".")
        current_cls = parse_current_cls(caller_parts, classes)
        standby = ".".join([current_cls, *callee_raw_parts[1:]])
        if standby in functions.keys():
            return (standby, "same_file", call.file_path)
        else:
            return (None, "unresolved_attribute", None)
    elif "." in callee_raw:
        if callee_raw in functions.keys():
            return (callee_raw, "same_file", call.file_path)
        else:
            head = callee_raw.split(".")[0]
            if head in classes.keys():
                # 类存在但方法未在同文件函数表中找到（可能继承/拼写错误）。
                return (None, "unresolved_attribute", None)
            if head in imports.keys():
                # 形如 mod.func()，需要 D5 跨文件 import 解析。
                return (None, "unresolved_cross_file", None)
            else:
                # 形如 obj.method()，不知道 obj 的运行时类型。
                return (None, "unresolved_attribute", None)
    else:
        if callee_raw in functions.keys():
            return (callee_raw, "same_file", call.file_path)
        elif callee_raw in imports.keys():
            # 导入的裸名字，D4 不跨文件解析，留给 D5。
            return (None, "unresolved_cross_file", None)
        else:
            return (None, "unresolved_unknown", None)


def parse_current_cls(caller_parts: list[str], classes: dict[str, ClassInfo]) -> str:
    """从 caller 限定名中找最长的类前缀；找不到返回空字符串。"""
    classes_name = classes.keys()
    for i in range(0, len(caller_parts)):
        res = ".".join(caller_parts[: len(caller_parts) - i])
        if res in classes_name:
            return res
    return ""


def build_call_edges(root: str, files: list[str]) -> list[dict]:
    """构建给定文件的同文件调用边记录列表（未解析记录同样保留）。"""
    index = build_name_index(root=root, files=files)
    edges: list[dict] = []
    for file_path in files:
        module_name = module_name_from_path(file_path, root)
        entry = index.modules[module_name]
        source = Path(file_path).read_bytes()
        calls = extract_calls(file_path, source)
        for call in calls:
            res = resolve_call(call, entry)
            callee = res[0]
            # 兜底过滤显式限定自调用（如 A.m 内调 A.m()），避免自环。
            if callee == call.caller:
                continue
            resolution = res[1]
            callee_file = res[2]
            edges.append(
                {
                    "caller": call.caller,
                    "callee_raw": call.callee_raw,
                    "file": call.file_path,
                    "line": call.line,
                    "callee": callee,
                    "callee_file": callee_file,
                    "resolution": resolution,
                }
            )
    return edges


def write_jsonl(records: list[dict], output_path: str) -> None:
    """把记录列表写成 JSONL：自动创建父目录，每条记录一行 JSON + 换行。"""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
