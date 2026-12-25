"""D4 同文件调用解析：把调用点查名称索引解析成调用边，并输出 JSONL。"""

import json
from collections import Counter
from pathlib import Path

from src.indexing.ast_parser import CallSite, extract_calls
from src.indexing.name_index import (
    ClassInfo,
    ModuleEntry,
    NameIndex,
    build_name_index,
    indexed_top_packages,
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


def build_call_edges(root: str, files: list[str], index: NameIndex | None = None) -> list[dict]:
    """构建给定文件的文件调用边记录列表（未解析记录同样保留）。"""
    if index is None:
        index = build_name_index(root=root, files=files)
    edges: list[dict] = []
    for file_path in files:
        module_name = module_name_from_path(file_path, root)
        entry = index.modules[module_name]
        source = Path(file_path).read_bytes()
        calls = extract_calls(file_path, source)
        for call in calls:
            callee, resolution, callee_file = resolve_call(call, entry)
            callee_module = entry.module_name if resolution == "same_file" else None
            if resolution == "unresolved_cross_file":
                callee, resolution, callee_file, callee_module = resolve_cross_file(call, entry, index)
            # 兜底过滤显式限定自调用（如 A.m 内调 A.m()），避免自环。
            if callee == call.caller and callee is not None and callee_module == entry.module_name:
                continue
            edges.append(
                {
                    "caller": call.caller,
                    "callee_raw": call.callee_raw,
                    "file": call.file_path,
                    "line": call.line,
                    "callee": callee,
                    "callee_file": callee_file,
                    "callee_module": callee_module,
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


def compute_stats(edges: list[dict]) -> dict:
    """按调用边列表计算覆盖率与 unresolved 原因分布。

    Args:
        edges: `build_call_edges` 产出的记录列表（含 unresolved 记录）。

    Returns:
        含 total / resolved / unresolved / coverage / internal_coverage /
        same_file / cross_file / resolution_counts / unresolved_counts /
        unresolved_share 的统计字典。
    """
    total = len(edges)
    counts = Counter(edge["resolution"] for edge in edges)
    resolution_counts = dict(counts)
    same_file = counts.get("same_file", 0)
    cross_file = counts.get("cross_file_import", 0) + counts.get("cross_file_module_attr", 0)
    resolved = same_file + cross_file
    unresolved = total - resolved
    coverage = round(resolved / total, 4) if total else 0.0
    external = counts.get("unresolved_external", 0)
    internal_denominator = total - external
    internal_coverage = round(resolved / internal_denominator, 4) if internal_denominator > 0 else 0.0
    unresolved_counts = {r: n for r, n in resolution_counts.items() if r.startswith("unresolved_")}
    unresolved_share = {r: round(n / total, 4) for r, n in unresolved_counts.items()} if total else {}
    return {
        "total": total,
        "resolved": resolved,
        "unresolved": unresolved,
        "coverage": coverage,
        "internal_coverage": internal_coverage,
        "same_file": same_file,
        "cross_file": cross_file,
        "resolution_counts": resolution_counts,
        "unresolved_counts": unresolved_counts,
        "unresolved_share": unresolved_share,
    }


def lookup_import_target(
    index: NameIndex,
    target_module: str,
    target_symbol: str,
    resolution: str,
) -> tuple[str | None, str, str | None, str | None]:
    """在名称索引中查目标模块的符号，分类为成功或 unresolved 原因。

    Args:
        index: 全部模块的名称索引。
        target_module: import 解析出的目标模块名（如 `pkg.b`）。
        target_symbol: 目标模块内要查的符号名（如 `f`）。
        resolution: 命中函数时返回的 resolved 标签。

    Returns:
        `(callee, resolution, callee_file, callee_module)`；未解析时后三项为
        原因字符串与 `None`。
    """
    module_entry = index.modules.get(target_module)
    if module_entry is None:
        head = target_module.split(".")[0]
        if head in indexed_top_packages(index):
            return (None, "unresolved_import_missing", None, None)
        else:
            return (None, "unresolved_external", None, None)
    elif target_symbol in module_entry.functions:
        return (target_symbol, resolution, module_entry.file_path, module_entry.module_name)
    elif target_symbol in module_entry.classes or f"{target_module}.{target_symbol}" in index.modules:
        return (None, "unresolved_not_function", None, None)
    else:
        return (None, "unresolved_import_missing", None, None)


def resolve_cross_file(
    call: CallSite,
    entry: ModuleEntry,
    index: NameIndex,
) -> tuple[str | None, str, str | None, str | None]:
    """按 import 绑定把调用点解析到目标模块的函数，否则给出 unresolved 原因。

    Args:
        call: 待解析调用点；只有 D4 判为 `unresolved_cross_file` 的才进来。
        entry: 当前模块的函数/类/import 别名表。
        index: 全部模块的名称索引。

    Returns:
        `(callee, resolution, callee_file, callee_module)`；未解析时后三项为
        原因字符串与 `None`。
    """
    parts = call.callee_raw.split(".")
    if len(parts) == 1:
        binding = entry.imports.get(parts[0])
        if binding is None:
            return (None, "unresolved_cross_file", None, None)
        elif binding.target_symbol is None:
            return (None, "unresolved_cross_file", None, None)
        else:
            return lookup_import_target(
                index, binding.target_module, binding.target_symbol, "cross_file_import"
            )

    elif len(parts) == 2:
        binding = entry.imports.get(parts[0])
        if binding is None:
            return (None, "unresolved_attribute", None, None)
        elif binding.target_symbol is not None:
            return (None, "unresolved_attribute", None, None)
        else:
            return lookup_import_target(
                index, binding.target_module, parts[1], "cross_file_module_attr"
            )

    else:
        binding = entry.imports.get(parts[0])
        if binding is None:
            return (None, "unresolved_attribute", None, None)
        elif binding.target_symbol is None:
            return (None, "unresolved_chain", None, None)
        else:
            return (None, "unresolved_attribute", None, None)
